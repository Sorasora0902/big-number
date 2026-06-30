from datetime import datetime
from typing import Any

from .models import Schedule, ScheduleStatus


def schedule_reducer(state: dict, event: Any) -> dict:
    if not isinstance(state, dict):
        state = {"schedules": {}}

    if "schedules" not in state:
        state["schedules"] = {}

    event_type = getattr(event, "event_type", None)

    if event_type == "ScheduleCreatedEvent":
        schedule = Schedule(
            schedule_id=event.schedule_id,
            user_id=event.user_id,
            title=event.title,
            description=getattr(event, "description", ""),
            start_time=event.start_time,
            end_time=event.end_time,
            remind_minutes_before=event.remind_minutes_before,
        )
        state["schedules"][event.schedule_id] = schedule.to_dict()

    elif event_type == "ScheduleUpdatedEvent":
        sid = event.schedule_id
        if sid in state["schedules"]:
            existing = state["schedules"][sid]
            updates = {}
            for field in ("title", "description", "start_time", "end_time", "remind_minutes_before"):
                val = getattr(event, field, None)
                if val is not None:
                    updates[field] = val
            updates["updated_at"] = datetime.utcnow().isoformat()
            existing.update(updates)
            state["schedules"][sid] = existing

    elif event_type == "ScheduleDeletedEvent":
        state["schedules"].pop(event.schedule_id, None)

    return state
