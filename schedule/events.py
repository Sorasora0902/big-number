from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ScheduleCreatedEvent:
    event_type: str = "ScheduleCreatedEvent"
    schedule_id: str = ""
    user_id: str = ""
    title: str = ""
    description: str = ""
    start_time: str = ""
    end_time: str = ""
    remind_minutes_before: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class ScheduleUpdatedEvent:
    event_type: str = "ScheduleUpdatedEvent"
    schedule_id: str = ""
    user_id: str = ""
    title: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    remind_minutes_before: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class ScheduleDeletedEvent:
    event_type: str = "ScheduleDeletedEvent"
    schedule_id: str = ""
    user_id: str = ""
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class ScheduleReminderTriggeredEvent:
    event_type: str = "ScheduleReminderTriggeredEvent"
    schedule_id: str = ""
    user_id: str = ""
    title: str = ""
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
