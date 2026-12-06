import random
import time
import turtle

# Screen dimensions
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

# Gameplay constants
PLAYER_SPEED = 24
PLAYER_Y = -250
PLAYER_BULLET_SPEED = 14
ALIEN_BULLET_SPEED = 7
UFO_SPEED = 4

ALIEN_ROWS = 5
ALIEN_COLS = 10
ALIEN_X_SPACING = 52
ALIEN_Y_SPACING = 40
ALIEN_START_X = -235
ALIEN_START_Y = 200
ALIEN_STEP_X = 14
ALIEN_DROP_Y = 20

BARRIER_COUNT = 4
BARRIER_Y = -175
BARRIER_BLOCK_SIZE = 10


class SpaceInvadersGame:
    """Manages game state, entities, collisions, and the main loop."""

    def __init__(self):
        self.screen = turtle.Screen()
        self.screen.setup(width=SCREEN_WIDTH, height=SCREEN_HEIGHT)
        self.screen.bgcolor("black")
        self.screen.title("Space Invaders")
        self.screen.tracer(0)

        self.score = 0
        self.high_score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False

        self.player = None
        self.player_bullet = None
        self.bullet_active = False

        self.aliens = []
        self.alien_direction = 1
        self.alien_move_interval = 0.75
        self.last_alien_move = time.time()

        self.alien_bullets = []
        self.last_alien_shot = time.time()

        self.barriers = []

        self.ufo = None
        self.ufo_active = False
        self.ufo_direction = 1
        self.next_ufo_time = time.time() + random.uniform(10, 18)

        self.hud_pen = turtle.Turtle()
        self.hud_pen.hideturtle()
        self.hud_pen.penup()
        self.hud_pen.color("white")

        self.msg_pen = turtle.Turtle()
        self.msg_pen.hideturtle()
        self.msg_pen.penup()
        self.msg_pen.color("white")

        self._setup_controls()
        self.reset_game()

    def _setup_controls(self):
        self.screen.listen()
        self.screen.onkeypress(self.move_left, "Left")
        self.screen.onkeypress(self.move_right, "Right")
        self.screen.onkeypress(self.move_left, "a")
        self.screen.onkeypress(self.move_right, "d")
        self.screen.onkeypress(self.fire_bullet, "space")
        self.screen.onkeypress(self.fire_bullet, "Up")
        self.screen.onkeypress(self.fire_bullet, "w")
        self.screen.onkeypress(self.restart_if_game_over, "r")
        self.screen.onkeypress(self.restart_if_game_over, "R")
        self.screen.onkeypress(self.quit_game, "Escape")

    def reset_game(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False
        self.msg_pen.clear()

        self._clear_entities()
        self._create_player()
        self._create_player_bullet()
        self._create_barriers()
        self._create_aliens()
        self._create_ufo()
        self._update_hud()

    def _clear_entities(self):
        for t in (self.player, self.player_bullet, self.ufo):
            if t is not None:
                t.hideturtle()
        for alien_data in self.aliens:
            alien_data["turtle"].hideturtle()
        for b in self.alien_bullets:
            b.hideturtle()
        for block in self.barriers:
            block.hideturtle()

        self.aliens.clear()
        self.alien_bullets.clear()
        self.barriers.clear()

    def _create_player(self):
        self.player = turtle.Turtle()
        self.player.shape("triangle")
        self.player.color("#00FF66")
        self.player.penup()
        self.player.setheading(90)
        self.player.shapesize(stretch_wid=1.3, stretch_len=1.5)
        self.player.goto(0, PLAYER_Y)

    def _create_player_bullet(self):
        self.player_bullet = turtle.Turtle()
        self.player_bullet.shape("square")
        self.player_bullet.color("#FFFF00")
        self.player_bullet.penup()
        self.player_bullet.shapesize(stretch_wid=0.7, stretch_len=0.2)
        self.player_bullet.hideturtle()
        self.bullet_active = False

    def _create_ufo(self):
        self.ufo = turtle.Turtle()
        self.ufo.shape("circle")
        self.ufo.color("#FF3366")
        self.ufo.penup()
        self.ufo.shapesize(stretch_wid=0.9, stretch_len=2.0)
        self.ufo.hideturtle()
        self.ufo_active = False
        self.next_ufo_time = time.time() + random.uniform(10, 18)

    def _create_barriers(self):
        # Classic arch-shaped destructible barriers
        pattern = [
            "0111110",
            "1111111",
            "1111111",
            "1100011",
            "1100011",
        ]
        spacing = SCREEN_WIDTH // (BARRIER_COUNT + 1)
        for i in range(BARRIER_COUNT):
            center_x = -SCREEN_WIDTH // 2 + spacing * (i + 1)
            start_x = center_x - (len(pattern[0]) * BARRIER_BLOCK_SIZE) // 2
            for row_idx, row in enumerate(pattern):
                for col_idx, cell in enumerate(row):
                    if cell == "1":
                        block = turtle.Turtle()
                        block.shape("square")
                        block.color("#00CC66")
                        block.penup()
                        block.shapesize(stretch_wid=0.45, stretch_len=0.45)
                        bx = start_x + col_idx * BARRIER_BLOCK_SIZE
                        by = BARRIER_Y - row_idx * BARRIER_BLOCK_SIZE
                        block.goto(bx, by)
                        self.barriers.append(block)

    def _create_aliens(self):
        row_styles = [
            ("#FF5555", "turtle", 30),   # Top row
            ("#FFAA00", "square", 20),   # Row 2
            ("#FFAA00", "square", 20),   # Row 3
            ("#55CCFF", "circle", 10),   # Row 4
            ("#55CCFF", "circle", 10),   # Bottom row
        ]
        self.alien_direction = 1
        self.alien_move_interval = max(0.25, 0.85 - (self.level - 1) * 0.1)
        self.last_alien_move = time.time()

        for row in range(ALIEN_ROWS):
            color, shape, points = row_styles[row]
            for col in range(ALIEN_COLS):
                alien = turtle.Turtle()
                alien.shape(shape)
                alien.color(color)
                alien.penup()
                alien.shapesize(stretch_wid=1.1, stretch_len=1.1)
                if shape == "turtle":
                    alien.setheading(270)
                x = ALIEN_START_X + col * ALIEN_X_SPACING
                y = ALIEN_START_Y - row * ALIEN_Y_SPACING
                alien.goto(x, y)
                self.aliens.append({"turtle": alien, "points": points})

    def _update_hud(self):
        self.hud_pen.clear()
        self.hud_pen.goto(-SCREEN_WIDTH // 2 + 20, SCREEN_HEIGHT // 2 - 35)
        self.hud_pen.write(
            f"SCORE: {self.score}   HIGH: {self.high_score}   LIVES: {self.lives}   LEVEL: {self.level}",
            align="left",
            font=("Courier", 14, "bold"),
        )

    def move_left(self):
        if self.game_over:
            return
        new_x = self.player.xcor() - PLAYER_SPEED
        if new_x > -SCREEN_WIDTH // 2 + 30:
            self.player.setx(new_x)

    def move_right(self):
        if self.game_over:
            return
        new_x = self.player.xcor() + PLAYER_SPEED
        if new_x < SCREEN_WIDTH // 2 - 30:
            self.player.setx(new_x)

    def fire_bullet(self):
        if self.game_over or self.bullet_active:
            return
        self.bullet_active = True
        self.player_bullet.goto(self.player.xcor(), self.player.ycor() + 18)
        self.player_bullet.showturtle()

    def restart_if_game_over(self):
        if self.game_over:
            self.reset_game()

    def quit_game(self):
        self.screen.bye()

    def _move_player_bullet(self):
        if not self.bullet_active:
            return
        self.player_bullet.sety(self.player_bullet.ycor() + PLAYER_BULLET_SPEED)

        if self.player_bullet.ycor() > SCREEN_HEIGHT // 2 - 10:
            self._deactivate_player_bullet()
            return

        # Check collision with barriers
        for block in self.barriers[:]:
            if self.player_bullet.distance(block) < 14:
                block.hideturtle()
                self.barriers.remove(block)
                self._deactivate_player_bullet()
                return

        # Check collision with UFO
        if self.ufo_active and self.player_bullet.distance(self.ufo) < 24:
            self.ufo.hideturtle()
            self.ufo_active = False
            self.next_ufo_time = time.time() + random.uniform(12, 20)
            self._add_score(random.choice([50, 100, 150, 300]))
            self._deactivate_player_bullet()
            return

        # Check collision with aliens
        for alien_data in self.aliens[:]:
            alien = alien_data["turtle"]
            if self.player_bullet.distance(alien) < 20:
                alien.hideturtle()
                self.aliens.remove(alien_data)
                self._add_score(alien_data["points"])
                self._deactivate_player_bullet()
                break

    def _deactivate_player_bullet(self):
        self.bullet_active = False
        self.player_bullet.hideturtle()

    def _add_score(self, points):
        self.score += points
        if self.score > self.high_score:
            self.high_score = self.score
        self._update_hud()

    def _move_aliens(self):
        now = time.time()
        # Speed up slightly as fewer aliens remain
        remaining_ratio = max(0.2, len(self.aliens) / (ALIEN_ROWS * ALIEN_COLS))
        current_interval = self.alien_move_interval * (0.35 + 0.65 * remaining_ratio)

        if now - self.last_alien_move < current_interval:
            return
        self.last_alien_move = now

        hit_edge = False
        for alien_data in self.aliens:
            next_x = alien_data["turtle"].xcor() + ALIEN_STEP_X * self.alien_direction
            if next_x > SCREEN_WIDTH // 2 - 30 or next_x < -SCREEN_WIDTH // 2 + 30:
                hit_edge = True
                break

        if hit_edge:
            self.alien_direction *= -1
            for alien_data in self.aliens:
                alien = alien_data["turtle"]
                alien.sety(alien.ycor() - ALIEN_DROP_Y)
        else:
            for alien_data in self.aliens:
                alien = alien_data["turtle"]
                alien.setx(alien.xcor() + ALIEN_STEP_X * self.alien_direction)

        # Check if aliens reached barriers or player ship
        for alien_data in self.aliens:
            alien = alien_data["turtle"]
            for block in self.barriers[:]:
                if alien.distance(block) < 18:
                    block.hideturtle()
                    self.barriers.remove(block)
            if alien.ycor() <= PLAYER_Y + 20 or alien.distance(self.player) < 25:
                self._trigger_game_over("ALIENS INVADED!")
                return

    def _fire_alien_bullet(self):
        now = time.time()
        shoot_interval = max(0.45, 1.3 - (self.level - 1) * 0.12)
        if not self.aliens or now - self.last_alien_shot < shoot_interval:
            return
        self.last_alien_shot = now

        shooter = random.choice(self.aliens)["turtle"]
        bullet = turtle.Turtle()
        bullet.shape("square")
        bullet.color("#FF4444")
        bullet.penup()
        bullet.shapesize(stretch_wid=0.6, stretch_len=0.2)
        bullet.goto(shooter.xcor(), shooter.ycor() - 15)
        self.alien_bullets.append(bullet)

    def _move_alien_bullets(self):
        for bullet in self.alien_bullets[:]:
            bullet.sety(bullet.ycor() - ALIEN_BULLET_SPEED)

            if bullet.ycor() < -SCREEN_HEIGHT // 2 + 10:
                bullet.hideturtle()
                self.alien_bullets.remove(bullet)
                continue

            # Hit barrier
            hit_barrier = False
            for block in self.barriers[:]:
                if bullet.distance(block) < 14:
                    block.hideturtle()
                    self.barriers.remove(block)
                    bullet.hideturtle()
                    self.alien_bullets.remove(bullet)
                    hit_barrier = True
                    break
            if hit_barrier:
                continue

            # Hit player
            if bullet.distance(self.player) < 20:
                bullet.hideturtle()
                self.alien_bullets.remove(bullet)
                self.lives -= 1
                self._update_hud()
                if self.lives <= 0:
                    self._trigger_game_over("GAME OVER")
                    return

    def _update_ufo(self):
        now = time.time()
        if not self.ufo_active:
            if now >= self.next_ufo_time:
                self.ufo_active = True
                self.ufo_direction = random.choice([-1, 1])
                start_x = -SCREEN_WIDTH // 2 - 20 if self.ufo_direction == 1 else SCREEN_WIDTH // 2 + 20
                self.ufo.goto(start_x, 245)
                self.ufo.showturtle()
        else:
            self.ufo.setx(self.ufo.xcor() + UFO_SPEED * self.ufo_direction)
            if abs(self.ufo.xcor()) > SCREEN_WIDTH // 2 + 30:
                self.ufo.hideturtle()
                self.ufo_active = False
                self.next_ufo_time = now + random.uniform(12, 22)

    def _check_wave_clear(self):
        if not self.aliens:
            self.level += 1
            for b in self.alien_bullets:
                b.hideturtle()
            self.alien_bullets.clear()
            self._deactivate_player_bullet()
            self._create_aliens()
            self._update_hud()

    def _trigger_game_over(self, reason):
        self.game_over = True
        self.msg_pen.goto(0, 20)
        self.msg_pen.write(reason, align="center", font=("Courier", 28, "bold"))
        self.msg_pen.goto(0, -20)
        self.msg_pen.write(
            "Press 'R' to Restart or 'Esc' to Quit",
            align="center",
            font=("Courier", 14, "normal"),
        )

    def run(self):
        while True:
            try:
                if not self.game_over:
                    self._move_player_bullet()
                    self._move_aliens()
                    self._fire_alien_bullet()
                    self._move_alien_bullets()
                    self._update_ufo()
                    self._check_wave_clear()
                self.screen.update()
                time.sleep(0.016)
            except turtle.Terminator:
                break


if __name__ == "__main__":
    game = SpaceInvadersGame()
    game.run()
