"""
JWT Token Utilities
Handle creation and verification of JWT tokens
"""
from datetime import datetime, timedelta
from jose import JWTError, jwt
from pydantic import BaseModel
from ..config import settings

class TokenData(BaseModel):
    """Token payload data"""
    user_id: int
    email: str
    exp: datetime = None
    
    def __init__(self, **data):
        super().__init__(**data)
        if self.exp is None:
            self.exp = datetime.utcnow() + timedelta(hours=settings.jwt_expiration_hours)

class JWTUtils:
    """JWT token utilities"""
    
    @staticmethod
    def create_token(user_id: int, email: str) -> str:
        """
        Create a JWT token for a user
        """
        to_encode = {
            "user_id": user_id,
            "email": email,
            "exp": datetime.utcnow() + timedelta(hours=settings.jwt_expiration_hours)
        }
        
        encoded_jwt = jwt.encode(
            to_encode,
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm
        )
        
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> dict:
        """
        Verify and decode a JWT token
        """
        try:
            payload = jwt.decode(
                token,
                settings.jwt_secret,
                algorithms=[settings.jwt_algorithm]
            )
            user_id: int = payload.get("user_id")
            email: str = payload.get("email")
            
            if user_id is None or email is None:
                return None
            
            return {"user_id": user_id, "email": email}
        except JWTError:
            return None
