import json as _json
import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional


class _DarkTheme:
    BG = "#0d1117"
    CARD = "#161b22"
    CARD_HOVER = "#1c2333"
    FG = "#e6edf3"
    FG_MUTED = "#8b949e"
    ACCENT = "#58a6ff"
    BORDER = "#30363d"
    DOT_PENDING = "#f0883e"
    DOT_CONFIRMED = "#3fb950"
    DOT_COMPLETED = "#8b949e"
    DOT_CANCELLED = "#f85149"
    INPUT_BG = "#0d1117"

    @classmethod
    def apply(cls, root):
        root.configure(bg=cls.BG)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=cls.BG, foreground=cls.FG,
                        fieldbackground=cls.INPUT_BG, troughcolor=cls.BG,
                        arrowcolor=cls.FG, selectbackground=cls.ACCENT)
        style.configure("TFrame", background=cls.BG)
        style.configure("TLabel", background=cls.BG, foreground=cls.FG)
        style.configure("TEntry", fieldbackground=cls.INPUT_BG, foreground=cls.FG,
                        bordercolor=cls.BORDER, padding=(8, 6))
        style.configure("TButton", background=cls.CARD, foreground=cls.FG,
                        bordercolor=cls.BORDER, focuscolor="none", padding=(14, 6))
        style.map("TButton", background=[("active", cls.CARD_HOVER)])
        style.configure("Scrollbar", background=cls.CARD, bordercolor=cls.BORDER,
                        troughcolor=cls.BG, arrowcolor=cls.FG)


