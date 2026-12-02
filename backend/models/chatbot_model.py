"""
Chatbot Domain Model.
Represents an AI interaction record storing user inquiries, system responses, detected intents, and confidence scores.
"""
from datetime import datetime
from utils.validators import sanitize_text

class ChatbotInteraction:
    def __init__(
        self,
        interaction_id: int | None = None,
        client_id: int | None = None,
        policy_id: int | None = None,
        user_query: str = "",
        bot_response: str = "",
        intent_detected: str = "general_policy_query",
        confidence_score: float = 0.85,
        created_at: datetime | None = None,
        policy_name: str = "",
        bank_name: str = ""
    ):
        self.interaction_id = interaction_id
        self.client_id = client_id
        self.policy_id = policy_id
        self.user_query = sanitize_text(user_query)
        self.bot_response = sanitize_text(bot_response, max_length=5000)
        self.intent_detected = sanitize_text(intent_detected)
        self.confidence_score = float(confidence_score or 0.85)
        self.created_at = created_at
        self.policy_name = sanitize_text(policy_name)
        self.bank_name = sanitize_text(bank_name)

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            return None
        return cls(
            interaction_id=data.get('interaction_id'),
            client_id=data.get('client_id'),
            policy_id=data.get('policy_id'),
            user_query=data.get('user_query', ''),
            bot_response=data.get('bot_response', ''),
            intent_detected=data.get('intent_detected', 'general_policy_query'),
            confidence_score=data.get('confidence_score', 0.85),
            created_at=data.get('created_at'),
            policy_name=data.get('policy_name', ''),
            bank_name=data.get('bank_name', '')
        )

    def to_dict(self) -> dict:
        return {
            "interaction_id": self.interaction_id,
            "client_id": self.client_id,
            "policy_id": self.policy_id,
            "user_query": self.user_query,
            "bot_response": self.bot_response,
            "intent_detected": self.intent_detected,
            "confidence_score": self.confidence_score,
            "policy_name": self.policy_name,
            "bank_name": self.bank_name,
            "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else str(self.created_at) if self.created_at else None
        }

    def validate(self) -> tuple[bool, str]:
        if not self.user_query:
            return False, "User inquiry cannot be empty."
        return True, "Valid"
