"""
Policy Selection Domain Model.
Represents a client's recorded enrollment or adoption of a banking policy.
"""
from datetime import date, datetime
from utils.validators import sanitize_text

class PolicySelection:
    def __init__(
        self,
        selection_id: int | None = None,
        client_id: int = 1,
        policy_id: int = 1,
        selection_date: date | str | None = None,
        status: str = "active",
        client_notes: str = "",
        created_at: datetime | None = None,
        policy_name: str = "",
        policy_code: str = "",
        policy_type: str = "",
        interest_rate: float = 0.0,
        tenure_months: int = 12,
        bank_name: str = "",
        bank_code: str = "",
        average_rating: float = 0.0
    ):
        self.selection_id = selection_id
        self.client_id = client_id
        self.policy_id = policy_id
        self.selection_date = selection_date or date.today().isoformat()
        self.status = status if status in ['active', 'completed', 'cancelled'] else 'active'
        self.client_notes = sanitize_text(client_notes)
        self.created_at = created_at
        self.policy_name = sanitize_text(policy_name)
        self.policy_code = sanitize_text(policy_code)
        self.policy_type = sanitize_text(policy_type)
        self.interest_rate = float(interest_rate or 0.0)
        self.tenure_months = int(tenure_months or 12)
        self.bank_name = sanitize_text(bank_name)
        self.bank_code = sanitize_text(bank_code)
        self.average_rating = float(average_rating or 0.0)

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            selection_id=data.get('selection_id'),
            client_id=data.get('client_id', 1),
            policy_id=data.get('policy_id', 1),
            selection_date=data.get('selection_date'),
            status=data.get('status', 'active'),
            client_notes=data.get('client_notes', ''),
            created_at=data.get('created_at'),
            policy_name=data.get('policy_name', ''),
            policy_code=data.get('policy_code', ''),
            policy_type=data.get('policy_type', ''),
            interest_rate=data.get('interest_rate', 0.0),
            tenure_months=data.get('tenure_months', 12),
            bank_name=data.get('bank_name', ''),
            bank_code=data.get('bank_code', ''),
            average_rating=data.get('average_rating', 0.0)
        )

    def to_dict(self) -> dict:
        return {
            "selection_id": self.selection_id,
            "client_id": self.client_id,
            "policy_id": self.policy_id,
            "selection_date": str(self.selection_date) if self.selection_date else None,
            "status": self.status,
            "client_notes": self.client_notes,
            "policy_name": self.policy_name,
            "policy_code": self.policy_code,
            "policy_type": self.policy_type,
            "interest_rate": self.interest_rate,
            "tenure_months": self.tenure_months,
            "bank_name": self.bank_name,
            "bank_code": self.bank_code,
            "average_rating": self.average_rating,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None
        }

    def validate(self) -> tuple[bool, str]:
        if not self.client_id or self.client_id <= 0:
            return False, "A valid client ID must be provided."
        if not self.policy_id or self.policy_id <= 0:
            return False, "A valid policy ID must be provided."
        return True, "Valid"
