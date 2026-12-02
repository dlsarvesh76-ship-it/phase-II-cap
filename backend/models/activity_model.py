"""
User Activity Domain Model.
Encapsulates audit log entries and standard serialization.
"""
from datetime import datetime

class UserActivity:
    def __init__(self, activity_id=None, user_type='system', user_id=None,
                 action_type='SYSTEM_EVENT', description='', ip_address=None,
                 user_agent=None, created_at=None, user_display_name=None):
        self.activity_id = activity_id
        self.user_type = user_type
        self.user_id = user_id
        self.action_type = action_type
        self.description = description
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.created_at = created_at or datetime.now().isoformat()
        self.user_display_name = user_display_name

    def to_dict(self) -> dict:
        return {
            "activity_id": self.activity_id,
            "user_type": self.user_type,
            "user_id": self.user_id,
            "action_type": self.action_type,
            "description": self.description,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "created_at": self.created_at.isoformat() if hasattr(self.created_at, 'isoformat') else str(self.created_at),
            "user_display_name": self.user_display_name or self.user_type.capitalize()
        }

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            activity_id=data.get('activity_id'),
            user_type=data.get('user_type', 'system'),
            user_id=data.get('user_id'),
            action_type=data.get('action_type', 'SYSTEM_EVENT'),
            description=data.get('description', ''),
            ip_address=data.get('ip_address'),
            user_agent=data.get('user_agent'),
            created_at=data.get('created_at'),
            user_display_name=data.get('user_display_name')
        )
