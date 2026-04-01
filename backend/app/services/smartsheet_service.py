"""Smartsheet API integration service"""

from __future__ import annotations

from typing import Any

import requests


class SmartsheetServiceError(Exception):
    """Raised when Smartsheet API interactions fail."""


class SmartsheetService:
    """Service for interacting with the Smartsheet REST API."""

    BASE_URL = "https://api.smartsheet.com/2.0"

    def __init__(self, api_token: str):
        token = (api_token or "").strip()
        if not token:
            raise SmartsheetServiceError("Smartsheet API token is required")

        self.api_token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, **kwargs) -> Any:
        url = f"{self.BASE_URL}{path}"
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=self.headers,
                timeout=20,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise SmartsheetServiceError(f"Smartsheet request failed: {exc}") from exc

        if response.status_code >= 400:
            message = response.text
            try:
                payload = response.json()
                message = payload.get("message") or payload.get("errorCode") or message
            except ValueError:
                pass
            raise SmartsheetServiceError(f"Smartsheet API error ({response.status_code}): {message}")

        if response.status_code == 204:
            return {}
        if not response.content:
            return {}
        return response.json()

    @staticmethod
    def _normalize_label(value: str) -> str:
        return "".join(ch for ch in (value or "").lower() if ch.isalnum())

    def _resolve_contact_columns(self, columns: list[dict]) -> dict[str, int | None]:
        mapping: dict[str, int | None] = {"email": None, "name": None, "phone": None}

        for col in columns:
            title = self._normalize_label(col.get("title", ""))
            col_id = col.get("id")
            if not col_id:
                continue

            if mapping["email"] is None and ("email" in title or title in {"mail", "contactemail"}):
                mapping["email"] = col_id
                continue
            if mapping["name"] is None and ("name" in title or "contact" in title or "client" in title):
                mapping["name"] = col_id
                continue
            if mapping["phone"] is None and ("phone" in title or "mobile" in title or "tel" in title):
                mapping["phone"] = col_id

        return mapping

    @staticmethod
    def _extract_cell_value(cell: dict) -> str:
        value = cell.get("displayValue")
        if value in (None, ""):
            value = cell.get("value")
        return "" if value is None else str(value)

    def get_sheet(self, sheet_id: str) -> dict:
        sid = str(sheet_id or "").strip()
        if not sid:
            raise SmartsheetServiceError("Smartsheet sheet ID is required")
        return self._request("GET", f"/sheets/{sid}")

    def get_contacts(self, sheet_id: str, limit: int = 100) -> list[dict]:
        sheet = self.get_sheet(sheet_id)
        columns = sheet.get("columns", [])
        rows = sheet.get("rows", [])
        mapping = self._resolve_contact_columns(columns)

        contacts = []
        for row in rows[: max(1, limit)]:
            cell_map = {cell.get("columnId"): self._extract_cell_value(cell) for cell in row.get("cells", [])}
            contact = {
                "row_id": row.get("id"),
                "email": cell_map.get(mapping["email"]) if mapping["email"] else "",
                "name": cell_map.get(mapping["name"]) if mapping["name"] else "",
                "phone": cell_map.get(mapping["phone"]) if mapping["phone"] else "",
            }
            if contact["email"] or contact["name"] or contact["phone"]:
                contacts.append(contact)

        return contacts

    def upsert_contact(self, sheet_id: str, email: str, name: str = "", phone: str = "") -> dict:
        clean_email = (email or "").strip().lower()
        if not clean_email:
            raise SmartsheetServiceError("Contact email is required")

        sheet = self.get_sheet(sheet_id)
        columns = sheet.get("columns", [])
        rows = sheet.get("rows", [])
        mapping = self._resolve_contact_columns(columns)

        if not mapping["email"]:
            raise SmartsheetServiceError("Sheet must contain an Email column")

        def build_cells() -> list[dict]:
            cells = [{"columnId": mapping["email"], "value": clean_email}]
            if mapping["name"] and (name or "").strip():
                cells.append({"columnId": mapping["name"], "value": (name or "").strip()})
            if mapping["phone"] and (phone or "").strip():
                cells.append({"columnId": mapping["phone"], "value": (phone or "").strip()})
            return cells

        existing_row_id = None
        for row in rows:
            for cell in row.get("cells", []):
                if cell.get("columnId") != mapping["email"]:
                    continue
                current = self._extract_cell_value(cell).strip().lower()
                if current == clean_email:
                    existing_row_id = row.get("id")
                    break
            if existing_row_id:
                break

        if existing_row_id:
            payload = [{"id": existing_row_id, "cells": build_cells()}]
            self._request("PUT", f"/sheets/{sheet_id}/rows", json=payload)
            return {"created": False, "row_id": existing_row_id}

        payload = [{"toBottom": True, "cells": build_cells()}]
        response = self._request("POST", f"/sheets/{sheet_id}/rows", json=payload)
        new_row_id = None
        if isinstance(response, dict):
            result = response.get("result") or []
            if result and isinstance(result[0], dict):
                new_row_id = result[0].get("id")
        return {"created": True, "row_id": new_row_id}
