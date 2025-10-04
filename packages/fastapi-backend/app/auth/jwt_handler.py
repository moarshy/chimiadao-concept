"""JWT token generation and validation."""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union
import uuid

from jose import JWTError, jwt
import structlog

from app.config import settings

logger = structlog.get_logger()


class JWTHandler:
    """JWT token handler for authentication."""

    def __init__(self):
        self.secret_key = settings.secret_key
        self.algorithm = settings.jwt_algorithm
        self.access_token_expire_minutes = settings.access_token_expire_minutes
        self.refresh_token_expire_days = settings.refresh_token_expire_days
        self.logger = logger.bind(service="jwt")

    def create_access_token(
        self,
        subject: Union[str, uuid.UUID],
        expires_delta: Optional[timedelta] = None,
        additional_claims: Optional[Dict[str, Any]] = None
    ) -> str:
        """Create JWT access token."""
        try:
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)

            # Convert UUID to string if needed
            subject_str = str(subject) if isinstance(subject, uuid.UUID) else subject

            to_encode = {
                "sub": subject_str,
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "access"
            }

            # Add additional claims if provided
            if additional_claims:
                to_encode.update(additional_claims)

            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

            self.logger.debug(
                "Access token created",
                subject=subject_str,
                expires_at=expire.isoformat(),
                additional_claims=list(additional_claims.keys()) if additional_claims else None
            )

            return encoded_jwt

        except Exception as e:
            self.logger.error(
                "Failed to create access token",
                subject=str(subject),
                error=str(e),
                exc_info=True
            )
            raise

    def create_refresh_token(
        self,
        subject: Union[str, uuid.UUID],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT refresh token."""
        try:
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)

            # Convert UUID to string if needed
            subject_str = str(subject) if isinstance(subject, uuid.UUID) else subject

            to_encode = {
                "sub": subject_str,
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "refresh"
            }

            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

            self.logger.debug(
                "Refresh token created",
                subject=subject_str,
                expires_at=expire.isoformat()
            )

            return encoded_jwt

        except Exception as e:
            self.logger.error(
                "Failed to create refresh token",
                subject=str(subject),
                error=str(e),
                exc_info=True
            )
            raise

    def create_password_reset_token(
        self,
        email: str,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create password reset token."""
        try:
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(hours=1)  # Short expiry for security

            to_encode = {
                "sub": email,
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "password_reset"
            }

            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

            self.logger.info(
                "Password reset token created",
                email=email,
                expires_at=expire.isoformat()
            )

            return encoded_jwt

        except Exception as e:
            self.logger.error(
                "Failed to create password reset token",
                email=email,
                error=str(e),
                exc_info=True
            )
            raise

    def create_email_verification_token(
        self,
        email: str,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create email verification token."""
        try:
            if expires_delta:
                expire = datetime.utcnow() + expires_delta
            else:
                expire = datetime.utcnow() + timedelta(days=7)  # 7 days to verify email

            to_encode = {
                "sub": email,
                "exp": expire,
                "iat": datetime.utcnow(),
                "type": "email_verification"
            }

            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

            self.logger.info(
                "Email verification token created",
                email=email,
                expires_at=expire.isoformat()
            )

            return encoded_jwt

        except Exception as e:
            self.logger.error(
                "Failed to create email verification token",
                email=email,
                error=str(e),
                exc_info=True
            )
            raise

    def decode_token(self, token: str, expected_type: Optional[str] = None) -> Dict[str, Any]:
        """Decode and validate JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])

            # Validate token type if specified
            if expected_type and payload.get("type") != expected_type:
                raise JWTError(f"Invalid token type. Expected {expected_type}, got {payload.get('type')}")

            # Check if token is expired (jose should handle this, but double check)
            exp = payload.get("exp")
            if exp and datetime.fromtimestamp(exp) < datetime.utcnow():
                raise JWTError("Token has expired")

            self.logger.debug(
                "Token decoded successfully",
                subject=payload.get("sub"),
                token_type=payload.get("type"),
                expires_at=datetime.fromtimestamp(exp).isoformat() if exp else None
            )

            return payload

        except JWTError as e:
            self.logger.warning(
                "JWT validation failed",
                error=str(e),
                token_prefix=token[:20] if len(token) > 20 else token
            )
            raise
        except Exception as e:
            self.logger.error(
                "Unexpected error decoding token",
                error=str(e),
                token_prefix=token[:20] if len(token) > 20 else token,
                exc_info=True
            )
            raise JWTError(f"Token decode error: {str(e)}")

    def get_subject_from_token(self, token: str, expected_type: Optional[str] = None) -> str:
        """Extract subject (user ID or email) from JWT token."""
        try:
            payload = self.decode_token(token, expected_type)
            subject = payload.get("sub")

            if not subject:
                raise JWTError("Token missing subject")

            return subject

        except JWTError:
            raise
        except Exception as e:
            self.logger.error(
                "Failed to get subject from token",
                error=str(e),
                exc_info=True
            )
            raise JWTError("Could not extract subject from token")

    def refresh_access_token(self, refresh_token: str) -> str:
        """Create new access token from valid refresh token."""
        try:
            # Decode and validate refresh token
            payload = self.decode_token(refresh_token, expected_type="refresh")
            subject = payload.get("sub")

            if not subject:
                raise JWTError("Refresh token missing subject")

            # Create new access token
            new_access_token = self.create_access_token(subject=subject)

            self.logger.info(
                "Access token refreshed",
                subject=subject
            )

            return new_access_token

        except JWTError:
            raise
        except Exception as e:
            self.logger.error(
                "Failed to refresh access token",
                error=str(e),
                exc_info=True
            )
            raise JWTError("Could not refresh access token")

    def is_token_valid(self, token: str, expected_type: Optional[str] = None) -> bool:
        """Check if token is valid without raising exceptions."""
        try:
            self.decode_token(token, expected_type)
            return True
        except Exception:
            return False

    def get_token_expiry(self, token: str) -> Optional[datetime]:
        """Get expiry datetime from token."""
        try:
            payload = self.decode_token(token)
            exp = payload.get("exp")
            if exp:
                return datetime.fromtimestamp(exp)
            return None
        except Exception:
            return None

    def get_remaining_time(self, token: str) -> Optional[timedelta]:
        """Get remaining time before token expires."""
        try:
            expiry = self.get_token_expiry(token)
            if expiry:
                remaining = expiry - datetime.utcnow()
                return remaining if remaining.total_seconds() > 0 else timedelta(0)
            return None
        except Exception:
            return None


# Global JWT handler instance
jwt_handler = JWTHandler()