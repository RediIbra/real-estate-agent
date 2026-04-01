"""
Microsoft 365 API Integration
Handles email fetching and sending for Microsoft 365 accounts
Using Microsoft Graph API - Enterprise Ready
"""
import html
import re

import requests
from urllib.parse import urlencode
from .config import settings

class Microsoft365EmailService:
    """Handle Microsoft 365 email operations via Microsoft Graph API"""
    
    BASE_URL = "https://graph.microsoft.com/v1.0"
    AUTH_URL = "https://login.microsoftonline.com"
    
    def __init__(self, access_token: str):
        self.access_token = access_token
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

    @staticmethod
    def _html_to_text(value: str) -> str:
        """Convert HTML body to plain text for display/AI processing."""
        if not value:
            return ""

        text = value

        # Remove CSS/JS/comment noise that often appears in email templates.
        text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
        text = re.sub(r"/\*.*?\*/", " ", text, flags=re.DOTALL)
        text = re.sub(
            r"<(style|script|head|noscript|meta|link|title)[^>]*>.*?</\1>",
            " ",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"(?:^|\n)\s*[a-z0-9\.#\-\s>,:\[\]\(\)\"'=@]+\s*\{[\s\S]*?\}",
            "\n",
            text,
            flags=re.IGNORECASE,
        )

        # Preserve some structure before stripping tags.
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</p\s*>", "\n\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</(div|li|tr|h1|h2|h3|h4|h5|h6)\s*>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)

        text = html.unescape(text)
        text = text.replace("\xa0", " ")
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _sanitize_html_for_render(value: str) -> str:
        """Sanitize HTML for safe-ish rendering in the frontend."""
        if not value:
            return ""

        html_value = value
        # Remove dangerous blocks.
        html_value = re.sub(
            r"<(script|style|iframe|object|embed|form|meta|link|base)[^>]*>.*?</\1>",
            "",
            html_value,
            flags=re.IGNORECASE | re.DOTALL,
        )
        # Remove self-closing dangerous tags.
        html_value = re.sub(
            r"<(script|style|iframe|object|embed|form|meta|link|base)[^>]*/?>",
            "",
            html_value,
            flags=re.IGNORECASE,
        )
        # Remove inline event handlers and javascript URLs.
        html_value = re.sub(r"\son[a-zA-Z]+\s*=\s*(['\"]).*?\1", "", html_value, flags=re.IGNORECASE | re.DOTALL)
        html_value = re.sub(r"\s(href|src)\s*=\s*(['\"])\s*javascript:.*?\2", "", html_value, flags=re.IGNORECASE | re.DOTALL)
        return html_value

    @classmethod
    def _normalize_body_content(cls, body_obj: dict) -> str:
        """Return plain text body regardless of Graph content type."""
        content = (body_obj or {}).get("content", "")
        content_type = ((body_obj or {}).get("contentType", "") or "").lower()

        if content_type == "html" or "<" in content:
            return cls._html_to_text(content)
        return content.strip()
    
    async def fetch_emails(self, max_results: int = 10, offset: int = 0) -> list:
        """Fetch emails from Microsoft 365 inbox"""
        try:
            # Read only Inbox messages so sent replies do not show up as new inbox items.
            url = f"{self.BASE_URL}/me/mailFolders/inbox/messages"
            params = {
                "$top": max_results,
                "$orderby": "receivedDateTime desc",
                "$select": "id,from,subject,bodyPreview,body,receivedDateTime,conversationId"
            }
            if offset > 0:
                params["$skip"] = offset
            
            print(f"\n[RECV] FETCHING EMAILS", flush=True)
            print(f"   URL: {url}", flush=True)
            print(f"   Headers: Authorization: Bearer {self.access_token[:30]}...", flush=True)
            print(f"   Params: {params}", flush=True)
            
            response = requests.get(url, headers=self.headers, params=params)
            print(f"   Status: {response.status_code}", flush=True)
            
            if response.status_code != 200:
                print(f"   Response Body: {response.text}", flush=True)
            else:
                print(f"   Response: {response.text[:500]}", flush=True)
            
            if response.status_code == 401:
                print(f"\n[ERROR] AUTHORIZATION ERROR (401)", flush=True)
                try:
                    error_data = response.json()
                    print(f"   Error Code: {error_data.get('error', {}).get('code')}", flush=True)
                    print(f"   Error Message: {error_data.get('error', {}).get('message')}", flush=True)
                except:
                    print(f"   Raw Response: {response.text}", flush=True)
                print(f"\n   Possible causes:", flush=True)
                print(f"   1. Token has expired", flush=True)
                print(f"   2. Guest account may not have mailbox access", flush=True)
                print(f"   3. Insufficient permissions in Entra app registration", flush=True)
                print(f"   4. Mailbox not yet provisioned", flush=True)
                raise PermissionError("Microsoft access token expired or invalid")
            
            response.raise_for_status()
            
            result = response.json()
            emails_list = result.get("value", [])
            print(f"[OK] Found {len(emails_list)} emails", flush=True)
            
            emails = []
            for msg in emails_list:
                body_obj = msg.get("body", {})
                raw_body = body_obj.get("content", "")
                content_type = ((body_obj or {}).get("contentType", "") or "").lower()

                email_data = {
                    "id": msg["id"],
                    "sender": msg["from"]["emailAddress"]["address"] if msg.get("from") else "Unknown",
                    "sender_name": msg["from"]["emailAddress"]["name"] if msg.get("from") else "Unknown",
                    "subject": msg.get("subject", "(No Subject)"),
                    "preview": msg.get("bodyPreview", ""),
                    "body": self._normalize_body_content(body_obj),
                    "body_text": self._normalize_body_content(body_obj),
                    "body_html": self._sanitize_html_for_render(raw_body) if content_type == "html" or "<" in raw_body else "",
                    "received_at": msg.get("receivedDateTime"),
                    "conversation_id": msg.get("conversationId"),
                    "message_id": msg["id"]
                }
                emails.append(email_data)
            
            return emails
        except requests.exceptions.RequestException as e:
            print(f"[ERROR] Error fetching emails from Microsoft 365: {e}", flush=True)
            return []
    
    async def send_reply(self, message_id: str, reply_text: str, sender_email: str = None) -> bool:
        """Send a reply to a Microsoft 365 email"""
        try:
            url = f"{self.BASE_URL}/me/messages/{message_id}/reply"
            # Graph /reply supports comment-only payload; keep it simple for reliability.
            payload = {
                "comment": reply_text,
            }
            
            response = requests.post(url, headers=self.headers, json=payload)
            if response.status_code == 401:
                raise PermissionError("Microsoft access token expired or invalid")
            response.raise_for_status()
            
            return True
        except PermissionError:
            raise
        except requests.exceptions.RequestException as e:
            print(f"Error sending reply via Microsoft 365: {e}")
            return False
    
    async def get_email(self, email_id: str) -> dict:
        """Get a specific email by ID"""
        try:
            url = f"{self.BASE_URL}/me/messages/{email_id}"
            params = {
                "$select": "id,from,subject,body,receivedDateTime,conversationId,toRecipients,ccRecipients"
            }
            
            response = requests.get(url, headers=self.headers, params=params)
            if response.status_code == 401:
                raise PermissionError("Microsoft access token expired or invalid")
            response.raise_for_status()
            
            msg = response.json()
            body_obj = msg.get("body", {})
            raw_body = body_obj.get("content", "")
            content_type = ((body_obj or {}).get("contentType", "") or "").lower()

            email_data = {
                "id": msg["id"],
                "sender": msg["from"]["emailAddress"]["address"] if msg.get("from") else "Unknown",
                "sender_name": msg["from"]["emailAddress"]["name"] if msg.get("from") else "Unknown",
                "subject": msg.get("subject", "(No Subject)"),
                "body": self._normalize_body_content(body_obj),
                "body_text": self._normalize_body_content(body_obj),
                "body_html": self._sanitize_html_for_render(raw_body) if content_type == "html" or "<" in raw_body else "",
                "received_at": msg.get("receivedDateTime"),
                "conversation_id": msg.get("conversationId"),
                "to_recipients": [r["emailAddress"]["address"] for r in msg.get("toRecipients", [])],
                "cc_recipients": [r["emailAddress"]["address"] for r in msg.get("ccRecipients", [])]
            }
            
            return email_data
        except PermissionError:
            raise
        except requests.exceptions.RequestException as e:
            print(f"Error fetching email: {e}")
            return None
    
    async def get_user_info(self) -> dict:
        """Get current user information from Microsoft 365"""
        try:
            url = f"{self.BASE_URL}/me"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting user info: {e}")
            return None

    async def get_inbox_total_count(self) -> int:
        """Get total number of messages in Inbox from Microsoft Graph."""
        try:
            url = f"{self.BASE_URL}/me/mailFolders/inbox/messages/$count"
            headers = {
                **self.headers,
                "ConsistencyLevel": "eventual",
            }
            response = requests.get(url, headers=headers)
            if response.status_code == 401:
                raise PermissionError("Microsoft access token expired or invalid")
            response.raise_for_status()
            return int(response.text)
        except PermissionError:
            raise
        except Exception as e:
            print(f"Error getting inbox total count: {e}", flush=True)
            return 0

    async def delete_email(self, email_id: str) -> bool:
        """Delete an email message from Microsoft 365 mailbox."""
        try:
            url = f"{self.BASE_URL}/me/messages/{email_id}"
            response = requests.delete(url, headers=self.headers)
            if response.status_code == 401:
                raise PermissionError("Microsoft access token expired or invalid")
            if response.status_code == 403:
                raise PermissionError(
                    "Missing permission to delete emails (Mail.ReadWrite). Please sign in again."
                )
            # Graph usually returns 204 No Content for successful delete.
            if response.status_code not in (200, 202, 204):
                response.raise_for_status()
            return True
        except PermissionError:
            raise
        except requests.exceptions.RequestException as e:
            print(f"Error deleting email via Microsoft 365: {e}", flush=True)
            return False


