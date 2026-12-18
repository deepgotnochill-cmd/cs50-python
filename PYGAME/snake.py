import pygame
import random
import math
import sys

pygame.init()

# ================= CONFIGURATION =================

WIDTH = 800
HEIGHT = 640
CELL = 25
TOP = 65

COLS = WIDTH // CELL
ROWS = (HEIGHT - TOP) // CELL

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("NEON SNAKE | Arcade Edition")

clock = pygame.time.Clock()

# ================= COLORS =================

BACKGROUND = (9, 13, 23)
GRID = (19, 27, 39)
GREEN = (45, 255, 140)
DARK_GREEN = (15, 130, 75)
RED = (255, 65, 100)
WHITE = (240, 245, 255)
GRAY = (130, 145, 165)

font = pygame.font.SysFont("consolas", 24, bold=True)
small_font = pygame.font.SysFont("consolas", 16)
large_font = pygame.font.SysFont("consolas", 56, bold=True)

high_score = 0


# ================= PARTICLES =================

class Particle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1, 5)

        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = 255
        self.size = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 7

    def draw(self):
        alpha = max(0, self.life)

        surface = pygame.Surface(
            (self.size * 2, self.size * 2),
            pygame.SRCALPHA
        )

        pygame.draw.circle(
            surface,
            (*GREEN, alpha),
            (self.size, self.size),
            self.size
        )

        screen.blit(surface, (int(self.x), int(self.y)))


# ================= GAME =================

