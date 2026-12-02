"""
Rating Domain Model.
Represents a client's numerical evaluation (1 to 5 stars) for a banking policy.
"""
from datetime import datetime

class Rating:
    def __init__(
        self,
        rating_id: int | None = None,
        client_id: int = 1,
        policy_id: int = 1,
        score: int = 5,
        created_at: datetime | None = None,
        updated_at: datetime | None = None
    ):
        self.rating_id = rating_id
        self.client_id = client_id
        self.policy_id = policy_id
        self.score = int(score)
        self.created_at = created_at
        self.updated_at = updated_at

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            rating_id=data.get('rating_id'),
            client_id=data.get('client_id', 1),
            policy_id=data.get('policy_id', 1),
            score=data.get('score', 5),
            created_at=data.get('created_at'),
            updated_at=data.get('updated_at')
        )

    def to_dict(self) -> dict:
        return {
            "rating_id": self.rating_id,
            "client_id": self.client_id,
            "policy_id": self.policy_id,
            "score": self.score,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if isinstance(self.updated_at, datetime) else str(self.updated_at) if self.updated_at else None
        }

    def validate(self) -> tuple[bool, str]:
        if not (1 <= self.score <= 5):
            return False, "Rating score must be an integer between 1 and 5 stars."
        if not self.policy_id or self.policy_id <= 0:
            return False, "Valid policy ID is required."
        return True, "Valid"
