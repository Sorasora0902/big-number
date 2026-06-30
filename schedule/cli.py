import json
import sys
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4


class ScheduleCLI:
    def __init__(self, agent=None):
        self.agent = agent
        self.commands = {
            "create": self.cmd_create,
            "list": self.cmd_list,
            "update": self.cmd_update,
            "delete": self.cmd_delete,
            "help": self.cmd_help,
        }

    def run(self, args: Optional[list[str]] = None):
        if args is None:
            args = sys.argv[1:]
        if not args or args[0] not in self.commands:
            self.cmd_help()
            return
        self.commands[args[0]](args[1:])

    def cmd_create(self, args: list[str]):
        if len(args) < 3:
            print("Usage: create <title> <start_time> <end_time> [description] [--remind N]")
            return
        title = args[0]
        start_time = args[1]
        end_time = args[2]
        description = args[3] if len(args) > 3 and not args[3].startswith("--") else ""
        remind = None
        for i, a in enumerate(args):
            if a == "--remind" and i + 1 < len(args):
                remind = int(args[i + 1])
        if self.agent:
            event = self.agent.create_schedule(
                user_id="cli",
                title=title,
                start_time=start_time,
                end_time=end_time,
                description=description,
                remind_minutes_before=remind,
            )
            print(json.dumps({"event": "ScheduleCreatedEvent", "schedule_id": event.schedule_id}, indent=2))
        else:
            print("No agent bound")

    def cmd_list(self, args: list[str]):
        if not self.agent or not self.agent.state_manager:
            print("No state available")
            return
        state = self.agent.state_manager.get_state()
        schedules = state.get("schedules", {})
        if not schedules:
            print("No schedules")
            return
        print(json.dumps(list(schedules.values()), indent=2, ensure_ascii=False))

    def cmd_update(self, args: list[str]):
        if len(args) < 2:
            print("Usage: update <schedule_id> <field=value> ...")
            return
        sid = args[0]
        kwargs = {}
        for pair in args[1:]:
            if "=" in pair:
                k, v = pair.split("=", 1)
                kwargs[k] = v
        if self.agent:
            self.agent.update_schedule(schedule_id=sid, user_id="cli", **kwargs)
            print(f"Updated {sid}")

    def cmd_delete(self, args: list[str]):
        if len(args) < 1:
            print("Usage: delete <schedule_id>")
            return
        if self.agent:
            self.agent.delete_schedule(args[0], user_id="cli")
            print(f"Deleted {args[0]}")

    def cmd_help(self, args: Optional[list[str]] = None):
        print("Commands:")
        for name in self.commands:
            print(f"  {name}")


class _InMemoryBus:
    def publish(self, event):
        pass
    def subscribe(self, event_type, handler):
        pass


class _InMemoryState:
    def __init__(self):
        self._state = {"schedules": {}}
    def get_state(self):
        return self._state
    def update_state(self, reducer, event):
        self._state = reducer(self._state, event)


if __name__ == "__main__":
    import sys, os, json as _json
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from schedule.agent import ScheduleAgent
    from schedule.reducer import schedule_reducer

    _DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schedules.json")

    def _load():
        if os.path.exists(_DB):
            with open(_DB, encoding="utf-8") as f:
                return _json.load(f)
        return {"schedules": {}}

    def _save(state):
        with open(_DB, "w", encoding="utf-8") as f:
            _json.dump(state, f, indent=2, ensure_ascii=False)

    bus = _InMemoryBus()
    agent = ScheduleAgent(event_bus=bus)
    args = sys.argv[1:] if len(sys.argv) > 1 else []

    if args and args[0] in ("create", "update", "delete"):
        state = _load()
        event = None
        if args[0] == "create":
            event = agent.create_schedule(
                user_id="cli",
                title=args[1],
                start_time=args[2],
                end_time=args[3],
                description=args[4] if len(args) > 4 and not args[4].startswith("--") else "",
                remind_minutes_before=int(args[args.index("--remind") + 1]) if "--remind" in args else None,
            )
        elif args[0] == "update":
            event = agent.update_schedule(schedule_id=args[1], user_id="cli",
                **{k: v for pair in args[2:] if "=" in pair for k, v in [pair.split("=", 1)]})
        elif args[0] == "delete":
            event = agent.delete_schedule(args[1], user_id="cli")

        if event:
            state = schedule_reducer(state, event)
            _save(state)
            print(_json.dumps({"ok": True, "schedule_id": getattr(event, "schedule_id", None)}))
    elif args and args[0] == "list":
        state = _load()
        schedules = state.get("schedules", {})
        if schedules:
            print(_json.dumps(list(schedules.values()), indent=2, ensure_ascii=False))
        else:
            print("No schedules")
    else:
        ScheduleCLI().cmd_help()