class _CardList(tk.Frame):
    def __init__(self, parent, on_edit, on_delete, **kwargs):
        super().__init__(parent, bg=_DarkTheme.BG, **kwargs)
        self._on_edit = on_edit
        self._on_delete = on_delete
        self._cards = []
        self._widgets = []
        self._hover_index = -1

        canvas = tk.Canvas(self, bg=_DarkTheme.BG, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self._scrollable = ttk.Frame(canvas)
        self._scrollable.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        self._canvas_id = canvas.create_window((0, 0), window=self._scrollable, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas = canvas
        self._scrollbar = scrollbar

        self.bind("<Configure>", self._on_resize)
        self._scrollable.bind("<Enter>", lambda e: self._scrollable.focus_set())

    def _on_resize(self, event):
        w = event.width - int(self._scrollbar.winfo_width())
        self._canvas.itemconfig(self._canvas_id, width=w)

    def set_items(self, items: list):
        for w in self._widgets:
            w.destroy()
        self._widgets.clear()
        self._cards = items
        for item in items:
            card = _ScheduleCard(self._scrollable, item, self._on_edit, self._on_delete)
            card.pack(fill=tk.X, padx=12, pady=(0, 6))
            self._widgets.append(card)


class _ScheduleCard(tk.Frame):
    def __init__(self, parent, data, on_edit, on_delete):
        super().__init__(parent, bg=_DarkTheme.CARD, highlightbackground=_DarkTheme.BORDER,
                        highlightthickness=1, highlightcolor=_DarkTheme.BORDER)
        self.data = data
        self._on_edit = on_edit
        self._on_delete = on_delete
        self._build_card()
        self._bind_card_events()

    def _build_card(self):
        status_map = {
            "pending": ("未定", _DarkTheme.DOT_PENDING),
            "confirmed": ("確定", _DarkTheme.DOT_CONFIRMED),
            "completed": ("完了", _DarkTheme.DOT_COMPLETED),
            "cancelled": ("取消", _DarkTheme.DOT_CANCELLED),
        }
        st_label, st_color = status_map.get(self.data.get("status", ""), ("", _DarkTheme.FG_MUTED))

        self.columnconfigure(1, weight=1)
        self.configure(padx=14, pady=10)

        dot = tk.Canvas(self, width=10, height=10, highlightthickness=0, bd=0, bg=_DarkTheme.CARD)
        dot.create_oval(1, 1, 9, 9, fill=st_color, outline="")
        dot.grid(row=0, column=0, rowspan=2, padx=(0, 12))

        title_lbl = tk.Label(self, text=self.data.get("title", ""),
                             font=("Segoe UI", 12, "bold"), bg=_DarkTheme.CARD, fg=_DarkTheme.FG,
                             anchor="w")
        title_lbl.grid(row=0, column=1, sticky="w")

        time_text = f"{self.data.get('start_time', '')}  →  {self.data.get('end_time', '')}"
        time_lbl = tk.Label(self, text=time_text, font=("Segoe UI", 10),
                            bg=_DarkTheme.CARD, fg=_DarkTheme.FG_MUTED, anchor="w")
        time_lbl.grid(row=1, column=1, sticky="w", pady=(2, 0))

        meta_parts = []
        if self.data.get("description"):
            meta_parts.append(self.data["description"])
        if self.data.get("remind_minutes_before") is not None:
            meta_parts.append(f"{self.data['remind_minutes_before']}分前に通知")
        meta_text = "  ·  ".join(meta_parts) if meta_parts else ""
        if meta_text:
            meta_lbl = tk.Label(self, text=meta_text, font=("Segoe UI", 9),
                                bg=_DarkTheme.CARD, fg=_DarkTheme.FG_MUTED, anchor="w")
            meta_lbl.grid(row=2, column=1, sticky="w", pady=(4, 0))

        status_lbl = tk.Label(self, text=st_label, font=("Segoe UI", 9, "bold"),
                              bg=_DarkTheme.CARD, fg=st_color)
        status_lbl.grid(row=0, column=2, sticky="e", padx=(12, 0))

        sid_text = self.data.get("schedule_id", "")[:8] + "..."
        sid_lbl = tk.Label(self, text=sid_text, font=("Segoe UI", 8),
                           bg=_DarkTheme.CARD, fg=_DarkTheme.FG_MUTED)
        sid_lbl.grid(row=1, column=2, sticky="e", padx=(12, 0))

    def _bind_card_events(self):
        for child in self.winfo_children():
            for seq, cb in [("<Enter>", self._on_enter), ("<Leave>", self._on_leave)]:
                child.bind(seq, cb, add="+")
            child.bind("<Button-1>", self._on_click, add="+")
            child.bind("<Double-1>", lambda e: self._on_edit(self.data), add="+")
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Double-1>", lambda e: self._on_edit(self.data))

    def _on_enter(self, event=None):
        self.configure(bg=_DarkTheme.CARD_HOVER, highlightbackground=_DarkTheme.ACCENT)
        for c in self.winfo_children():
            if isinstance(c, (tk.Label, tk.Canvas)):
                c.configure(bg=_DarkTheme.CARD_HOVER)

    def _on_leave(self, event=None):
        self.configure(bg=_DarkTheme.CARD, highlightbackground=_DarkTheme.BORDER)
        for c in self.winfo_children():
            if isinstance(c, (tk.Label, tk.Canvas)):
                c.configure(bg=_DarkTheme.CARD)

    def _on_click(self, event=None):
        self._on_edit(self.data)


class ScheduleGUI:
    def __init__(self, agent=None, state_manager=None, title="予定管理"):
        self.agent = agent
        self.state_manager = state_manager
        self._standalone = agent is None
        self.root = tk.Tk()
        self.root.title(title)
        self.root.geometry("720x560")
        self.root.minsize(480, 320)
        _DarkTheme.apply(self.root)
        self._build_ui()
        self._refresh()

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        header = ttk.Frame(self.root, padding=(16, 14, 16, 0))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="予定管理", font=("Segoe UI", 16, "bold"),
                  foreground=_DarkTheme.ACCENT).pack(side=tk.LEFT)
        self._count_lbl = ttk.Label(header, text="", font=("Segoe UI", 10),
                                    foreground=_DarkTheme.FG_MUTED)
        self._count_lbl.pack(side=tk.LEFT, padx=(12, 0))

        toolbar = ttk.Frame(self.root, padding=(16, 10, 16, 8))
        toolbar.grid(row=1, column=0, sticky="ew")
        btns = [
            ("＋ 追加", self._on_new, True),
            ("編集", self._on_edit, True),
            ("削除", self._on_delete, False),
            ("↻", self._refresh, True),
        ]
        for text, cmd, _ in btns:
            ttk.Button(toolbar, text=text, command=cmd).pack(side=tk.LEFT, padx=(0, 6))

        self._card_list = _CardList(self.root, self._on_edit_card, self._on_delete_card)
        self._card_list.grid(row=2, column=0, sticky="nsew")

        status_bar = ttk.Frame(self.root, padding=(16, 6))
        status_bar.grid(row=3, column=0, sticky="ew")
        self._status_lbl = ttk.Label(status_bar, text="", font=("Segoe UI", 9),
                                     foreground=_DarkTheme.FG_MUTED)
        self._status_lbl.pack(side=tk.LEFT)

        self.root.bind("<Control-n>", lambda e: self._on_new())

    @staticmethod
    def _data_dir():
        if getattr(sys, 'frozen', False):
            return os.path.dirname(sys.executable)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _data_path(self):
        return os.path.join(self._data_dir(), "schedules.json")

    def _read_state(self) -> dict:
        if self._standalone:
            db = self._data_path()
            if os.path.exists(db):
                with open(db, encoding="utf-8") as f:
                    return _json.load(f)
            return {"schedules": {}}
        if self.state_manager:
            return self.state_manager.get_state()
        return {"schedules": {}}

    def _write_state(self, state: dict):
        if self._standalone:
            with open(self._data_path(), "w", encoding="utf-8") as f:
                _json.dump(state, f, indent=2, ensure_ascii=False)

    def _refresh(self):
        state = self._read_state()
        schedules = list(state.get("schedules", {}).values())
        schedules.sort(key=lambda s: s.get("start_time", ""))
        self._card_list.set_items(schedules)
        self._count_lbl.configure(text=f"{len(schedules)}件")
        self._status_lbl.configure(text=f"最終更新: {len(schedules)} 件")

    def _on_new(self):
        dlg = _ScheduleDialog(self.root, "予定を追加")
        self.root.wait_window(dlg)
        if dlg.result is None:
            return
        title, start, end, desc, remind = dlg.result
        if self._standalone:
            self._standalone_op("create", title=title, start_time=start,
                                end_time=end, description=desc, remind_minutes_before=remind)
        elif self.agent:
            self.agent.create_schedule(
                user_id="gui", title=title, start_time=start,
                end_time=end, description=desc, remind_minutes_before=remind)
        self._refresh()

    def _on_edit(self):
        pass

    def _on_delete(self):
        pass

    def _on_edit_card(self, data):
        sid = data.get("schedule_id", "")
        state = self._read_state()
        s = state["schedules"].get(sid)
        if not s:
            return
        dlg = _ScheduleDialog(self.root, "予定を編集", s)
        self.root.wait_window(dlg)
        if dlg.result is None:
            return
        title, start, end, desc, remind = dlg.result
        if self._standalone:
            self._standalone_op("update", schedule_id=sid, title=title, start_time=start,
                                end_time=end, description=desc, remind_minutes_before=remind)
        elif self.agent:
            self.agent.update_schedule(
                schedule_id=sid, user_id="gui",
                title=title, start_time=start, end_time=end,
                description=desc, remind_minutes_before=remind)
        self._refresh()

    def _on_delete_card(self, data):
        if not messagebox.askyesno("確認", "この予定を削除しますか？"):
            return
        sid = data.get("schedule_id", "")
        if self._standalone:
            self._standalone_op("delete", schedule_id=sid)
        elif self.agent:
            self.agent.delete_schedule(sid, user_id="gui")
        self._refresh()

    def _standalone_op(self, op: str, **kwargs):
        import sys as _sys, os as _os
        if getattr(_sys, 'frozen', False):
            _sys.path.insert(0, _sys._MEIPASS)
        else:
            _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
        from schedule.agent import ScheduleAgent
        from schedule.reducer import schedule_reducer
        agent = ScheduleAgent()
        state = self._read_state()
        if op == "create":
            event = agent.create_schedule(user_id="gui", **kwargs)
        elif op == "update":
            event = agent.update_schedule(schedule_id=kwargs.pop("schedule_id"), user_id="gui", **kwargs)
        elif op == "delete":
            event = agent.delete_schedule(kwargs["schedule_id"], user_id="gui")
        else:
            return
        state = schedule_reducer(state, event)
        self._write_state(state)

    def run(self):
        self.root.mainloop()


class _ScheduleDialog(tk.Toplevel):
    def __init__(self, parent, title, data=None):
        super().__init__(parent)
        self.title(title)
        self.result = None
        self.geometry("440x340")
        self.transient(parent)
        self.grab_set()
        _DarkTheme.apply(self)
        self.configure(bg=_DarkTheme.BG)
        self.resizable(False, False)

        container = ttk.Frame(self, padding=(20, 20, 20, 12))
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(container, text=title, font=("Segoe UI", 14, "bold"),
                  foreground=_DarkTheme.ACCENT).grid(row=0, column=0, columnspan=2,
                                                     sticky="w", pady=(0, 16))

        fields = [
            ("タイトル *", "title"),
            ("開始時刻 *", "start_time"),
            ("終了時刻 *", "end_time"),
            ("説明", "description"),
            ("リマインド(分前)", "remind_minutes_before"),
        ]
        self.entries = {}
        for i, (label, key) in enumerate(fields):
            ttk.Label(container, text=label, font=("Segoe UI", 10)).grid(
                row=i + 1, column=0, sticky="w", pady=(0, 2))
            e = ttk.Entry(container, width=40, font=("Segoe UI", 10))
            e.grid(row=i + 1, column=0, columnspan=2, pady=(0, 10), sticky="ew")
            if data and key in data and data[key] is not None:
                e.insert(0, str(data[key]))
            self.entries[key] = e
        container.columnconfigure(0, weight=1)

        btn_frame = ttk.Frame(self, padding=(20, 0, 20, 16))
        btn_frame.pack(fill=tk.X)
        ttk.Button(btn_frame, text="キャンセル", command=self._cancel).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(btn_frame, text="保存", command=self._ok).pack(side=tk.RIGHT)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        self.entries["title"].focus_set()
        self.bind("<Return>", lambda e: self._ok())
        self.bind("<Escape>", lambda e: self._cancel())

    def _ok(self):
        title = self.entries["title"].get().strip()
        start = self.entries["start_time"].get().strip()
        end = self.entries["end_time"].get().strip()
        desc = self.entries["description"].get().strip()
        remind_raw = self.entries["remind_minutes_before"].get().strip()
        remind = int(remind_raw) if remind_raw else None
        if not title or not start or not end:
            messagebox.showerror("エラー", "タイトル・開始・終了は必須です")
            return
        self.result = (title, start, end, desc, remind)
        self.destroy()

    def _cancel(self):
        self.destroy()


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ScheduleGUI().run()
