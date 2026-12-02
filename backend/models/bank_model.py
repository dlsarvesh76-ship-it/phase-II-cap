"""
Bank Domain Model.
Represents a Scheduled Commercial Bank institution in India (e.g., SBI, HDFC, ICICI, PNB, BOB).
"""
from datetime import datetime
from utils.validators import sanitize_text

class Bank:
    def __init__(
        self,
        bank_id: int | None = None,
        bank_name: str = "",
        bank_code: str = "",
        head_office: str = "Mumbai, India",
        contact_email: str = "",
        contact_phone: str = "",
        website_url: str = "",
        logo_url: str = "",
        status: str = "active",
        created_at: datetime | None = None
    ):
        self.bank_id = bank_id
        self.bank_name = sanitize_text(bank_name)
        self.bank_code = sanitize_text(bank_code).upper()
        self.head_office = sanitize_text(head_office)
        self.contact_email = sanitize_text(contact_email).lower()
        self.contact_phone = sanitize_text(contact_phone)
        self.website_url = sanitize_text(website_url)
        self.logo_url = sanitize_text(logo_url)
        self.status = status
        self.created_at = created_at

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            bank_id=data.get('bank_id'),
            bank_name=data.get('bank_name', ''),
            bank_code=data.get('bank_code', ''),
            head_office=data.get('head_office', 'Mumbai, India'),
            contact_email=data.get('contact_email', ''),
            contact_phone=data.get('contact_phone', ''),
            website_url=data.get('website_url', ''),
            logo_url=data.get('logo_url', ''),
            status=data.get('status', 'active'),
            created_at=data.get('created_at')
        )

    def to_dict(self) -> dict:
        return {
            "bank_id": self.bank_id,
            "bank_name": self.bank_name,
            "bank_code": self.bank_code,
            "head_office": self.head_office,
            "contact_email": self.contact_email,
            "contact_phone": self.contact_phone,
            "website_url": self.website_url,
            "logo_url": self.logo_url,
            "status": self.status,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None
        }
