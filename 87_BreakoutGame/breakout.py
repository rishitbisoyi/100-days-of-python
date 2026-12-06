from __future__ import annotations

import random
import tkinter as tk
from dataclasses import dataclass

WIDTH = 640
HEIGHT = 520
PADDLE_WIDTH = 100
PADDLE_HEIGHT = 14
PADDLE_Y = HEIGHT - 36
PADDLE_SPEED = 8

BALL_RADIUS = 8
BASE_BALL_SPEED = 5.0

BRICK_ROWS = 5
BRICK_COLS = 10
BRICK_PADDING = 4
BRICK_TOP_OFFSET = 56
BRICK_HEIGHT = 22
ROW_COLORS = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#3b82f6"]
ROW_POINTS = [50, 40, 30, 20, 10]


@dataclass
class Brick:
    item_id: int
    points: int


class BreakoutGame(tk.Tk):

    def __init__(self) -> None:
        super().__init__()
        self.title("Breakout")
        self.resizable(False, False)

        self.canvas = tk.Canvas(self, width=WIDTH, height=HEIGHT, bg="#111827", highlightthickness=0)
        self.canvas.pack()

        self.score = 0
        self.lives = 3
        self.level = 1
        self.ball_launched = False
        self.paused = False
        self.game_over = False

        self.ball_dx = BASE_BALL_SPEED
        self.ball_dy = -BASE_BALL_SPEED
        self.keys_held: set[str] = set()

        self.bricks: list[Brick] = []
        self.paddle_id: int = 0
        self.ball_id: int = 0
        self.hud_id: int = 0
        self.banner_id: int | None = None

        self._bind_controls()
        self._init_game()
        self._game_loop()

    def _bind_controls(self) -> None:
        self.bind("<KeyPress>", self._on_key_press)
        self.bind("<KeyRelease>", self._on_key_release)
        self.canvas.bind("<Motion>", self._on_mouse_move)

    def _on_key_press(self, event: tk.Event) -> None:
        key = event.keysym.lower()
        self.keys_held.add(key)

        if key == "space":
            if self.game_over:
                self._restart_game()
            elif not self.ball_launched:
                self.ball_launched = True
                self._clear_banner()
            else:
                self.paused = not self.paused
                if self.paused:
                    self._show_banner("PAUSED\nPress SPACE to resume")
                else:
                    self._clear_banner()
        elif key == "r" and self.game_over:
            self._restart_game()

    def _on_key_release(self, event: tk.Event) -> None:
        self.keys_held.discard(event.keysym.lower())

    def _on_mouse_move(self, event: tk.Event) -> None:
        if self.paused or self.game_over:
            return
        half = PADDLE_WIDTH / 2
        x = max(half, min(WIDTH - half, event.x))
        self.canvas.coords(
            self.paddle_id,
            x - half,
            PADDLE_Y,
            x + half,
            PADDLE_Y + PADDLE_HEIGHT,
        )
        if not self.ball_launched:
            self._snap_ball_to_paddle()

    def _init_game(self) -> None:
        self.canvas.delete("all")
        self.hud_id = self.canvas.create_text(
            12,
            16,
            anchor="w",
            fill="#f9fafb",
            font=("Consolas", 13, "bold"),
            text="",
        )
        self._update_hud()

        px = WIDTH / 2
        self.paddle_id = self.canvas.create_rectangle(
            px - PADDLE_WIDTH / 2,
            PADDLE_Y,
            px + PADDLE_WIDTH / 2,
            PADDLE_Y + PADDLE_HEIGHT,
            fill="#e5e7eb",
            outline="",
        )
        self.ball_id = self.canvas.create_oval(0, 0, 0, 0, fill="#38bdf8", outline="")
        self._build_bricks()
        self._reset_ball()

    def _restart_game(self) -> None:
        self.score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False
        self.paused = False
        self._init_game()

    def _build_bricks(self) -> None:
        self.bricks.clear()
        total_padding = BRICK_PADDING * (BRICK_COLS + 1)
        brick_w = (WIDTH - total_padding) / BRICK_COLS

        for row in range(BRICK_ROWS):
            color = ROW_COLORS[row % len(ROW_COLORS)]
            points = ROW_POINTS[row % len(ROW_POINTS)]
            y1 = BRICK_TOP_OFFSET + row * (BRICK_HEIGHT + BRICK_PADDING)
            y2 = y1 + BRICK_HEIGHT
            for col in range(BRICK_COLS):
                x1 = BRICK_PADDING + col * (brick_w + BRICK_PADDING)
                x2 = x1 + brick_w
                item = self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
                self.bricks.append(Brick(item_id=item, points=points))

    def _reset_ball(self) -> None:
        self.ball_launched = False
        speed = BASE_BALL_SPEED + (self.level - 1) * 0.6
        self.ball_dx = random.choice([-1, 1]) * speed * 0.85
        self.ball_dy = -speed
        self._snap_ball_to_paddle()
        self._show_banner(f"LEVEL {self.level}\nPress SPACE to launch")

    def _snap_ball_to_paddle(self) -> None:
        px1, py1, px2, _ = self.canvas.coords(self.paddle_id)
        cx = (px1 + px2) / 2
        cy = py1 - BALL_RADIUS - 1
        self.canvas.coords(
            self.ball_id,
            cx - BALL_RADIUS,
            cy - BALL_RADIUS,
            cx + BALL_RADIUS,
            cy + BALL_RADIUS,
        )

    def _update_hud(self) -> None:
        self.canvas.itemconfigure(
            self.hud_id,
            text=f"Score: {self.score}    Lives: {self.lives}    Level: {self.level}",
        )

    def _show_banner(self, text: str) -> None:
        self._clear_banner()
        self.banner_id = self.canvas.create_text(
            WIDTH / 2,
            HEIGHT / 2 + 20,
            text=text,
            fill="#f9fafb",
            font=("Consolas", 18, "bold"),
            justify="center",
        )

    def _clear_banner(self) -> None:
        if self.banner_id is not None:
            self.canvas.delete(self.banner_id)
            self.banner_id = None

    def _move_paddle_keyboard(self) -> None:
        dx = 0
        if "left" in self.keys_held or "a" in self.keys_held:
            dx -= PADDLE_SPEED
        if "right" in self.keys_held or "d" in self.keys_held:
            dx += PADDLE_SPEED
        if dx == 0:
            return

        x1, y1, x2, y2 = self.canvas.coords(self.paddle_id)
        if x1 + dx < 0:
            dx = -x1
        elif x2 + dx > WIDTH:
            dx = WIDTH - x2
        self.canvas.move(self.paddle_id, dx, 0)
        if not self.ball_launched:
            self._snap_ball_to_paddle()

    def _step_ball(self) -> None:
        self.canvas.move(self.ball_id, self.ball_dx, self.ball_dy)
        bx1, by1, bx2, by2 = self.canvas.coords(self.ball_id)

        # Wall collisions
        if bx1 <= 0:
            self.ball_dx = abs(self.ball_dx)
        elif bx2 >= WIDTH:
            self.ball_dx = -abs(self.ball_dx)

        if by1 <= 0:
            self.ball_dy = abs(self.ball_dy)

        # Bottom out -> lose life
        if by2 >= HEIGHT:
            self.lives -= 1
            self._update_hud()
            if self.lives <= 0:
                self.game_over = True
                self._show_banner(f"GAME OVER\nFinal Score: {self.score}\nPress SPACE to play again")
            else:
                self._reset_ball()
            return

        # Paddle collision
        px1, py1, px2, py2 = self.canvas.coords(self.paddle_id)
        if self.ball_dy > 0 and bx2 >= px1 and bx1 <= px2 and by2 >= py1 and by1 <= py2:
            paddle_center = (px1 + px2) / 2
            ball_center = (bx1 + bx2) / 2
            offset = (ball_center - paddle_center) / (PADDLE_WIDTH / 2)
            speed = (self.ball_dx**2 + self.ball_dy**2) ** 0.5
            self.ball_dx = offset * speed * 0.9
            self.ball_dy = -max(2.5, (max(1.0, speed**2 - self.ball_dx**2)) ** 0.5)

        # Brick collisions
        for brick in list(self.bricks):
            rx1, ry1, rx2, ry2 = self.canvas.coords(brick.item_id)
            if bx2 >= rx1 and bx1 <= rx2 and by2 >= ry1 and by1 <= ry2:
                self.canvas.delete(brick.item_id)
                self.bricks.remove(brick)
                self.score += brick.points
                self._update_hud()

                overlap_left = bx2 - rx1
                overlap_right = rx2 - bx1
                overlap_top = by2 - ry1
                overlap_bottom = ry2 - by1
                min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
                if min_overlap in (overlap_left, overlap_right):
                    self.ball_dx = -self.ball_dx
                else:
                    self.ball_dy = -self.ball_dy
                break

        if not self.bricks:
            self.level += 1
            self._update_hud()
            self._build_bricks()
            self._reset_ball()

    def _game_loop(self) -> None:
        if not self.paused and not self.game_over:
            self._move_paddle_keyboard()
            if self.ball_launched:
                self._step_ball()
        self.after(16, self._game_loop)


if __name__ == "__main__":
    game = BreakoutGame()
    game.mainloop()
