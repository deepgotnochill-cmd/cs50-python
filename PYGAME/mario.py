import math
import random
import pygame as pg


# ============================================================
# SUPER MARIO DELUXE
# ============================================================

W, H = 960, 540
GROUND = 450
STEP = 1 / 120

INK = (24, 30, 48)
GOLD = (255, 210, 65)
WHITE = (255, 250, 235)
RED = (230, 55, 65)
BLUE = (48, 99, 201)
SKIN = (255, 205, 158)

THEMES = [
    (
        "SUNLIT VALLEY",
        (100, 185, 250),
        (218, 247, 255),
        (65, 155, 112),
    ),
    (
        "AMBER HIGHLANDS",
        (105, 75, 155),
        (255, 190, 130),
        (174, 108, 83),
    ),
    (
        "MOONLIGHT KEEP",
        (22, 31, 72),
        (100, 116, 170),
        (63, 83, 130),
    ),
]

FONTS = {}


# ============================================================
# UTILITIES
# ============================================================

def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def approach(value, target, amount):
    return value + clamp(target - value, -amount, amount)


def rect(surface, color, rectangle, radius=0):
    pg.draw.rect(
        surface,
        color,
        rectangle,
        border_radius=radius,
    )


def label(surface, text, position, size=22,
          color=WHITE, center=False):

    if size not in FONTS:
        FONTS[size] = pg.font.Font(None, size)

    image = FONTS[size].render(str(text), True, color)

    if center:
        surface.blit(
            image,
            image.get_rect(center=position),
        )
    else:
        surface.blit(image, position)


# ============================================================
# PHYSICS ENGINE
# ============================================================

class Body:

    def __init__(self, x, y, width, height):
        self.pos = pg.Vector2(x, y)
        self.r = pg.Rect(x, y, width, height)
        self.v = pg.Vector2()
        self.ground = False

    def move(self, dt, tiles, hit=None):

        # Horizontal collision
        self.pos.x += self.v.x * dt
        self.r.x = round(self.pos.x)

        for tile in tiles:

            if self.r.colliderect(tile.r):

                if self.v.x > 0:
                    self.r.right = tile.r.left

                elif self.v.x < 0:
                    self.r.left = tile.r.right

                self.pos.x = self.r.x
                self.v.x = 0

        # Vertical collision
        self.pos.y += self.v.y * dt
        self.r.y = round(self.pos.y)

        self.ground = False

        for tile in tiles:

            if self.r.colliderect(tile.r):

                if self.v.y > 0:
                    self.r.bottom = tile.r.top
                    self.ground = True

                elif self.v.y < 0:
                    self.r.top = tile.r.bottom

                    if hit:
                        hit(tile)

                self.pos.y = self.r.y
                self.v.y = 0

        # Maintain stable ground contact
        probe = self.r.move(0, 1)

        if self.v.y >= 0:
            self.ground = any(
                probe.colliderect(tile.r)
                for tile in tiles
            )


# ============================================================
# WORLD TILES
# ============================================================

