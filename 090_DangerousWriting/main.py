import random
import time
import tkinter as tk
from tkinter import filedialog, messagebox

INACTIVITY_LIMIT_SEC = 5.0
TICK_INTERVAL_MS = 50

WRITING_PROMPTS = [
    "Write about a door that only opens when no one is looking.",
    "Start with: 'The letter arrived thirty years too late.'",
    "Describe a city where everyone has forgotten how to sleep.",
    "Write a conversation between two strangers stuck in an elevator.",
    "Start with: 'I never meant to keep the key, but...'",
    "Describe the last five minutes before a major storm hits.",
    "Write about a memory you're not sure actually happened.",
]


class DangerTimer:
    """Tracks typing inactivity and triggers deletion after the limit."""

    def __init__(self, limit_sec: float = INACTIVITY_LIMIT_SEC):
        self.limit_sec = limit_sec
        self.active = False
        self.last_activity: float | None = None

    def record_activity(self, now: float | None = None) -> None:
        """Start or reset the inactivity countdown."""
        self.active = True
        self.last_activity = time.monotonic() if now is None else now

    def reset(self) -> None:
        """Stop the timer and clear activity state."""
        self.active = False
        self.last_activity = None

    def remaining(self, now: float | None = None) -> float:
        """Return seconds remaining before deletion."""
        if not self.active or self.last_activity is None:
            return self.limit_sec
        current = time.monotonic() if now is None else now
        elapsed = current - self.last_activity
        return max(0.0, self.limit_sec - elapsed)

    def is_expired(self, now: float | None = None) -> bool:
        """Return True if the inactivity limit has been exceeded."""
        return self.active and self.remaining(now) <= 0.0