class SnakeGame:

    def __init__(self):
        self.reset()

    def reset(self):
        self.snake = [
            (COLS // 2, ROWS // 2),
            (COLS // 2 - 1, ROWS // 2),
            (COLS // 2 - 2, ROWS // 2)
        ]

        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.score = 0
        self.speed = 8
        self.game_over = False
        self.paused = False
        self.won = False

        self.particles = []
        self.food = self.spawn_food()

    def spawn_food(self):
        available = [
            (x, y)
            for x in range(COLS)
            for y in range(ROWS)
            if (x, y) not in self.snake
        ]

        return random.choice(available) if available else None

    def change_direction(self, direction):
        if direction != (
            -self.direction[0],
            -self.direction[1]
        ):
            self.next_direction = direction

    def update(self):
        global high_score

        if self.game_over or self.paused:
            return

        self.direction = self.next_direction

        x, y = self.snake[0]
        dx, dy = self.direction

        new_head = (x + dx, y + dy)

        eating = new_head == self.food

        body = self.snake if eating else self.snake[:-1]

        # Collision detection
        if (
            new_head[0] < 0
            or new_head[0] >= COLS
            or new_head[1] < 0
            or new_head[1] >= ROWS
            or new_head in body
        ):
            self.game_over = True
            return

        self.snake.insert(0, new_head)

        if eating:
            self.score += 10
            high_score = max(high_score, self.score)

            self.speed = min(22, 8 + self.score // 50)

            fx = self.food[0] * CELL + CELL // 2
            fy = self.food[1] * CELL + TOP + CELL // 2

            for _ in range(25):
                self.particles.append(Particle(fx, fy))

            self.food = self.spawn_food()

            if self.food is None:
                self.won = True
                self.game_over = True

        else:
            self.snake.pop()

    def draw_grid(self):
        for x in range(0, WIDTH, CELL):
            pygame.draw.line(
                screen, GRID,
                (x, TOP),
                (x, HEIGHT)
            )

        for y in range(TOP, HEIGHT, CELL):
            pygame.draw.line(
                screen, GRID,
                (0, y),
                (WIDTH, y)
            )

    def draw_food(self):
        if self.food is None:
            return

        x = self.food[0] * CELL + CELL // 2
        y = self.food[1] * CELL + TOP + CELL // 2

        pulse = math.sin(pygame.time.get_ticks() / 150) * 2

        glow = pygame.Surface((80, 80), pygame.SRCALPHA)

        for radius in range(30, 8, -3):
            alpha = int(60 * (1 - radius / 35))

            pygame.draw.circle(
                glow,
                (*RED, alpha),
                (40, 40),
                radius
            )

        screen.blit(glow, (x - 40, y - 40))

        pygame.draw.circle(
            screen, RED,
            (x, y),
            int(8 + pulse)
        )

        pygame.draw.circle(
            screen,
            (255, 200, 210),
            (x - 3, y - 3),
            3
        )

    def draw_snake(self):
        for i in range(len(self.snake) - 1, -1, -1):

            x, y = self.snake[i]

            rect = pygame.Rect(
                x * CELL + 2,
                y * CELL + TOP + 2,
                CELL - 4,
                CELL - 4
            )

            intensity = max(0.35, 1 - i * 0.025)

            color = tuple(
                int(c * intensity) for c in GREEN
            )

            pygame.draw.rect(
                screen,
                color,
                rect,
                border_radius=7
            )

            if i == 0:
                pygame.draw.rect(
                    screen,
                    WHITE,
                    rect,
                    width=1,
                    border_radius=7
                )

                self.draw_eyes(rect)

    def draw_eyes(self, rect):
        cx, cy = rect.center
        dx, dy = self.direction

        if dx != 0:
            eyes = [
                (cx + dx * 5, cy - 5),
                (cx + dx * 5, cy + 5)
            ]
        else:
            eyes = [
                (cx - 5, cy + dy * 5),
                (cx + 5, cy + dy * 5)
            ]

        for eye in eyes:
            pygame.draw.circle(screen, WHITE, eye, 4)
            pygame.draw.circle(screen, BACKGROUND, eye, 2)

    def draw_hud(self):
        pygame.draw.rect(
            screen,
            (13, 19, 31),
            (0, 0, WIDTH, TOP)
        )

        title = font.render("NEON SNAKE", True, GREEN)
        screen.blit(title, (20, 20))

        score_text = font.render(
            f"SCORE: {self.score:04}", True, WHITE
        )

        best_text = small_font.render(
            f"BEST: {high_score:04}", True, GRAY
        )

        screen.blit(score_text, (WIDTH - 200, 10))
        screen.blit(best_text, (WIDTH - 200, 39))

        level = 1 + self.score // 50

        level_text = small_font.render(
            f"LEVEL {level}", True, GREEN
        )

        screen.blit(level_text, (WIDTH // 2 - 35, 25))

        pygame.draw.line(
            screen, DARK_GREEN,
            (0, TOP),
            (WIDTH, TOP),
            2
        )

    def centered_text(self, text, selected_font, color, y):
        rendered = selected_font.render(text, True, color)

        rect = rendered.get_rect(
            center=(WIDTH // 2, y)
        )

        screen.blit(rendered, rect)

    def draw_overlay(self):
        overlay = pygame.Surface(
            (WIDTH, HEIGHT), pygame.SRCALPHA
        )

        overlay.fill((0, 0, 0, 205))
        screen.blit(overlay, (0, 0))

        if self.game_over:
            title = "YOU WIN!" if self.won else "GAME OVER"

            self.centered_text(
                title,
                large_font,
                GREEN if self.won else RED,
                HEIGHT // 2 - 100
            )

            self.centered_text(
                f"FINAL SCORE: {self.score}",
                font, WHITE,
                HEIGHT // 2 - 25
            )

            self.centered_text(
                f"HIGH SCORE: {high_score}",
                font, GREEN,
                HEIGHT // 2 + 15
            )

            self.centered_text(
                "Press R to restart",
                font, WHITE,
                HEIGHT // 2 + 85
            )

            self.centered_text(
                "Press ESC to exit",
                small_font, GRAY,
                HEIGHT // 2 + 125
            )

        elif self.paused:
            self.centered_text(
                "PAUSED",
                large_font, GREEN,
                HEIGHT // 2 - 40
            )

            self.centered_text(
                "Press SPACE to resume",
                font, WHITE,
                HEIGHT // 2 + 35
            )

    def draw(self):
        screen.fill(BACKGROUND)

        self.draw_grid()
        self.draw_food()
        self.draw_snake()

        for particle in self.particles[:]:
            if not self.paused:
                particle.update()

            particle.draw()

            if particle.life <= 0:
                self.particles.remove(particle)

        self.draw_hud()

        if self.game_over or self.paused:
            self.draw_overlay()

        pygame.display.flip()


# ================= MAIN LOOP =================

game = SnakeGame()
movement_timer = 0

controls = {
    pygame.K_UP: (0, -1),
    pygame.K_w: (0, -1),

    pygame.K_DOWN: (0, 1),
    pygame.K_s: (0, 1),

    pygame.K_LEFT: (-1, 0),
    pygame.K_a: (-1, 0),

    pygame.K_RIGHT: (1, 0),
    pygame.K_d: (1, 0)
}

running = True

while running:

    dt = clock.tick(60) / 1000

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            elif event.key == pygame.K_r:
                game.reset()
                movement_timer = 0

            elif event.key == pygame.K_SPACE:
                if not game.game_over:
                    game.paused = not game.paused
                    movement_timer = 0

            elif event.key in controls:
                if not game.paused and not game.game_over:
                    game.change_direction(
                        controls[event.key]
                    )

    if not game.paused and not game.game_over:

        movement_timer += dt

        while movement_timer >= 1 / game.speed:
            movement_timer -= 1 / game.speed
            game.update()

            if game.game_over:
                break

    game.draw()

pygame.quit()
sys.exit()