"""Password hashing and validation utilities."""

import re
from typing import List
import bcrypt
import structlog

from app.config import settings

logger = structlog.get_logger()


class PasswordHandler:
    """Password hashing and validation handler."""

    def __init__(self):
        self.min_length = settings.password_min_length
        self.require_uppercase = settings.password_require_uppercase
        self.require_lowercase = settings.password_require_lowercase
        self.require_numbers = settings.password_require_numbers
        self.require_special_chars = settings.password_require_special_chars
        self.logger = logger.bind(service="password")

    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt."""
        try:
            # Generate salt and hash password
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password.encode('utf-8'), salt)

            self.logger.debug("Password hashed successfully")
            return hashed.decode('utf-8')

        except Exception as e:
            self.logger.error(
                "Failed to hash password",
                error=str(e),
                exc_info=True
            )
            raise

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
        try:
            result = bcrypt.checkpw(
                plain_password.encode('utf-8'),
                hashed_password.encode('utf-8')
            )

            self.logger.debug(
                "Password verification completed",
                result=result
            )
            return result

        except Exception as e:
            self.logger.error(
                "Password verification failed",
                error=str(e),
                exc_info=True
            )
            return False

    def validate_password_strength(self, password: str) -> List[str]:
        """Validate password strength and return list of issues."""
        issues = []

        # Check minimum length
        if len(password) < self.min_length:
            issues.append(f"Password must be at least {self.min_length} characters long")

        # Check for uppercase letters
        if self.require_uppercase and not re.search(r'[A-Z]', password):
            issues.append("Password must contain at least one uppercase letter")

        # Check for lowercase letters
        if self.require_lowercase and not re.search(r'[a-z]', password):
            issues.append("Password must contain at least one lowercase letter")

        # Check for numbers
        if self.require_numbers and not re.search(r'\d', password):
            issues.append("Password must contain at least one number")

        # Check for special characters
        if self.require_special_chars and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            issues.append("Password must contain at least one special character (!@#$%^&*(),.?\":{}|<>)")

        # Check for common weak patterns
        if password.lower() in ['password', '123456', 'qwerty', 'abc123', 'password123']:
            issues.append("Password is too common and easily guessed")

        # Check for repeated characters
        if re.search(r'(.)\1{3,}', password):
            issues.append("Password should not contain more than 3 repeated characters in a row")

        if issues:
            self.logger.info(
                "Password validation failed",
                issues_count=len(issues)
            )
        else:
            self.logger.debug("Password validation passed")

        return issues

    def is_password_valid(self, password: str) -> bool:
        """Check if password meets all requirements."""
        issues = self.validate_password_strength(password)
        return len(issues) == 0

    def get_password_requirements(self) -> dict:
        """Get current password requirements as a dictionary."""
        return {
            "min_length": self.min_length,
            "require_uppercase": self.require_uppercase,
            "require_lowercase": self.require_lowercase,
            "require_numbers": self.require_numbers,
            "require_special_chars": self.require_special_chars,
            "description": self._get_requirements_description()
        }

    def _get_requirements_description(self) -> str:
        """Get human-readable password requirements."""
        requirements = [f"at least {self.min_length} characters"]

        if self.require_uppercase:
            requirements.append("one uppercase letter")
        if self.require_lowercase:
            requirements.append("one lowercase letter")
        if self.require_numbers:
            requirements.append("one number")
        if self.require_special_chars:
            requirements.append("one special character")

        if len(requirements) == 1:
            return f"Password must contain {requirements[0]}."
        elif len(requirements) == 2:
            return f"Password must contain {requirements[0]} and {requirements[1]}."
        else:
            return f"Password must contain {', '.join(requirements[:-1])}, and {requirements[-1]}."


# Global password handler instance
password_handler = PasswordHandler()