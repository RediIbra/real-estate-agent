"""
Microsoft 365 OAuth Authentication Service
Handles Microsoft 365 login flow and token management
"""
import aiohttp
import secrets
from urllib.parse import urlencode
from ..config import settings

class Microsoft365AuthService:

    """Handle Microsoft 365 OAuth authentication"""

    BASE_AUTH_URL = "https://login.microsoftonline.com"
    GRAPH_API_URL = "https://graph.microsoft.com/v1.0"

    @staticmethod
    async def get_contacts(access_token: str) -> list:
        """
        Fetch contacts from Microsoft 365 using Graph API
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        contacts = []
        url = f"{Microsoft365AuthService.GRAPH_API_URL}/me/contacts?$top=1000"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status != 200:
                        raise Exception(f"Failed to fetch contacts: {await response.text()}")
                    data = await response.json()
                    for c in data.get("value", []):
                        contacts.append({
                            "id": c.get("id"),
                            "displayName": c.get("displayName"),
                            "email": (c.get("emailAddresses") or [{}])[0].get("address", ""),
                            "mobilePhone": c.get("mobilePhone", ""),
                            "companyName": c.get("companyName", "")
                        })
            return contacts
        except Exception as e:
            print(f"[ERROR] Error fetching contacts: {e}", flush=True)
            return []
    
    @staticmethod
    def get_auth_url() -> dict:
        """
        Generate Microsoft 365 authorization URL.
        Returns dict with 'auth_url' and 'state' so the frontend
        can poll the backend for the result using the state key.
        """
        state = secrets.token_urlsafe(32)
        params = {
            "client_id": settings.microsoft_client_id,
            "redirect_uri": settings.microsoft_redirect_uri,
            "response_type": "code",
            "scope": "openid profile email offline_access Mail.Read Mail.Send Mail.ReadWrite User.Read",
            "response_mode": "query",
            "state": state,
            "prompt": "select_account"
        }
        
        auth_url = f"{Microsoft365AuthService.BASE_AUTH_URL}/common/oauth2/v2.0/authorize"
        return {"auth_url": f"{auth_url}?{urlencode(params)}", "state": state}
    
    @staticmethod
    async def exchange_code_for_token(code: str) -> dict:
        """
        Exchange authorization code for access token
        Called from the callback endpoint after user authorizes
        """
        token_url = f"{Microsoft365AuthService.BASE_AUTH_URL}/common/oauth2/v2.0/token"
        
        payload = {
            "client_id": settings.microsoft_client_id,
            "client_secret": settings.microsoft_client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": settings.microsoft_redirect_uri,
            "scope": "openid profile email offline_access Mail.Read Mail.Send Mail.ReadWrite User.Read"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        print(f"[ERROR] Token exchange HTTP error {response.status}: {error_text}", flush=True)
                        raise Exception(f"Token exchange failed: {error_text}")
                    
                    token_data = await response.json()
                    print(f"[OK] Token exchange successful", flush=True)
                    print(f"   Access Token (first 50 chars): {token_data.get('access_token', 'N/A')[:50]}", flush=True)
                    print(f"   Token Type: {token_data.get('token_type')}", flush=True)
                    print(f"   Expires In: {token_data.get('expires_in')} seconds", flush=True)
                    print(f"   Has Refresh Token: {bool(token_data.get('refresh_token'))}", flush=True)
                    return token_data
        except Exception as e:
            print(f"[ERROR] Error exchanging code for token: {e}", flush=True)
            raise
    
    @staticmethod
    async def refresh_access_token(refresh_token: str) -> dict:
        """
        Refresh the access token using refresh token
        """
        token_url = f"{Microsoft365AuthService.BASE_AUTH_URL}/common/oauth2/v2.0/token"
        
        payload = {
            "client_id": settings.microsoft_client_id,
            "client_secret": settings.microsoft_client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
            "scope": "openid profile email offline_access Mail.Read Mail.Send Mail.ReadWrite User.Read"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=payload) as response:
                    if response.status != 200:
                        raise Exception("Failed to refresh token")
                    
                    token_data = await response.json()
                    return token_data
        except Exception as e:
            print(f"Error refreshing token: {e}")
            raise
    
    @staticmethod
    async def get_user_info(access_token: str) -> dict:
        """
        Get user info from Microsoft Graph API
        Fetches user details and tries to get personal email for guest accounts
        """
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                # First, try to get /me with all email fields
                async with session.get(
                    f"{Microsoft365AuthService.GRAPH_API_URL}/me?$select=id,displayName,givenName,surname,mail,mailNickname,userPrincipalName,otherMails,proxyAddresses",
                    headers=headers
                ) as response:
                    if response.status != 200:
                        raise Exception(f"Failed to get user info: {await response.text()}")
                    
                    user_data = await response.json()
                    
                    print(f"[DATA] FULL User Info from Microsoft /me endpoint:", flush=True)
                    print(f"   Raw response keys: {list(user_data.keys())}", flush=True)
                    print(f"   - userPrincipalName: {user_data.get('userPrincipalName')}", flush=True)
                    print(f"   - mail: {user_data.get('mail')}", flush=True)
                    print(f"   - mailNickname: {user_data.get('mailNickname')}", flush=True)
                    print(f"   - otherMails: {user_data.get('otherMails')}", flush=True)
                    print(f"   - proxyAddresses: {user_data.get('proxyAddresses')}", flush=True)
                    
                    # Try to extract the personal email from various fields
                    email = None
                    
                    # Priority 1: Check otherMails for a non-organizational email
                    other_mails = user_data.get('otherMails', [])
                    if other_mails:
                        for mail in other_mails:
                            if '@outlook.com' in mail or '@live.com' in mail or '@hotmail.com' in mail:
                                email = mail
                                print(f"   [OK] Found personal email in otherMails: {email}", flush=True)
                                break
                    
                    # Priority 2: Check proxyAddresses
                    if not email:
                        proxy_addresses = user_data.get('proxyAddresses', [])
                        if proxy_addresses:
                            for proxy in proxy_addresses:
                                if proxy.lower().startswith('smtp:') and ('@outlook.com' in proxy or '@live.com' in proxy):
                                    email = proxy.replace('smtp:', '').replace('SMTP:', '')
                                    print(f"   [OK] Found personal email in proxyAddresses: {email}", flush=True)
                                    break
                    
                    # Priority 3: Use mail field if available
                    if not email:
                        email = user_data.get('mail')
                        if email:
                            print(f"   [OK] Using mail field: {email}", flush=True)
                    
                    # Priority 4: Fall back to userPrincipalName
                    if not email:
                        email = user_data.get('userPrincipalName')
                        print(f"   [WARN] Falling back to userPrincipalName: {email}", flush=True)
                    
                    print(f"   [>>] FINAL email selected: {email}", flush=True)
                    
                    return {
                        "id": user_data.get("id", ""),
                        "email": email,
                        "name": user_data.get("displayName") or user_data.get("givenName", "") + " " + user_data.get("surname", ""),
                        "given_name": user_data.get("givenName"),
                        "surname": user_data.get("surname")
                    }
        except Exception as e:
            print(f"Error getting user info: {e}", flush=True)
            raise
