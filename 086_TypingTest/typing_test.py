from __future__ import annotations

import random
import time
import tkinter as tk
from tkinter import ttk

SAMPLE_TEXTS = [
    (
        "The quick brown fox jumps over the lazy dog while the morning sun "
        "casts long shadows across the quiet meadow. Typing with steady rhythm "
        "and accuracy builds lasting speed over time."
    ),
    (
        "Software engineering is the art of breaking complex problems into "
        "small, reliable pieces. Clear naming, thoughtful structure, and "
        "consistent testing make every codebase easier to maintain."
    ),
    (
        "In the middle of difficulty lies opportunity. Every great project "
        "begins with a single line of code, a curious mind, and the patience "
        "to refine each detail until it works seamlessly."
    ),
    (
        "Python empowers developers to build desktop interfaces, web services, "
        "and data pipelines with readable syntax. Practicing daily helps your "
        "fingers find each key without looking down."
    ),
]

TEST_DURATION_SECONDS = 60


class TypingSpeedApp(tk.Tk):

    def __init__(self) -> None:
        super().__init__()
        self.title("Typing Speed Test")
        self.geometry("860x560")
        self.minsize(720, 480)
        self.configure(padx=20, pady=20)

        self.target_text: str = ""
        self.start_time: float | None = None
        self.running: bool = False
        self.finished: bool = False
        self._timer_id: str | None = None

        self.wpm_var = tk.StringVar(value="0")
        self.accuracy_var = tk.StringVar(value="100%")
        self.time_var = tk.StringVar(value=f"{TEST_DURATION_SECONDS}s")
        self.status_var = tk.StringVar(value="Start typing below to begin the 60-second test.")

        self._build_ui()
        self._load_new_text()

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # Header
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Typing Speed Assessment", font=("TkDefaultFont", 16, "bold")).pack(
            side="left"
        )
        ttk.Button(header, text="New Text / Restart", command=self._load_new_text).pack(
            side="right"
        )

        # Live stats bar
        stats = ttk.Frame(self)
        stats.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for idx in range(3):
            stats.columnconfigure(idx, weight=1)

        self._stat_card(stats, 0, "WPM", self.wpm_var)
        self._stat_card(stats, 1, "Accuracy", self.accuracy_var)
        self._stat_card(stats, 2, "Time Left", self.time_var)

        # Sample text display (read-only)
        sample_frame = ttk.LabelFrame(self, text="Sample Text", padding=10)
        sample_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 12))
        sample_frame.rowconfigure(0, weight=1)
        sample_frame.columnconfigure(0, weight=1)

        self.sample_display = tk.Text(
            sample_frame,
            wrap="word",
            font=("Consolas", 14),
            height=6,
            relief="flat",
            bg="#f7f7f7",
            padx=10,
            pady=10,
            cursor="arrow",
        )
        self.sample_display.grid(row=0, column=0, sticky="nsew")
        self.sample_display.tag_configure("correct", foreground="#1b7f3b")
        self.sample_display.tag_configure("incorrect", foreground="#b42318", background="#fee4e2")
        self.sample_display.tag_configure("current", underline=True, background="#e0e7ff")
        self.sample_display.config(state="disabled")

        # User input box
        input_frame = ttk.LabelFrame(self, text="Type Here", padding=10)
        input_frame.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        input_frame.columnconfigure(0, weight=1)

        self.input_box = tk.Text(
            input_frame,
            wrap="word",
            font=("Consolas", 14),
            height=4,
            padx=10,
            pady=10,
        )
        self.input_box.grid(row=0, column=0, sticky="ew")
        self.input_box.bind("<KeyRelease>", self._on_key_release)

        # Status bar
        ttk.Label(self, textvariable=self.status_var, foreground="#444444").grid(
            row=4, column=0, sticky="w"
        )

    @staticmethod
    def _stat_card(parent: ttk.Frame, col: int, title: str, var: tk.StringVar) -> None:
        card = ttk.LabelFrame(parent, text=title, padding=8)
        card.grid(row=0, column=col, sticky="ew", padx=4)
        ttk.Label(card, textvariable=var, font=("TkDefaultFont", 18, "bold")).pack()

    def _load_new_text(self) -> None:
        if self._timer_id is not None:
            self.after_cancel(self._timer_id)
            self._timer_id = None

        choices = [t for t in SAMPLE_TEXTS if t != self.target_text] or SAMPLE_TEXTS
        self.target_text = random.choice(choices)
        self.start_time = None
        self.running = False
        self.finished = False

        self.wpm_var.set("0")
        self.accuracy_var.set("100%")
        self.time_var.set(f"{TEST_DURATION_SECONDS}s")
        self.status_var.set("Start typing below to begin the 60-second test.")

        self.sample_display.config(state="normal")
        self.sample_display.delete("1.0", "end")
        self.sample_display.insert("1.0", self.target_text)
        self.sample_display.tag_add("current", "1.0", "1.1")
        self.sample_display.config(state="disabled")

        self.input_box.config(state="normal")
        self.input_box.delete("1.0", "end")
        self.input_box.focus_set()

    def _on_key_release(self, _event: tk.Event) -> None:
        if self.finished:
            return

        typed = self.input_box.get("1.0", "end-1c")
        if not self.running and len(typed) > 0:
            self.running = True
            self.start_time = time.monotonic()
            self.status_var.set("Test in progress...")
            self._tick_timer()

        self._update_highlights_and_stats(typed)

        if len(typed) >= len(self.target_text):
            self._finish_test("Passage completed!")

    def _update_highlights_and_stats(self, typed: str) -> tuple[int, int]:
        self.sample_display.config(state="normal")
        self.sample_display.tag_remove("correct", "1.0", "end")
        self.sample_display.tag_remove("incorrect", "1.0", "end")
        self.sample_display.tag_remove("current", "1.0", "end")

        correct_chars = 0
        compare_len = min(len(typed), len(self.target_text))
        for i in range(compare_len):
            start_idx = f"1.{i}"
            end_idx = f"1.{i + 1}"
            if typed[i] == self.target_text[i]:
                self.sample_display.tag_add("correct", start_idx, end_idx)
                correct_chars += 1
            else:
                self.sample_display.tag_add("incorrect", start_idx, end_idx)

        if compare_len < len(self.target_text):
            self.sample_display.tag_add("current", f"1.{compare_len}", f"1.{compare_len + 1}")

        self.sample_display.config(state="disabled")

        total_typed = len(typed)
        accuracy = (correct_chars / total_typed * 100) if total_typed > 0 else 100.0
        self.accuracy_var.set(f"{accuracy:.0f}%")

        if self.start_time is not None:
            elapsed = max(0.5, time.monotonic() - self.start_time)
            wpm = (correct_chars / 5.0) / (elapsed / 60.0)
            self.wpm_var.set(f"{wpm:.0f}")

        return correct_chars, total_typed

    def _tick_timer(self) -> None:
        if not self.running or self.start_time is None or self.finished:
            return

        elapsed = time.monotonic() - self.start_time
        remaining = max(0.0, TEST_DURATION_SECONDS - elapsed)
        self.time_var.set(f"{int(remaining)}s")

        typed = self.input_box.get("1.0", "end-1c")
        self._update_highlights_and_stats(typed)

        if remaining <= 0:
            self._finish_test("Time's up!")
        else:
            self._timer_id = self.after(100, self._tick_timer)

    def _finish_test(self, reason: str) -> None:
        self.running = False
        self.finished = True
        if self._timer_id is not None:
            self.after_cancel(self._timer_id)
            self._timer_id = None

        self.input_box.config(state="disabled")
        self.status_var.set(
            f"{reason} Final Speed: {self.wpm_var.get()} WPM | Accuracy: {self.accuracy_var.get()}"
        )


if __name__ == "__main__":
    app = TypingSpeedApp()
    app.mainloop()
