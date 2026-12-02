"""
Administrator Domain Model.
Represents a Central System Administrator governing the banking policy platform.
"""
from datetime import datetime
from utils.validators import sanitize_text

class Admin:
    def __init__(
        self,
        admin_id: int | None = None,
        username: str = "",
        full_name: str = "",
        email: str = "",
        role_level: str = "super_admin",
        status: str = "active",
        created_at: datetime | None = None
    ):
        self.admin_id = admin_id
        self.username = sanitize_text(username)
        self.full_name = sanitize_text(full_name)
        self.email = sanitize_text(email).lower()
        self.role_level = sanitize_text(role_level)
        self.status = status
        self.created_at = created_at

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            admin_id=data.get('admin_id'),
            username=data.get('username', ''),
            full_name=data.get('full_name', ''),
            email=data.get('email', ''),
            role_level=data.get('role_level', 'super_admin'),
            status=data.get('status', 'active'),
            created_at=data.get('created_at')
        )

    def to_dict(self) -> dict:
        return {
            "admin_id": self.admin_id,
            "username": self.username,
            "full_name": self.full_name,
            "email": self.email,
            "role_level": self.role_level,
            "status": self.status,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None
        }