class Tile:

    def __init__(self, x, y, width, height, kind):
        self.r = pg.Rect(x, y, width, height)
        self.kind = kind
        self.bump = 0

    def draw(self, surface, camera):

        offset = 0

        if self.bump > 0:
            offset = -round(
                7 * math.sin(self.bump * math.pi / 0.18)
            )

        r = self.r.move(-camera, offset)

        if self.kind == "ground":

            rect(surface, (116, 73, 55), r)

            rect(
                surface,
                (72, 177, 101),
                (r.x, r.y, r.w, 12),
            )

            rect(
                surface,
                (145, 220, 111),
                (r.x, r.y, r.w, 4),
            )

            start = max(r.x + 12, 0)

            for x in range(start, min(r.right, W), 24):

                pg.draw.line(
                    surface,
                    (139, 90, 65),
                    (x, r.y + 25),
                    (x + 7, r.y + 31),
                    3,
                )

        elif self.kind == "pipe":

            rect(surface, (30, 116, 82), r, 5)

            rect(
                surface,
                (75, 205, 125),
                (r.x + 7, r.y, r.w // 3, r.h),
                4,
            )

            rect(
                surface,
                (24, 83, 70),
                (r.x, r.y, r.w, 16),
                5,
            )

            rect(
                surface,
                (95, 226, 145),
                (r.x + 3, r.y + 3, r.w - 6, 5),
                2,
            )

        else:

            colors = {
                "brick": (192, 99, 68),
                "question": GOLD,
                "used": (115, 111, 115),
            }

            color = colors[self.kind]

            rect(surface, INK, r, 5)
            rect(surface, color, r.inflate(-4, -4), 4)

            highlight = tuple(
                min(255, value + 35)
                for value in color
            )

            rect(
                surface,
                highlight,
                (r.x + 5, r.y + 4, r.w - 10, 4),
                2,
            )

            if self.kind == "brick":

                pg.draw.line(
                    surface,
                    (111, 60, 52),
                    (r.left + 3, r.centery),
                    (r.right - 3, r.centery),
                    2,
                )

                pg.draw.line(
                    surface,
                    (111, 60, 52),
                    (r.centerx, r.top + 5),
                    (r.centerx, r.centery),
                    2,
                )

            elif self.kind == "question":

                label(
                    surface,
                    "?",
                    r.center,
                    30,
                    INK,
                    True,
                )


# ============================================================
# ENEMY SYSTEM
# ============================================================

class Enemy(Body):

    def __init__(self, x, y):
        super().__init__(x, y, 34, 30)

        self.direction = -1
        self.alive = True

    def update(self, dt, tiles):

        self.v.x = self.direction * 85
        self.v.y = min(700, self.v.y + 1500 * dt)

        self.move(dt, tiles)

        probe = pg.Rect(
            self.r.centerx + self.direction * 22,
            self.r.bottom,
            4,
            8,
        )

        edge = self.ground and not any(
            probe.colliderect(tile.r)
            for tile in tiles
        )

        if self.v.x == 0 or edge:
            self.direction *= -1

        if self.r.top > H + 100:
            self.alive = False

    def draw(self, surface, camera, time):

        r = self.r.move(-camera, 0)

        pg.draw.ellipse(surface, (69, 43, 49), r)

        pg.draw.ellipse(
            surface,
            (181, 103, 72),
            r.inflate(-4, -5),
        )

        for x in (r.x + 9, r.right - 9):

            pg.draw.circle(
                surface,
                WHITE,
                (x, r.y + 11),
                5,
            )

            pg.draw.circle(
                surface,
                INK,
                (x - 1, r.y + 12),
                2,
            )

            pg.draw.ellipse(
                surface,
                INK,
                (
                    x - 7,
                    r.bottom - 7
                    + round(math.sin(time * 14 + x) * 2),
                    14,
                    7,
                ),
            )


# ============================================================
# MAIN GAME ENGINE
# ============================================================

class Game:

    def __init__(self):

        self.screen = pg.display.set_mode(
            (W, H),
            pg.RESIZABLE,
        )

        pg.display.set_caption("Super Mario Deluxe")

        self.canvas = pg.Surface((W, H))
        self.clock = pg.time.Clock()

        self.best = 0
        self.state = "menu"

        self.new()

    # --------------------------------------------------------
    # NEW GAME
    # --------------------------------------------------------

    def new(self):

        self.level = 0
        self.score = 0
        self.coins = 0
        self.lives = 3
        self.time = 0

        self.load()

    # --------------------------------------------------------
    # LEVEL GENERATION
    # --------------------------------------------------------

    def load(self):

        self.length = 3600 + self.level * 480

        self.tiles = []
        self.items = []
        self.enemies = []
        self.fx = []

        self.cam = 0
        self.shake = 0

        self.checkpoint = 80
        self.inv = 0

        self.coyote = 0
        self.buffer = 0

        self.combo = 0
        self.combo_time = 0

        gaps = [
            (640, 736),
            (1440, 1552),
            (2384, 2496),
        ]

        if self.level:
            gaps.append((3008, 3120))

        # Ground segments
        start = 0

        for a, b in gaps + [(self.length, self.length)]:

            self.tiles.append(
                Tile(
                    start,
                    GROUND,
                    a - start,
                    90,
                    "ground",
                )
            )

            start = b

        # Pipes
        pipes = [
            (440, 65),
            (1120, 80),
            (1880, 95),
            (2780, 70),
        ]

        for x, height in pipes:

            self.tiles.append(
                Tile(
                    x,
                    GROUND - height,
                    64,
                    height,
                    "pipe",
                )
            )

        # Floating platforms
        platforms = [
            (250, 320),
            (850, 320),
            (1260, 280),
            (1650, 320),
            (2110, 280),
            (2610, 320),
            (self.length - 450, 320),
        ]

        for x, y in platforms:

            for i in range(3):

                self.tiles.append(
                    Tile(
                        x + i * 42,
                        y,
                        42,
                        42,
                        "question" if i == 1 else "brick",
                    )
                )

                self.items.append(
                    pg.Rect(
                        x + i * 42 + 12,
                        y - 45,
                        20,
                        24,
                    )
                )

        # Coin arcs over gaps
        for a, b in gaps:

            for i in range(5):

                self.items.append(
                    pg.Rect(
                        a - 20 + i * (b - a + 40) // 4,
                        GROUND - 85
                        - round(math.sin(i * math.pi / 4) * 45),
                        20,
                        24,
                    )
                )

        # Enemies
        enemy_positions = [
            350,
            940,
            1330,
            1750,
            2240,
            2670,
            self.length - 250,
        ]

        for x in enemy_positions:

            self.enemies.append(
                Enemy(x, GROUND - 30)
            )

        # Finish flag
        self.flag = pg.Rect(
            self.length - 110,
            GROUND - 230,
            14,
            230,
        )

        self.spawn()
        self.bg = self.make_bg()

    # --------------------------------------------------------
    # PLAYER RESPAWN
    # --------------------------------------------------------

    def spawn(self):

        self.p = Body(
            self.checkpoint,
            GROUND - 44,
            32,
            44,
        )

        self.facing = 1
        self.inv = 1.6
        self.buffer = 0
        self.coyote = 0

    # --------------------------------------------------------
    # GRADIENT BACKGROUND
    # --------------------------------------------------------

    def make_bg(self):

        surface = pg.Surface((W, H))

        _, top, bottom, _ = THEMES[self.level]

        for y in range(H):

            ratio = y / H

            color = tuple(
                round(
                    top[i]
                    + (bottom[i] - top[i]) * ratio
                )
                for i in range(3)
            )

            pg.draw.line(
                surface,
                color,
                (0, y),
                (W, y),
            )

        return surface

    # --------------------------------------------------------
    # PARTICLE ENGINE
    # --------------------------------------------------------

    def burst(self, x, y, color, n=14):

        for _ in range(n):

            self.fx.append([
                pg.Vector2(x, y),
                pg.Vector2(
                    random.uniform(-180, 180),
                    random.uniform(-280, -50),
                ),
                random.uniform(0.25, 0.65),
                color,
            ])

    # --------------------------------------------------------
    # SCORE SYSTEM
    # --------------------------------------------------------

    def award(self, points):

        self.score += points
        self.best = max(self.best, self.score)

    def coin(self, x, y):

        self.coins += 1

        self.award(100)
        self.burst(x, y, GOLD)

        # Extra life every 50 coins
        if self.coins % 50 == 0:
            self.lives += 1

    def hit(self, tile):

        if tile.kind == "question":

            tile.kind = "used"
            tile.bump = 0.18

            self.coin(
                tile.r.centerx,
                tile.r.top,
            )

        elif tile.kind == "brick":

            tile.bump = 0.18

            self.burst(
                tile.r.centerx,
                tile.r.top,
                (192, 99, 68),
                5,
            )

    def hurt(self):

        self.lives -= 1
        self.shake = 0.22
        self.combo = 0

        if self.lives <= 0:
            self.state = "gameover"
        else:
            self.spawn()

    # --------------------------------------------------------
    # GAME UPDATE
    # --------------------------------------------------------

    def update(self, dt, keys):

        self.time += dt

        self.inv = max(0, self.inv - dt)
        self.shake = max(0, self.shake - dt)

        self.combo_time -= dt

        if self.combo_time <= 0:
            self.combo = 0

        self.buffer = max(0, self.buffer - dt)

        if self.p.ground:
            self.coyote = 0.11
        else:
            self.coyote = max(0, self.coyote - dt)

        p = self.p

        # Movement input
        right = keys[pg.K_d] or keys[pg.K_RIGHT]
        left = keys[pg.K_a] or keys[pg.K_LEFT]

        movement = int(right) - int(left)

        sprint = (
            keys[pg.K_LSHIFT]
            or keys[pg.K_RSHIFT]
        )

        speed = 360 if sprint else 270

        acceleration = 2100 if p.ground else 1300

        p.v.x = approach(
            p.v.x,
            movement * speed,
            acceleration * dt,
        )

        if movement:
            self.facing = movement

        # Jump buffering and coyote time
        if self.buffer > 0 and self.coyote > 0:

            p.v.y = -650

            self.buffer = 0
            self.coyote = 0

            self.burst(
                p.r.centerx,
                p.r.bottom,
                WHITE,
                5,
            )

        jump_held = (
            keys[pg.K_SPACE]
            or keys[pg.K_w]
            or keys[pg.K_UP]
        )

        # Variable jump height
        if not jump_held and p.v.y < -240:
            p.v.y = -240

        # Gravity
        p.v.y = min(
            850,
            p.v.y + 1650 * dt,
        )

        old_bottom = p.r.bottom
        falling = p.v.y > 0

        nearby = [
            tile for tile in self.tiles
            if tile.r.right > p.r.left - 100
            and tile.r.left < p.r.right + 100
        ]

        p.move(dt, nearby, self.hit)

        p.pos.x = clamp(
            p.pos.x,
            0,
            self.length - p.r.w,
        )

        p.r.x = round(p.pos.x)

        # Block animations
        for tile in self.tiles:
            tile.bump = max(0, tile.bump - dt)

        # Coin collection
        for item in self.items[:]:

            if p.r.colliderect(item):

                self.items.remove(item)
                self.coin(*item.center)

        # Enemy interactions
        for enemy in self.enemies:

            if not enemy.alive:
                continue

            enemy.update(dt, self.tiles)

            if p.r.colliderect(enemy.r):

                stomp = (
                    falling
                    and old_bottom <= enemy.r.top + 10
                )

                if stomp:

                    enemy.alive = False

                    p.v.y = -420
                    p.r.bottom = enemy.r.top
                    p.pos.y = p.r.y

                    self.combo += 1
                    self.combo_time = 2

                    self.award(200 * self.combo)

                    self.burst(
                        *enemy.r.center,
                        (235, 145, 88),
                    )

                    self.shake = 0.09

                elif self.inv <= 0:

                    self.hurt()
                    return

        # Falling into a pit
        if p.r.top > H + 100:

            self.hurt()
            return

        # Safe midpoint checkpoint
        if (
            p.ground
            and p.r.x > self.length // 2
            and self.checkpoint == 80
            and p.r.bottom == GROUND
        ):

            safe_ground = any(
                tile.kind == "ground"
                and tile.r.left + 45 <= p.r.left
                and tile.r.right - 45 >= p.r.right
                for tile in self.tiles
            )

            if safe_ground:

                self.checkpoint = p.r.x
                self.award(250)

                self.burst(
                    p.r.centerx,
                    p.r.centery,
                    (80, 240, 180),
                    25,
                )

        # Level completion
        if p.r.colliderect(self.flag):

            self.award(1000)

            if self.level == len(THEMES) - 1:

                self.state = "win"

            else:

                self.level += 1
                self.load()

            return

        # Particle physics
        for particle in self.fx:

            particle[0] += particle[1] * dt
            particle[1].y += 700 * dt
            particle[2] -= dt

        self.fx = [
            particle
            for particle in self.fx
            if particle[2] > 0
        ]

        # Smooth cinematic camera
        target = clamp(
            p.r.centerx - W * 0.42,
            0,
            self.length - W,
        )

        self.cam += (
            target - self.cam
        ) * min(1, dt * 7)

    # --------------------------------------------------------
    # BACKGROUND RENDERING
    # --------------------------------------------------------

    def draw_background(self, surface, camera):

        surface.blit(self.bg, (0, 0))

        time = self.time

        # Sun / moon glow
        celestial_color = (
            (255, 237, 180)
            if self.level < 2
            else (220, 230, 255)
        )

        glow = pg.Surface((180, 180), pg.SRCALPHA)

        for radius in range(85, 48, -4):

            pg.draw.circle(
                glow,
                (*celestial_color, 12),
                (90, 90),
                radius,
            )

        surface.blit(glow, (690, 10))

        pg.draw.circle(
            surface,
            celestial_color,
            (780, 100),
            48,
        )

        # Stars in the night world
        if self.level == 2:

            for i in range(45):

                x = (i * 137 + 53) % W
                y = (i * 73 + 31) % 270

                brightness = int(
                    175 + math.sin(time * 2 + i) * 60
                )

                pg.draw.circle(
                    surface,
                    (brightness, brightness, 255),
                    (x, y),
                    1 + i % 2,
                )

        # Parallax hills
        for layer in range(2):

            color = THEMES[self.level][3]

            color = tuple(
                clamp(
                    value + (25 if layer == 0 else -15),
                    0,
                    255,
                )
                for value in color
            )

            for i in range(-1, 6):

                x = (
                    i * 250
                    - int(camera * (0.16 + layer * 0.13))
                    % 250
                )

                pg.draw.ellipse(
                    surface,
                    color,
                    (
                        x,
                        290 + layer * 65,
                        340,
                        230,
                    ),
                )

        # Animated clouds
        for i in range(7):

            x = (
                i * 190
                - int(camera * 0.2)
                + int(time * 5)
            ) % 1300 - 150

            y = 80 + i % 3 * 40

            cloud_color = (
                (230, 240, 250)
                if self.level < 2
                else (115, 130, 180)
            )

            for dx, dy, radius in [
                (0, 0, 23),
                (28, -12, 31),
                (60, 0, 22),
            ]:

                pg.draw.circle(
                    surface,
                    cloud_color,
                    (x + dx, y + dy),
                    radius,
                )

    # --------------------------------------------------------
    # PLAYER RENDERING
    # --------------------------------------------------------

    def draw_player(self, surface, camera):

        p = self.p
        r = p.r.move(-camera, 0)

        if self.inv > 0 and int(self.inv * 12) % 2:
            return

        stride = 0

        if p.ground and abs(p.v.x) > 30:

            stride = round(
                math.sin(self.time * 20) * 5
            )

        # Character outline
        rect(
            surface,
            INK,
            (r.x + 2, r.y + 2, 28, 40),
            7,
        )

        # Hat
        rect(
            surface,
            RED,
            (r.x + 2, r.y, 28, 12),
            5,
        )

        brim_x = (
            r.x + 9
            if self.facing == 1
            else r.x - 3
        )

        rect(
            surface,
            RED,
            (brim_x, r.y + 8, 27, 5),
            2,
        )

        # Hat emblem
        pg.draw.circle(
            surface,
            WHITE,
            (r.centerx, r.y + 5),
            5,
        )

        label(
            surface,
            "M",
            (r.centerx, r.y + 5),
            12,
            RED,
            True,
        )

        # Face
        rect(
            surface,
            SKIN,
            (r.x + 5, r.y + 10, 24, 15),
            5,
        )

        # Shirt
        rect(
            surface,
            RED,
            (r.x + 3, r.y + 23, 26, 10),
            4,
        )

        # Overalls
        rect(
            surface,
            BLUE,
            (r.x + 6, r.y + 26, 21, 13),
            4,
        )

        # Eye
        eye = r.centerx + self.facing * 7

        pg.draw.circle(
            surface,
            INK,
            (eye, r.y + 15),
            2,
        )

        # Mustache
        rect(
            surface,
            (94, 55, 43),
            (eye - 5, r.y + 19, 10, 3),
            1,
        )

        # Animated boots
        for x, dy in [
            (r.x + 2, stride),
            (r.x + 18, -stride),
        ]:

            rect(
                surface,
                (85, 49, 43),
                (x, r.bottom - 7 + dy, 13, 7),
                3,
            )

        # Overall buttons
        for x in (r.x + 10, r.x + 22):

            pg.draw.circle(
                surface,
                GOLD,
                (x, r.y + 29),
                2,
            )

    # --------------------------------------------------------
    # HUD
    # --------------------------------------------------------

    def draw_hud(self, surface):

        panel = pg.Surface(
            (W - 32, 66),
            pg.SRCALPHA,
        )

        panel.fill((20, 27, 45, 210))

        surface.blit(panel, (16, 12))

        label(
            surface,
            THEMES[self.level][0],
            (30, 22),
            23,
        )

        label(
            surface,
            f"WORLD {self.level + 1}/3"
            f"   |   SCORE {self.score:06}",
            (30, 46),
            21,
        )

        label(
            surface,
            f"COINS {self.coins:02}"
            f"    LIVES {self.lives}"
            f"    BEST {self.best}",
            (510, 28),
            24,
        )

        # Progress bar
        rect(
            surface,
            (75, 85, 105),
            (510, 56, 400, 6),
            3,
        )

        progress = clamp(
            self.p.r.x / self.length,
            0,
            1,
        )

        progress_width = round(400 * progress)

        if progress_width > 0:

            rect(
                surface,
                GOLD,
                (510, 56, progress_width, 6),
                3,
            )

        # Combo indicator
        if self.combo > 1:

            label(
                surface,
                f"{self.combo}x COMBO!",
                (W // 2, 110),
                30,
                GOLD,
                True,
            )

    # --------------------------------------------------------
    # MENU SYSTEM
    # --------------------------------------------------------

    def draw_menu(self, surface):

        overlay = pg.Surface(
            (W, H),
            pg.SRCALPHA,
        )

        overlay.fill((10, 15, 30, 190))

        surface.blit(overlay, (0, 0))

        rect(
            surface,
            (16, 22, 38),
            (155, 140, 650, 270),
            22,
        )

        rect(
            surface,
            (28, 37, 60),
            (160, 145, 640, 260),
            20,
        )

        titles = {
            "menu": "SUPER MARIO DELUXE",
            "pause": "PAUSED",
            "gameover": "GAME OVER",
            "win": "ADVENTURE COMPLETE!",
        }

        label(
            surface,
            titles[self.state],
            (W // 2, 200),
            52,
            GOLD,
            True,
        )

        if self.state == "menu":

            subtitle = "THREE WORLDS. ONE ADVENTURE."
            instruction = "PRESS ENTER TO START"

        elif self.state == "pause":

            subtitle = "Your adventure awaits."
            instruction = "PRESS ESC TO RESUME"

        elif self.state == "win":

            subtitle = f"FINAL SCORE: {self.score}"
            instruction = "PRESS R TO PLAY AGAIN"

        else:

            subtitle = f"SCORE: {self.score}"
            instruction = "PRESS R TO TRY AGAIN"

        label(
            surface,
            subtitle,
            (W // 2, 247),
            24,
            WHITE,
            True,
        )

        rect(
            surface,
            GOLD,
            (280, 278, 400, 48),
            10,
        )

        label(
            surface,
            instruction,
            (W // 2, 302),
            28,
            INK,
            True,
        )

        label(
            surface,
            "A / D: Move   |   SPACE: Jump   |   SHIFT: Sprint",
            (W // 2, 355),
            23,
            WHITE,
            True,
        )

        label(
            surface,
            "DELUXE EDITION",
            (W // 2, 385),
            18,
            (155, 165, 190),
            True,
        )

    # --------------------------------------------------------
    # MAIN RENDERER
    # --------------------------------------------------------

    def draw(self):

        surface = self.canvas

        camera = round(
            self.cam
            + random.uniform(-5, 5)
            * min(1, self.shake * 8)
        )

        self.draw_background(surface, camera)

        # Render visible tiles
        for tile in self.tiles:

            if (
                tile.r.right >= camera
                and tile.r.left <= camera + W
            ):

                tile.draw(surface, camera)

        # Animated coins
        for item in self.items:

            x, y = item.center

            if not camera - 30 <= x <= camera + W + 30:
                continue

            y += round(
                math.sin(self.time * 5 + x) * 4
            )

            width = 5 + round(
                abs(math.sin(self.time * 6 + x)) * 15
            )

            r = pg.Rect(
                x - camera - width // 2,
                y - 12,
                width,
                24,
            )

            pg.draw.ellipse(
                surface,
                (146, 93, 34),
                r,
            )

            pg.draw.ellipse(
                surface,
                GOLD,
                r.inflate(-2, -2),
            )

            if width > 9:

                pg.draw.line(
                    surface,
                    (255, 245, 165),
                    (r.centerx, r.top + 5),
                    (r.centerx, r.bottom - 5),
                    2,
                )

        # Enemies
        for enemy in self.enemies:

            if enemy.alive:

                enemy.draw(
                    surface,
                    camera,
                    self.time,
                )

        # Finish flag
        flag = self.flag.move(-camera, 0)

        rect(surface, WHITE, flag, 5)

        pg.draw.circle(
            surface,
            GOLD,
            flag.midtop,
            9,
        )

        wave = round(
            math.sin(self.time * 5) * 5
        )

        pg.draw.polygon(
            surface,
            RED,
            [
                flag.topright,
                (
                    flag.right + 70,
                    flag.top + 25 + wave,
                ),
                (
                    flag.right,
                    flag.top + 50,
                ),
            ],
        )

        # Checkpoint flag
        if self.checkpoint != 80:

            x = self.checkpoint - camera

            pg.draw.line(
                surface,
                WHITE,
                (x, GROUND),
                (x, GROUND - 65),
                3,
            )

            pg.draw.polygon(
                surface,
                (80, 240, 180),
                [
                    (x, GROUND - 65),
                    (x + 35, GROUND - 53),
                    (x, GROUND - 40),
                ],
            )

        # Player
        self.draw_player(surface, camera)

        # Particles
        for position, velocity, life, color in self.fx:

            pg.draw.circle(
                surface,
                color,
                (
                    round(position.x - camera),
                    round(position.y),
                ),
                max(1, round(life * 7)),
            )

        # Interface
        self.draw_hud(surface)

        if self.state != "playing":
            self.draw_menu(surface)

        # Resolution-independent scaling
        screen_width, screen_height = self.screen.get_size()

        scale = min(
            screen_width / W,
            screen_height / H,
        )

        size = (
            max(1, int(W * scale)),
            max(1, int(H * scale)),
        )

        self.screen.fill(INK)

        scaled = pg.transform.smoothscale(
            surface,
            size,
        )

        self.screen.blit(
            scaled,
            (
                (screen_width - size[0]) // 2,
                (screen_height - size[1]) // 2,
            ),
        )

        pg.display.flip()

    # --------------------------------------------------------
    # MAIN GAME LOOP
    # --------------------------------------------------------

    def run(self):

        accumulator = 0
        running = True

        while running:

            elapsed = min(
                0.1,
                self.clock.tick(120) / 1000,
            )

            for event in pg.event.get():

                if event.type == pg.QUIT:

                    running = False

                elif event.type == pg.KEYDOWN:

                    # Escape / pause
                    if event.key == pg.K_ESCAPE:

                        if self.state == "playing":
                            self.state = "pause"

                        elif self.state == "pause":
                            self.state = "playing"

                        else:
                            running = False

                    # Start game
                    elif (
                        self.state == "menu"
                        and event.key in (
                            pg.K_RETURN,
                            pg.K_SPACE,
                        )
                    ):

                        self.state = "playing"

                    # Restart game
                    elif (
                        self.state in ("gameover", "win")
                        and event.key in (
                            pg.K_r,
                            pg.K_RETURN,
                        )
                    ):

                        self.new()
                        self.state = "playing"

                    # Jump
                    elif (
                        self.state == "playing"
                        and event.key in (
                            pg.K_SPACE,
                            pg.K_UP,
                            pg.K_w,
                        )
                    ):

                        self.buffer = 0.13

                    # Fullscreen toggle
                    elif event.key == pg.K_F11:

                        pg.display.toggle_fullscreen()

            if not running:
                break

            if self.state == "playing":

                accumulator += elapsed

                keys = pg.key.get_pressed()

                while (
                    accumulator >= STEP
                    and self.state == "playing"
                ):

                    self.update(STEP, keys)

                    accumulator -= STEP

            else:

                accumulator = 0

            self.draw()


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

def main():

    pg.init()

    print("=" * 50)
    print("SUPER MARIO DELUXE")
    print("=" * 50)
    print("Game engine initialized.")
    print("Launching game window...")
    print("Press ENTER to begin.")
    print("=" * 50)

    try:

        game = Game()
        game.run()

    finally:

        pg.quit()
        print("Game closed successfully.")


if __name__ == "__main__":
    main()