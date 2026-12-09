"""
Authentication and authorization utilities.

- Password hashing  : bcrypt via passlib
- JWT tokens        : python-jose

Why bcrypt?
  bcrypt is a slow hash function by design. Brute-forcing bcrypt hashes
  takes orders of magnitude longer than MD5 or SHA-256, making stolen
  password databases far less useful to attackers.

Why JWT?
  JSON Web Tokens are self-contained. The server signs them with a secret
  key; any server instance can verify a token without hitting the database.
  This makes the API stateless and horizontally scalable.
"""

from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.schemas.user import TokenData

# --- Password hashing ---
# schemes=["bcrypt"]: use bcrypt as the hashing algorithm
# deprecated="auto": automatically upgrade old hashes when a user logs in
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- OAuth2 scheme ---
# This tells FastAPI where to find the token in incoming requests.
# Clients send: Authorization: Bearer <token>
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True if the plain password matches the stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a signed JWT access token.

    data: typically {"sub": str(user_id), "email": user.email}
    expires_delta: how long until the token expires (defaults to setting)
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> Optional[TokenData]:
    """
    Decode and validate a JWT token.
    Returns TokenData if valid, None if invalid or expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        user_id: Optional[int] = int(payload.get("sub")) if payload.get("sub") else None
        email: Optional[str] = payload.get("email")
        if user_id is None:
            return None
        return TokenData(user_id=user_id, email=email)
    except JWTError:
        return None


# --- FastAPI dependencies ---

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    """
    FastAPI dependency: extract and validate the JWT, return the User object.

    Usage:
        @router.get("/me")
        def me(current_user: User = Depends(get_current_user)):
            return current_user
    """
    from app.models.user import User  # local import to avoid circular imports

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token_data = decode_token(token)
    if token_data is None:
        raise credentials_exception

    user = db.query(User).filter(User.id == token_data.user_id).first()
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    return user


def require_admin(current_user=Depends(get_current_user)):
    """Dependency: raises 403 if the user is not an admin."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


def require_manager_or_admin(current_user=Depends(get_current_user)):
    """Dependency: raises 403 if the user is a viewer."""
    if current_user.role not in ("admin", "manager"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Manager or admin access required",
        )
    return current_user
