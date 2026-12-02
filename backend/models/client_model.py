"""
Client Domain Model.
Represents a Retail Banking Client entity and encapsulates serialization and validation rules.
"""
from datetime import date, datetime
from decimal import Decimal
from utils.validators import validate_email, validate_phone, sanitize_text

class Client:
    def __init__(
        self,
        client_id: int | None = None,
        full_name: str = "",
        email: str = "",
        phone: str = "",
        date_of_birth: date | str | None = None,
        occupation: str = "Salaried Professional",
        annual_income: float | Decimal = 0.0,
        address: str = "",
        status: str = "active",
        created_at: datetime | None = None
    ):
        self.client_id = client_id
        self.full_name = sanitize_text(full_name)
        self.email = sanitize_text(email).lower()
        self.phone = sanitize_text(phone)
        self.date_of_birth = date_of_birth
        self.occupation = sanitize_text(occupation)
        self.annual_income = float(annual_income or 0.0)
        self.address = sanitize_text(address)
        self.status = status
        self.created_at = created_at

    @classmethod
    def from_dict(cls, data: dict):
        """Construct a Client instance from a dictionary/database row."""
        if not data:
            return None
        return cls(
            client_id=data.get('client_id'),
            full_name=data.get('full_name', ''),
            email=data.get('email', ''),
            phone=data.get('phone', ''),
            date_of_birth=data.get('date_of_birth'),
            occupation=data.get('occupation', 'Salaried Professional'),
            annual_income=data.get('annual_income', 0.0),
            address=data.get('address', ''),
            status=data.get('status', 'active'),
            created_at=data.get('created_at')
        )

    def to_dict(self) -> dict:
        """Serialize Client instance to a clean JSON-ready dictionary."""
        return {
            "client_id": self.client_id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "date_of_birth": str(self.date_of_birth) if self.date_of_birth else None,
            "occupation": self.occupation,
            "annual_income": self.annual_income,
            "address": self.address,
            "status": self.status,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None
        }

    def validate_profile_update(self) -> tuple[bool, str]:
        """Validate fields required when updating a client's profile."""
        if not self.full_name:
            return False, "Full name cannot be empty."
        if not validate_phone(self.phone):
            return False, "Please enter a valid 10-digit Indian phone number."
        if self.annual_income < 0:
            return False, "Annual income cannot be negative."
        return True, "Valid"