def get_microsoft365_auth_url() -> dict:
    """Generate Microsoft 365 OAuth login URL"""
    
    params = {
        "client_id": settings.microsoft_client_id,
        "response_type": "code",
        "scope": "Mail.Read Mail.Send Mail.ReadWrite offline_access User.Read",
        "redirect_uri": settings.microsoft_redirect_uri,
        "response_mode": "query"
    }
    
    # Use urlencode to properly format the URL with encoded spaces
    param_str = urlencode(params)
    auth_url = f"https://login.microsoftonline.com/{settings.microsoft_tenant}/oauth2/v2.0/authorize?{param_str}"
    print(f"\n[INFO] Generated Microsoft 365 auth URL:\n{auth_url}\n", flush=True)
    return {"auth_url": auth_url, "code_verifier": ""}


async def exchange_code_for_token(code: str, code_verifier: str = None) -> dict:
    """Exchange authorization code for access token"""
    print(f"\n[INFO] STARTING TOKEN EXCHANGE", flush=True)
    try:
        url = f"https://login.microsoftonline.com/{settings.microsoft_tenant}/oauth2/v2.0/token"
        print(f"[INFO] Token URL: {url}", flush=True)
        
        payload = {
            "client_id": settings.microsoft_client_id,
            "client_secret": settings.microsoft_client_secret,
            "code": code,
            "redirect_uri": settings.microsoft_redirect_uri,
            "grant_type": "authorization_code",
            "scope": "Mail.Read Mail.Send Mail.ReadWrite offline_access User.Read"
        }
        
        print(f"[SEND] Sending payload:", flush=True)
        print(f"   - Client ID: {settings.microsoft_client_id}", flush=True)
        print(f"   - Code: {code[:30]}...", flush=True)
        print(f"   - Redirect URI: {settings.microsoft_redirect_uri}", flush=True)
        
        response = requests.post(url, data=payload)
        
        print(f"\n[RECV] Response received:", flush=True)
        print(f"   - Status Code: {response.status_code}", flush=True)
        print(f"   - Headers: {dict(response.headers)}", flush=True)
        print(f"   - Body: {response.text}", flush=True)
        
        if not response.ok:
            print(f"[ERROR] Exchange failed with status {response.status_code}", flush=True)
            return None
        
        result = response.json()
        print(f"[OK] Token exchange successful!", flush=True)
        print(f"   - Access Token: {result.get('access_token', 'MISSING')[:30]}...", flush=True)
        return result
    except Exception as e:
        print(f"[ERROR] EXCEPTION in exchange_code_for_token: {type(e).__name__}: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return None


async def refresh_access_token(refresh_token: str) -> str:
    """Refresh expired access token using refresh token"""
    try:
        url = f"https://login.microsoftonline.com/{settings.microsoft_tenant}/oauth2/v2.0/token"
        
        payload = {
            "client_id": settings.microsoft_client_id,
            "client_secret": settings.microsoft_client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
            "scope": "Mail.Read Mail.Send Mail.ReadWrite offline_access User.Read"
        }
        
        response = requests.post(url, data=payload)
        response.raise_for_status()
        
        return response.json().get("access_token")
    except requests.exceptions.RequestException as e:
        print(f"Error refreshing token: {e}")
        return None
