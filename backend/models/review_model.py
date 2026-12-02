"""
Review Domain Model.
Represents a client's qualitative feedback and review on a banking policy.
"""
from datetime import datetime
from utils.validators import sanitize_text

class Review:
    def __init__(
        self,
        review_id: int | None = None,
        client_id: int = 1,
        policy_id: int = 1,
        review_title: str = "",
        review_text: str = "",
        status: str = "approved",
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
        client_name: str = "",
        policy_name: str = "",
        bank_name: str = "",
        rating_score: int | None = None
    ):
        self.review_id = review_id
        self.client_id = client_id
        self.policy_id = policy_id
        self.review_title = sanitize_text(review_title)
        self.review_text = sanitize_text(review_text)
        self.status = status if status in ['pending', 'approved', 'flagged'] else 'approved'
        self.created_at = created_at
        self.updated_at = updated_at
        self.client_name = sanitize_text(client_name)
        self.policy_name = sanitize_text(policy_name)
        self.bank_name = sanitize_text(bank_name)
        self.rating_score = int(rating_score) if rating_score is not None else 5

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            review_id=data.get('review_id'),
            client_id=data.get('client_id', 1),
            policy_id=data.get('policy_id', 1),
            review_title=data.get('review_title', ''),
            review_text=data.get('review_text', ''),
            status=data.get('status', 'approved'),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at'),
            client_name=data.get('client_name', ''),
            policy_name=data.get('policy_name', ''),
            bank_name=data.get('bank_name', ''),
            rating_score=data.get('rating_score') or data.get('score')
        )

    def to_dict(self) -> dict:
        return {
            "review_id": self.review_id,
            "client_id": self.client_id,
            "policy_id": self.policy_id,
            "review_title": self.review_title,
            "review_text": self.review_text,
            "status": self.status,
            "client_name": self.client_name,
            "policy_name": self.policy_name,
            "bank_name": self.bank_name,
            "rating_score": self.rating_score,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else str(self.updated_at) if self.updated_at else None
        }

    def validate(self) -> tuple[bool, str]:
        if not self.review_title:
            return False, "Review title is required."
        if not self.review_text or len(self.review_text) < 10:
            return False, "Review description must be at least 10 characters long."
        if not self.policy_id or self.policy_id <= 0:
            return False, "A valid policy must be selected."
        return True, "Valid"
