from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from .events import (
    ScheduleCreatedEvent,
    ScheduleDeletedEvent,
    ScheduleReminderTriggeredEvent,
    ScheduleUpdatedEvent,
)


class ScheduleAgent:
    def __init__(self, event_bus=None, state_manager=None, memory_store=None):
        self.event_bus = event_bus
        self.state_manager = state_manager
        self.memory_store = memory_store
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def handle_event(self, event):
        if isinstance(event, ScheduleCreatedEvent):
            self._on_created(event)
        elif isinstance(event, ScheduleUpdatedEvent):
            self._on_updated(event)
        elif isinstance(event, ScheduleDeletedEvent):
            self._on_deleted(event)

    def create_schedule(self, user_id: str, title: str, start_time: str, end_time: str,
                        description: str = "", remind_minutes_before: Optional[int] = None) -> ScheduleCreatedEvent:
        event = ScheduleCreatedEvent(
            schedule_id=str(uuid4()),
            user_id=user_id,
            title=title,
            description=description,
            start_time=start_time,
            end_time=end_time,
            remind_minutes_before=remind_minutes_before,
        )
        if self.event_bus:
            self.event_bus.publish(event)
        if self.memory_store:
            self._save_to_memory(event)
        return event

    def update_schedule(self, schedule_id: str, user_id: str, **kwargs) -> ScheduleUpdatedEvent:
        event = ScheduleUpdatedEvent(
            schedule_id=schedule_id,
            user_id=user_id,
            **{k: v for k, v in kwargs.items() if v is not None},
        )
        if self.event_bus:
            self.event_bus.publish(event)
        return event

    def delete_schedule(self, schedule_id: str, user_id: str) -> ScheduleDeletedEvent:
        event = ScheduleDeletedEvent(schedule_id=schedule_id, user_id=user_id)
        if self.event_bus:
            self.event_bus.publish(event)
        return event

    def _on_created(self, event: ScheduleCreatedEvent):
        if event.remind_minutes_before is not None and self.event_bus:
            self._schedule_reminder(event)

    def _on_updated(self, event: ScheduleUpdatedEvent):
        pass

    def _on_deleted(self, event: ScheduleDeletedEvent):
        pass

    def _schedule_reminder(self, event: ScheduleCreatedEvent):
        try:
            start = datetime.fromisoformat(event.start_time)
            remind_at = start - timedelta(minutes=event.remind_minutes_before)
            reminder_event = ScheduleReminderTriggeredEvent(
                schedule_id=event.schedule_id,
                user_id=event.user_id,
                title=event.title,
                timestamp=remind_at.isoformat(),
            )
            self.event_bus.publish(reminder_event)
        except (ValueError, TypeError):
            pass

    def _save_to_memory(self, event: ScheduleCreatedEvent):
        try:
            self.memory_store.append({
                "type": "schedule_memory",
                "schedule_id": event.schedule_id,
                "title": event.title,
                "start_time": event.start_time,
                "end_time": event.end_time,
                "created_at": event.timestamp,
            })
        except Exception:
            pass
