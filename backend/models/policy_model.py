"""
Policy Domain Model.
Represents a Banking Policy product offered by a commercial bank.
"""
from datetime import datetime
from decimal import Decimal
from utils.validators import sanitize_text

ALLOWED_POLICY_TYPES = [
    'Home Loan',
    'Personal Loan',
    'Fixed Deposit',
    'Savings Account',
    'Education Loan',
    'Vehicle Loan',
    'Insurance & Wealth'
]

class Policy:
    def __init__(
        self,
        policy_id: int | None = None,
        bank_id: int = 1,
        policy_name: str = "",
        policy_code: str = "",
        policy_type: str = "Home Loan",
        description: str = "",
        benefits: str = "",
        eligibility: str = "",
        terms_conditions: str = "",
        min_investment: float | Decimal = 0.0,
        max_investment: float | Decimal = 0.0,
        interest_rate: float | Decimal = 0.0,
        tenure_months: int = 12,
        status: str = "active",
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        bank_name: str = "",
        bank_code: str = "",
        average_rating: float = 0.0,
        total_ratings: int = 0,
        total_reviews: int = 0
    ):
        self.policy_id = policy_id
        self.bank_id = bank_id
        self.policy_name = sanitize_text(policy_name)
        self.policy_code = sanitize_text(policy_code).upper()
        self.policy_type = policy_type if policy_type in ALLOWED_POLICY_TYPES else "Home Loan"
        self.description = sanitize_text(description)
        self.benefits = sanitize_text(benefits)
        self.eligibility = sanitize_text(eligibility)
        self.terms_conditions = sanitize_text(terms_conditions)
        self.min_investment = float(min_investment or 0.0)
        self.max_investment = float(max_investment or 0.0)
        self.interest_rate = float(interest_rate or 0.0)
        self.tenure_months = int(tenure_months or 12)
        self.status = status
        self.created_at = created_at
        self.updated_at = updated_at
        self.bank_name = sanitize_text(bank_name)
        self.bank_code = sanitize_text(bank_code)
        self.average_rating = float(average_rating or 0.0)
        self.total_ratings = int(total_ratings or 0)
        self.total_reviews = int(total_reviews or 0)

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            policy_id=data.get('policy_id'),
            bank_id=data.get('bank_id', 1),
            policy_name=data.get('policy_name', ''),
            policy_code=data.get('policy_code', ''),
            policy_type=data.get('policy_type', 'Home Loan'),
            description=data.get('description', ''),
            benefits=data.get('benefits', ''),
            eligibility=data.get('eligibility', ''),
            terms_conditions=data.get('terms_conditions', ''),
            min_investment=data.get('min_investment', 0.0),
            max_investment=data.get('max_investment', 0.0),
            interest_rate=data.get('interest_rate', 0.0),
            tenure_months=data.get('tenure_months', 12),
            status=data.get('status', 'active'),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at'),
            bank_name=data.get('bank_name', ''),
            bank_code=data.get('bank_code', ''),
            average_rating=data.get('average_rating', 0.0),
            total_ratings=data.get('total_ratings', 0),
            total_reviews=data.get('total_reviews', 0)
        )

    def to_dict(self) -> dict:
        return {
            "policy_id": self.policy_id,
            "bank_id": self.bank_id,
            "policy_name": self.policy_name,
            "policy_code": self.policy_code,
            "policy_type": self.policy_type,
            "description": self.description,
            "benefits": self.benefits,
            "eligibility": self.eligibility,
            "terms_conditions": self.terms_conditions,
            "min_investment": self.min_investment,
            "max_investment": self.max_investment,
            "interest_rate": self.interest_rate,
            "tenure_months": self.tenure_months,
            "status": self.status,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else str(self.updated_at) if self.updated_at else None,
            "bank_name": self.bank_name,
            "bank_code": self.bank_code,
            "average_rating": self.average_rating,
            "total_ratings": self.total_ratings,
            "total_reviews": self.total_reviews
        }

    def validate(self) -> tuple[bool, str]:
        if not self.policy_name:
            return False, "Policy title is required."
        if not self.policy_code:
            return False, "Policy SKU code is required."
        if self.policy_type not in ALLOWED_POLICY_TYPES:
            return False, f"Invalid policy type. Must be one of: {', '.join(ALLOWED_POLICY_TYPES)}"
        if self.interest_rate < 0 or self.interest_rate > 50:
            return False, "Interest rate must be between 0.00% and 50.00%."
        if self.tenure_months <= 0:
            return False, "Tenure must be at least 1 month."
        if not self.description:
            return False, "Policy description is required."
        return True, "Valid"
