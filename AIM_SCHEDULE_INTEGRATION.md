# AIM Schedule Module Integration Guide

## Design Decisions (confirmed)
| # | Question | Choice |
|---|----------|--------|
| ① | Scope | **B** タスク＋期限＋リマインド |
| ② | AIM layer | **Event + State + Memory** |
| ③ | Trigger | **UI + Voice + AI Planner** |
| ④ | Reminder | **scheduler_agent 流用** |
| ⑤ | Persistence | **event_store 統一** |
| ⑥ | Module type | **Plugin** (AIM非依存) |
| ⑦ | UI | **CLI/API only** |
| ⑧ | AI | **軽いNLP補助** |
| ⑨ | Purpose | **設計統一テンプレート** |

---

## 1. Integration Points

### 1.1 `core/events.py` — Register Schedule Events
```python
# Add to existing imports
from schedule.events import (
    ScheduleCreatedEvent,
    ScheduleUpdatedEvent,
    ScheduleDeletedEvent,
    ScheduleReminderTriggeredEvent,
)

# Register in EVENT_REGISTRY (if exists)
EVENT_REGISTRY.update({
    "ScheduleCreatedEvent": ScheduleCreatedEvent,
    "ScheduleUpdatedEvent": ScheduleUpdatedEvent,
    "ScheduleDeletedEvent": ScheduleDeletedEvent,
    "ScheduleReminderTriggeredEvent": ScheduleReminderTriggeredEvent,
})
```

### 1.2 `core/state_manager.py` — Register Reducer & Initial State
```python
# Add to existing reducer registry
from schedule.reducer import schedule_reducer

class StateManager:
    def __init__(self):
        self._reducers = {
            # ... existing reducers ...
            "schedule": schedule_reducer,
        }
        self._state = {
            # ... existing state ...
            "schedules": {},
        }
```

### 1.3 `agents/__init__.py` — Register Agent
```python
from schedule.agent import ScheduleAgent

# Instantiate with dependencies
schedule_agent = ScheduleAgent(
    event_bus=event_bus,
    state_manager=state_manager,
    memory_store=memory_store,
)

# Register for lifecycle
AGENT_REGISTRY["schedule"] = schedule_agent
```

### 1.4 `core/event_bus.py` — Subscribe Agent
```python
# During system initialization
event_bus.subscribe(ScheduleCreatedEvent, schedule_agent.handle_event)
event_bus.subscribe(ScheduleUpdatedEvent, schedule_agent.handle_event)
event_bus.subscribe(ScheduleDeletedEvent, schedule_agent.handle_event)
```

---

## 2. Data Flow Diagram

```
UI/Voice/AI Planner
       │
       ▼
  ScheduleAgent.create_schedule(...)
       │
       ▼
  EventBus.publish(ScheduleCreatedEvent)
       │
       ├──▶ EventStore (JSONL 保存)
       │
       ├──▶ schedule_reducer (State更新)
       │
       ├──▶ ScheduleAgent._on_created (副作用)
       │       └── reminder → scheduler_agent
       │
       └──▶ MemoryStore (長期記憶)
```

---

## 3. State Shape

```json
{
  "schedules": {
    "<uuid>": {
      "schedule_id": "uuid",
      "user_id": "cli|voice|ai",
      "title": "Meeting",
      "description": "Team sync",
      "start_time": "2026-06-30T10:00:00",
      "end_time": "2026-06-30T11:00:00",
      "status": "confirmed",
      "remind_minutes_before": 15,
      "created_at": "2026-06-29T21:00:00",
      "updated_at": "2026-06-29T21:00:00"
    }
  }
}
```

---

## 4. CLI Usage

```bash
# Create a schedule
python -m schedule.cli create "Meeting" "2026-06-30T10:00" "2026-06-30T11:00" --remind 15

# List all schedules
python -m schedule.cli list

# Update a schedule
python -m schedule.cli update <schedule_id> title="New Title" start_time="2026-06-30T12:00"

# Delete a schedule
python -m schedule.cli delete <schedule_id>
```

---

## 5. Module Constraints (for AI code-gen)

When generating or modifying this module, the following constraints MUST be satisfied:

1. **Event-Driven**: All state changes MUST be triggered by events. No direct state mutation outside reducers.
2. **Agent Isolation**: The ScheduleAgent MUST be the only entry point for business logic. No logic in CLI.
3. **Schema Consistency**: Every event dataclass MUST have a corresponding JSON Schema entry in `schema.json`.
4. **Backward Compatibility**: New event fields MUST be optional (default `None`).
5. **State Reducer**: State updates MUST go through `schedule_reducer` — a pure function.
6. **No Direct UI Logic**: CLI emits events only; it never calls business logic directly.
7. **Module Registration**: New capabilities register via Event subscription + Reducer registration + Agent registration — never by modifying core.
8. **Observability**: All events MUST be logged to EventStore.

---

## 6. File Structure

```
schedule/
├── __init__.py    # Public API exports
├── events.py      # Event dataclasses (4 events)
├── models.py      # Domain objects (Schedule, Reminder)
├── reducer.py     # Pure state reducer
├── agent.py       # ScheduleAgent (business logic)
├── cli.py         # CLI interface (emits events only)
└── schema.json    # JSON Schema for events & state
```

---

## 7. Future Extension Points

| Extension | What to add |
|-----------|-------------|
| Voice input | New event source → calls `ScheduleAgent.create_schedule()` |
| AI Planner | AI agent publishes `ScheduleCreatedEvent` via EventBus |
| Google Calendar sync | New agent subscribes to schedule events, syncs externally |
| Recurring schedules | New `ScheduleRecurrencePattern` model + `ScheduleRecurringEvent` |
| Conflict detection | Reducer enhancement — checks overlap before accepting |
| NLP parse | `NLPScheduleParser` → emits `ScheduleCreatedEvent` |