class DangerousWritingApp:
    """Tkinter GUI for The Most Dangerous Writing App."""

    BG_COLOR = "#121216"
    SURFACE_COLOR = "#1c1c24"
    TEXT_COLOR = "#e8e8f0"
    MUTED_COLOR = "#8a8a9e"
    SAFE_COLOR = "#4ade80"
    WARN_COLOR = "#f59e0b"
    DANGER_COLOR = "#ef4444"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("The Most Dangerous Writing App")
        self.root.geometry("900x650")
        self.root.minsize(640, 460)
        self.root.configure(bg=self.BG_COLOR)

        self.timer = DangerTimer(INACTIVITY_LIMIT_SEC)
        self._tick_job: str | None = None
        self._build_ui()
        self._bind_events()

    def _build_ui(self) -> None:
        # Top bar
        top_bar = tk.Frame(self.root, bg=self.BG_COLOR, padx=24, pady=14)
        top_bar.pack(fill=tk.X)

        title_lbl = tk.Label(
            top_bar,
            text="THE MOST DANGEROUS WRITING APP",
            font=("Helvetica", 11, "bold"),
            fg=self.MUTED_COLOR,
            bg=self.BG_COLOR,
        )
        title_lbl.pack(side=tk.LEFT)

        btn_frame = tk.Frame(top_bar, bg=self.BG_COLOR)
        btn_frame.pack(side=tk.RIGHT)

        self.prompt_btn = self._make_button(btn_frame, "Prompt", self._insert_prompt)
        self.prompt_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.save_btn = self._make_button(btn_frame, "Save", self._save_text)
        self.save_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.clear_btn = self._make_button(btn_frame, "Clear", self._clear_text)
        self.clear_btn.pack(side=tk.LEFT)

        # Progress bar (danger indicator)
        self.progress_canvas = tk.Canvas(
            self.root,
            height=5,
            bg=self.SURFACE_COLOR,
            highlightthickness=0,
        )
        self.progress_canvas.pack(fill=tk.X, padx=24)
        self.progress_rect = self.progress_canvas.create_rectangle(
            0, 0, 0, 5, fill=self.SAFE_COLOR, width=0
        )

        # Prompt banner (hidden until requested)
        self.prompt_label = tk.Label(
            self.root,
            text="",
            font=("Georgia", 11, "italic"),
            fg=self.WARN_COLOR,
            bg=self.BG_COLOR,
            wraplength=820,
            justify=tk.LEFT,
            padx=24,
            pady=6,
        )
        self.prompt_label.pack(fill=tk.X)

        # Editor area
        editor_frame = tk.Frame(
            self.root,
            bg=self.SURFACE_COLOR,
            padx=20,
            pady=16,
            highlightbackground=self.SURFACE_COLOR,
            highlightthickness=2,
        )
        editor_frame.pack(fill=tk.BOTH, expand=True, padx=24, pady=(6, 12))
        self.editor_frame = editor_frame

        self.text = tk.Text(
            editor_frame,
            wrap=tk.WORD,
            font=("Georgia", 15),
            bg=self.SURFACE_COLOR,
            fg=self.TEXT_COLOR,
            insertbackground=self.TEXT_COLOR,
            selectbackground="#3b3b54",
            relief=tk.FLAT,
            undo=False,
            padx=8,
            pady=8,
        )
        self.text.pack(fill=tk.BOTH, expand=True)
        self.text.focus_set()

        # Bottom status bar
        status_bar = tk.Frame(self.root, bg=self.BG_COLOR, padx=24, pady=12)
        status_bar.pack(fill=tk.X)

        self.status_label = tk.Label(
            status_bar,
            text="Start typing... Don't stop for more than 5 seconds.",
            font=("Helvetica", 10),
            fg=self.MUTED_COLOR,
            bg=self.BG_COLOR,
        )
        self.status_label.pack(side=tk.LEFT)

        self.stats_label = tk.Label(
            status_bar,
            text="0 words  |  5.0s",
            font=("Helvetica", 10, "bold"),
            fg=self.MUTED_COLOR,
            bg=self.BG_COLOR,
        )
        self.stats_label.pack(side=tk.RIGHT)

    def _make_button(self, parent: tk.Widget, text: str, command) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Helvetica", 9, "bold"),
            fg=self.TEXT_COLOR,
            bg=self.SURFACE_COLOR,
            activeforeground=self.TEXT_COLOR,
            activebackground="#2a2a36",
            relief=tk.FLAT,
            padx=12,
            pady=5,
            cursor="hand2",
        )

    def _bind_events(self) -> None:
        self.text.bind("<KeyPress>", self._on_key_press)
        self.progress_canvas.bind("<Configure>", lambda _e: self._update_progress_bar(self.timer.remaining()))

    def _on_key_press(self, event: tk.Event) -> None:
        # Ignore pure modifier keys so pressing Shift/Ctrl alone doesn't reset
        if event.keysym in {
            "Shift_L", "Shift_R", "Control_L", "Control_R",
            "Alt_L", "Alt_R", "Super_L", "Super_R", "Caps_Lock",
        }:
            return

        self.timer.record_activity()
        self.status_label.config(text="Keep writing...", fg=self.MUTED_COLOR)
        if self._tick_job is None:
            self._tick_job = self.root.after(TICK_INTERVAL_MS, self._tick)
        # Update word count after the keystroke is processed
        self.root.after_idle(self._update_stats)

    def _tick(self) -> None:
        self._tick_job = None
        if not self.timer.active:
            return

        remaining = self.timer.remaining()
        if remaining <= 0.0:
            self._delete_all_text()
            return

        self._update_progress_bar(remaining)
        self._update_danger_visuals(remaining)
        self._update_stats()
        self._tick_job = self.root.after(TICK_INTERVAL_MS, self._tick)

    def _update_progress_bar(self, remaining: float) -> None:
        width = self.progress_canvas.winfo_width()
        ratio = max(0.0, min(1.0, remaining / self.timer.limit_sec))
        fill_width = int(width * ratio)
        color = self._color_for_remaining(remaining)
        self.progress_canvas.coords(self.progress_rect, 0, 0, fill_width, 5)
        self.progress_canvas.itemconfig(self.progress_rect, fill=color)

    def _update_danger_visuals(self, remaining: float) -> None:
        color = self._color_for_remaining(remaining)
        if remaining <= 2.0:
            self.editor_frame.config(highlightbackground=self.DANGER_COLOR)
            self.status_label.config(
                text=f"KEEP TYPING! Deleting in {remaining:.1f}s...",
                fg=self.DANGER_COLOR,
            )
        elif remaining <= 3.5:
            self.editor_frame.config(highlightbackground=self.WARN_COLOR)
            self.status_label.config(text="Don't stop...", fg=self.WARN_COLOR)
        else:
            self.editor_frame.config(highlightbackground=self.SURFACE_COLOR)
            self.status_label.config(text="Keep writing...", fg=self.MUTED_COLOR)
        self.stats_label.config(fg=color)

    def _color_for_remaining(self, remaining: float) -> str:
        if remaining <= 2.0:
            return self.DANGER_COLOR
        if remaining <= 3.5:
            return self.WARN_COLOR
        return self.SAFE_COLOR

    def _delete_all_text(self) -> None:
        self.text.delete("1.0", tk.END)
        self.timer.reset()
        self.editor_frame.config(highlightbackground=self.DANGER_COLOR)
        self.status_label.config(
            text="Time's up! Everything was deleted. Start typing to try again.",
            fg=self.DANGER_COLOR,
        )
        self._update_progress_bar(0.0)
        self._update_stats()
        self.root.after(1200, lambda: self.editor_frame.config(highlightbackground=self.SURFACE_COLOR))

    def _update_stats(self) -> None:
        content = self.text.get("1.0", "end-1c").strip()
        words = len(content.split()) if content else 0
        remaining = self.timer.remaining()
        self.stats_label.config(text=f"{words} words  |  {remaining:.1f}s")

    def _insert_prompt(self) -> None:
        prompt = random.choice(WRITING_PROMPTS)
        self.prompt_label.config(text=f"Prompt: {prompt}")
        self.text.focus_set()

    def _clear_text(self) -> None:
        self.text.delete("1.0", tk.END)
        self.timer.reset()
        self.editor_frame.config(highlightbackground=self.SURFACE_COLOR)
        self.status_label.config(
            text="Cleared. Start typing... Don't stop for more than 5 seconds.",
            fg=self.MUTED_COLOR,
        )
        self._update_progress_bar(self.timer.limit_sec)
        self._update_stats()
        self.text.focus_set()

    def _save_text(self) -> None:
        content = self.text.get("1.0", "end-1c")
        if not content.strip():
            messagebox.showinfo("Nothing to save", "Write something first!")
            return
        # Pause timer while file dialog is open
        was_active = self.timer.active
        self.timer.reset()
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("Markdown files", "*.md"), ("All files", "*.*")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.status_label.config(text=f"Saved to {path}", fg=self.SAFE_COLOR)
        elif was_active:
            self.timer.record_activity()
            if self._tick_job is None:
                self._tick_job = self.root.after(TICK_INTERVAL_MS, self._tick)


def main() -> None:
    root = tk.Tk()
    DangerousWritingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
