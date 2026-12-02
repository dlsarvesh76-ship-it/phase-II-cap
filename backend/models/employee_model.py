"""
Employee Domain Model.
Represents a Bank Staff user authorized to manage policy listings for their associated banking institution.
"""
from datetime import datetime
from utils.validators import sanitize_text

class Employee:
    def __init__(
        self,
        employee_id: int | None = None,
        bank_id: int | None = None,
        employee_code: str = "",
        full_name: str = "",
        email: str = "",
        phone: str = "",
        department: str = "Retail Banking Operations",
        status: str = "active",
        created_at: datetime | None = None,
        bank_name: str = "",
        bank_code: str = ""
    ):
        self.employee_id = employee_id
        self.bank_id = bank_id
        self.employee_code = sanitize_text(employee_code).upper()
        self.full_name = sanitize_text(full_name)
        self.email = sanitize_text(email).lower()
        self.phone = sanitize_text(phone)
        self.department = sanitize_text(department)
        self.status = status
        self.created_at = created_at
        self.bank_name = sanitize_text(bank_name)
        self.bank_code = sanitize_text(bank_code).upper()

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            employee_id=data.get('employee_id'),
            bank_id=data.get('bank_id'),
            employee_code=data.get('employee_code', ''),
            full_name=data.get('full_name', ''),
            email=data.get('email', ''),
            phone=data.get('phone', ''),
            department=data.get('department', 'Retail Banking Operations'),
            status=data.get('status', 'active'),
            created_at=data.get('created_at'),
            bank_name=data.get('bank_name', ''),
            bank_code=data.get('bank_code', '')
        )

    def to_dict(self) -> dict:
        return {
            "employee_id": self.employee_id,
            "bank_id": self.bank_id,
            "employee_code": self.employee_code,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "department": self.department,
            "status": self.status,
            "bank_name": self.bank_name,
            "bank_code": self.bank_code,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None
        }
