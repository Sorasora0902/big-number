from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ScheduleStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass
class Reminder:
    remind_at: str
    triggered: bool = False
    triggered_at: Optional[str] = None


@dataclass
class Schedule:
    schedule_id: str
    user_id: str
    title: str
    description: str = ""
    start_time: str = ""
    end_time: str = ""
    status: ScheduleStatus = ScheduleStatus.PENDING
    remind_minutes_before: Optional[int] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return {
            "schedule_id": self.schedule_id,
            "user_id": self.user_id,
            "title": self.title,
            "description": self.description,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "status": self.status.value,
            "remind_minutes_before": self.remind_minutes_before,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Schedule":
        return cls(
            schedule_id=data["schedule_id"],
            user_id=data["user_id"],
            title=data["title"],
            description=data.get("description", ""),
            start_time=data.get("start_time", ""),
            end_time=data.get("end_time", ""),
            status=ScheduleStatus(data.get("status", "pending")),
            remind_minutes_before=data.get("remind_minutes_before"),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat()),
        )
