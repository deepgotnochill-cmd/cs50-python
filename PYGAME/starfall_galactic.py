import pygame
import random
import math
from pathlib import Path

pygame.init()

# ==========================================================
#                   STARFALL: GALACTIC WARFARE
# ==========================================================

WIDTH, HEIGHT = 1100, 750
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("STARFALL | GALACTIC WARFARE")

clock = pygame.time.Clock()

world = pygame.Surface((WIDTH, HEIGHT))
glow_layer = pygame.Surface((WIDTH, HEIGHT))

BLACK = (3, 5, 15)
WHITE = (235, 245, 255)
CYAN = (40, 230, 255)
BLUE = (60, 100, 255)
RED = (255, 45, 85)
PINK = (255, 50, 190)
PURPLE = (170, 70, 255)
GOLD = (255, 210, 70)
GREEN = (55, 255, 150)

FONT = pygame.font.SysFont("consolas", 22, bold=True)
SMALL = pygame.font.SysFont("consolas", 16)
TITLE = pygame.font.SysFont("consolas", 82, bold=True)
LARGE = pygame.font.SysFont("consolas", 46, bold=True)

Vec = pygame.Vector2

SAVE_FILE = Path(__file__).with_name("starfall_record.txt")

try:
    high_score = int(SAVE_FILE.read_text())
except (OSError, ValueError):
    high_score = 0


# ==========================================================
#                         UTILITIES
# ==========================================================

def text(surface, value, x, y, color=WHITE, font=FONT):
    image = font.render(str(value), True, color)
    surface.blit(image, image.get_rect(center=(x, y)))


def point(position):
    return int(position.x), int(position.y)


def glow(position, color, radius):
    x, y = point(Vec(position))

    for scale, brightness in [(3, 0.035), (2, 0.08), (1, 0.28)]:
        shade = tuple(int(c * brightness) for c in color)

        pygame.draw.circle(
            glow_layer,
            shade,
            (x, y),
            max(1, int(radius * scale))
        )


def laser(start, end, color, width=4):
    pygame.draw.line(
        glow_layer,
        tuple(int(c * 0.35) for c in color),
        start, end, width * 4
    )

    pygame.draw.line(world, color, start, end, width)
    pygame.draw.line(world, WHITE, start, end, max(1, width // 2))


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


# ==========================================================
#                       SPACE BACKGROUND
# ==========================================================

class SpaceBackground:

    def __init__(self):
        self.stars = []

        for _ in range(240):
            depth = random.uniform(0.15, 1.0)

            self.stars.append([
                random.uniform(0, WIDTH),
                random.uniform(0, HEIGHT),
                depth
            ])

        self.nebula = pygame.Surface((WIDTH, HEIGHT))
        self.nebula.fill(BLACK)

        # Soft, procedural nebula clouds
        clouds = [
            (180, 200, 270, (35, 14, 65)),
            (850, 380, 320, (10, 32, 65)),
            (500, 700, 260, (35, 8, 40))
        ]

        for x, y, radius, color in clouds:
            for r in range(radius, 0, -5):
                strength = (1 - r / radius) ** 1.5

                shade = tuple(
                    int(c * strength) for c in color
                )

                pygame.draw.circle(
                    self.nebula, shade, (x, y), r
                )

    def update(self, dt, speed=1):
        for star in self.stars:
            star[1] += (30 + star[2] * 160) * dt * speed

            if star[1] > HEIGHT + 15:
                star[0] = random.uniform(0, WIDTH)
                star[1] = -15

    def draw(self):
        world.blit(self.nebula, (0, 0))

        for x, y, depth in self.stars:
            brightness = int(75 + depth * 180)

            color = (
                int(brightness * 0.8),
                int(brightness * 0.9),
                brightness
            )

            length = int(2 + depth * 7)

            pygame.draw.line(
                world, color,
                (int(x), int(y)),
                (int(x), int(y - length)),
                max(1, int(depth * 2))
            )


background = SpaceBackground()


# ==========================================================
#                    PARTICLES AND EFFECTS
# ==========================================================

class Particle:

    def __init__(self, position, color, velocity=None):
        self.pos = Vec(position)
        self.color = color

        if velocity is None:
            self.vel = Vec(1, 0).rotate(
                random.uniform(0, 360)
            ) * random.uniform(60, 350)
        else:
            self.vel = Vec(velocity)

        self.life = random.uniform(0.25, 0.85)
        self.maximum = self.life
        self.size = random.uniform(2, 7)

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= 0.97 ** (dt * 60)
        self.life -= dt

    def draw(self):
        ratio = max(0, self.life / self.maximum)
        size = max(1, int(self.size * ratio))

        color = tuple(int(c * ratio) for c in self.color)

        pygame.draw.circle(world, color, point(self.pos), size)
        glow(self.pos, self.color, size)


class Shockwave:

    def __init__(self, position, color):
        self.pos = Vec(position)
        self.color = color
        self.radius = 5
        self.life = 0.65

    def update(self, dt):
        self.radius += 290 * dt
        self.life -= dt

    def draw(self):
        color = tuple(
            int(c * max(0, self.life / 0.65))
            for c in self.color
        )

        pygame.draw.circle(
            world, color, point(self.pos),
            int(self.radius), 2
        )


class FloatingText:

    def __init__(self, position, value, color):
        self.pos = Vec(position)
        self.value = value
        self.color = color
        self.life = 1

    def update(self, dt):
        self.pos.y -= 65 * dt
        self.life -= dt

    def draw(self):
        color = tuple(
            int(c * max(0, self.life))
            for c in self.color
        )

        text(
            world, self.value,
            self.pos.x, self.pos.y,
            color
        )


def explode(position, color, amount=35):
    for _ in range(amount):
        particles.append(Particle(position, color))

    shockwaves.append(Shockwave(position, color))


# ==========================================================
#                          PROJECTILES
# ==========================================================

class Bullet:

    def __init__(
        self, position, velocity,
        color=CYAN, damage=1, radius=4
    ):
        self.pos = Vec(position)
        self.vel = Vec(velocity)
        self.color = color
        self.damage = damage
        self.radius = radius

    def update(self, dt):
        self.pos += self.vel * dt

    def outside(self):
        return (
            self.pos.x < -70 or self.pos.x > WIDTH + 70
            or self.pos.y < -70 or self.pos.y > HEIGHT + 70
        )

    def draw(self):
        direction = (
            self.vel.normalize()
            if self.vel.length_squared() > 0
            else Vec(0, 1)
        )

        end = self.pos - direction * 23

        laser(
            point(self.pos),
            point(end),
            self.color,
            self.radius
        )

        glow(self.pos, self.color, self.radius + 3)


# ==========================================================
#                            PLAYER
# ==========================================================

class Player:

    def __init__(self):
        self.pos = Vec(WIDTH / 2, HEIGHT - 110)

        self.health = 5
        self.max_health = 5
        self.speed = 430
        self.cooldown = 0
        self.invincible = 0
        self.shield = 0
        self.rapid = 0
        self.spread = 0
        self.engine_time = 0
        self.radius = 18

    def update(self, dt, keys):

        movement = Vec(
            int(keys[pygame.K_d] or keys[pygame.K_RIGHT])
            - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),

            int(keys[pygame.K_s] or keys[pygame.K_DOWN])
            - int(keys[pygame.K_w] or keys[pygame.K_UP])
        )

        if movement.length_squared() > 0:
            movement = movement.normalize()

        self.pos += movement * self.speed * dt

        self.pos.x = clamp(self.pos.x, 30, WIDTH - 30)
        self.pos.y = clamp(self.pos.y, 100, HEIGHT - 35)

        self.cooldown = max(0, self.cooldown - dt)
        self.invincible = max(0, self.invincible - dt)
        self.shield = max(0, self.shield - dt)
        self.rapid = max(0, self.rapid - dt)
        self.spread = max(0, self.spread - dt)

        self.engine_time += dt

        if self.engine_time >= 0.018:
            self.engine_time = 0

            for offset in [-11, 11]:
                particles.append(
                    Particle(
                        self.pos + Vec(offset, 23),
                        CYAN,
                        Vec(
                            random.uniform(-25, 25),
                            random.uniform(100, 210)
                        )
                    )
                )

        if keys[pygame.K_SPACE] and self.cooldown <= 0:
            self.shoot()

    def shoot(self):
        self.cooldown = 0.075 if self.rapid > 0 else 0.19

        for offset in [-13, 13]:
            player_bullets.append(
                Bullet(
                    self.pos + Vec(offset, -22),
                    Vec(0, -900),
                    CYAN
                )
            )

        if self.spread > 0:
            for angle in [-25, 0, 25]:
                player_bullets.append(
                    Bullet(
                        self.pos + Vec(0, -25),
                        Vec(0, -820).rotate(angle),
                        GOLD
                    )
                )

    def draw(self):
        if self.invincible > 0 and int(self.invincible * 15) % 2:
            return

        x, y = self.pos

        flame = random.uniform(20, 45)

        # Twin glowing engines
        for offset in [-12, 12]:

            pygame.draw.polygon(world, CYAN, [
                (x + offset - 5, y + 15),
                (x + offset, y + 20 + flame),
                (x + offset + 5, y + 15)
            ])

            pygame.draw.polygon(world, WHITE, [
                (x + offset - 2, y + 15),
                (x + offset, y + 18 + flame * 0.6),
                (x + offset + 2, y + 15)
            ])

            glow(Vec(x + offset, y + 25), CYAN, 10)

        # Outer fighter wings
        pygame.draw.polygon(world, (20, 45, 80), [
            (x, y - 35),
            (x - 34, y + 24),
            (x - 12, y + 14),
            (x, y + 25),
            (x + 12, y + 14),
            (x + 34, y + 24)
        ])

        # Main metallic hull
        pygame.draw.polygon(world, (170, 195, 220), [
            (x, y - 35),
            (x - 12, y - 5),
            (x - 10, y + 23),
            (x + 10, y + 23),
            (x + 12, y - 5)
        ])

        pygame.draw.lines(world, CYAN, False, [
            (x - 34, y + 24),
            (x, y - 35),
            (x + 34, y + 24)
        ], 2)

        # Cockpit
        pygame.draw.ellipse(
            world, BLUE,
            (x - 6, y - 14, 12, 22)
        )

        pygame.draw.ellipse(
            world, CYAN,
            (x - 3, y - 12, 6, 12)
        )

        glow(self.pos, CYAN, 12)

        if self.shield > 0:
            radius = int(38 + math.sin(game_time * 8) * 3)

            pygame.draw.circle(
                world, BLUE, point(self.pos), radius, 2
            )

            glow(self.pos, BLUE, 28)


# ==========================================================
#                          ENEMY SHIPS
# ==========================================================

class Enemy:

    def __init__(self, wave):
        self.pos = Vec(random.randint(50, WIDTH - 50), -50)
        self.kind = random.choices(
            ["scout", "fighter", "bomber", "heavy"],
            [35, 35, 20, 10]
        )[0]

        stats = {
            "scout": (1, 185, GOLD, 100, 17),
            "fighter": (2, 120, RED, 200, 23),
            "bomber": (4, 80, PINK, 350, 27),
            "heavy": (7, 55, PURPLE, 500, 33)
        }

        hp, speed, color, points, radius = stats[self.kind]

        self.hp = hp + (wave - 1) // 4
        self.max_hp = self.hp
        self.speed = speed + wave * 7
        self.color = color
        self.points = points
        self.radius = radius

        self.phase = random.uniform(0, math.tau)
        self.fire_timer = random.uniform(1.1, 2.8)

    def update(self, dt):
        self.phase += dt * 2.8

        self.pos.y += self.speed * dt
        self.pos.x += math.sin(self.phase) * 90 * dt

        self.pos.x = clamp(self.pos.x, 30, WIDTH - 30)

        self.fire_timer -= dt

        if self.fire_timer <= 0 and self.pos.y > 30:
            self.fire_timer = random.uniform(1.3, 2.7)

            direction = player.pos - self.pos

            if direction.length_squared() == 0:
                direction = Vec(0, 1)

            direction = direction.normalize()

            angles = [-18, 0, 18] if self.kind == "bomber" else [0]

            for angle in angles:
                enemy_bullets.append(
                    Bullet(
                        self.pos + Vec(0, 15),
                        direction.rotate(angle) * 290,
                        self.color,
                        radius=4
                    )
                )

    def draw(self):
        x, y = self.pos
        r = self.radius

        pygame.draw.polygon(world, (45, 25, 55), [
            (x - r, y - r * 0.7),
            (x, y - r * 0.25),
            (x + r, y - r * 0.7),
            (x + r * 0.65, y + r * 0.6),
            (x, y + r),
            (x - r * 0.65, y + r * 0.6)
        ])

        pygame.draw.lines(world, self.color, True, [
            (x - r, y - r * 0.7),
            (x, y - r * 0.25),
            (x + r, y - r * 0.7),
            (x + r * 0.65, y + r * 0.6),
            (x, y + r),
            (x - r * 0.65, y + r * 0.6)
        ], 2)

        pygame.draw.circle(
            world, self.color, point(self.pos), 8
        )

        pygame.draw.circle(
            world, WHITE, point(self.pos), 4
        )

        glow(self.pos, self.color, 10)

        if self.hp < self.max_hp:
            progress = self.hp / self.max_hp

            pygame.draw.rect(
                world, (35, 35, 50),
                (x - r, y - r - 9, r * 2, 4)
            )

            pygame.draw.rect(
                world, self.color,
                (x - r, y - r - 9, r * 2 * progress, 4)
            )


# ==========================================================
#                          BOSS FIGHTS
# ==========================================================

class Boss:

    def __init__(self, wave):

        self.pos = Vec(WIDTH / 2, -130)
        self.max_hp = 160 + wave * 22
        self.hp = self.max_hp
        self.radius = 85
        self.time = 0
        self.fire_timer = 1
        self.rotation = 0
        self.phase = 1
        self.names = [
            "THE VOID REAPER",
            "OMEGA DESTROYER",
            "ABYSSAL TITAN"
        ]

        self.name = self.names[(wave // 3 - 1) % len(self.names)]

    def update(self, dt):

        self.time += dt

        if self.pos.y < 145:
            self.pos.y = min(145, self.pos.y + 115 * dt)
            return

        ratio = self.hp / self.max_hp

        self.phase = 1 if ratio > 0.66 else 2 if ratio > 0.33 else 3

        self.pos.x = (
            WIDTH / 2
            + math.sin(self.time * (0.65 + self.phase * 0.18))
            * 330
        )

        self.pos.y = 145 + math.sin(self.time * 1.5) * 23
        self.rotation += dt * 65
        self.fire_timer -= dt

        if self.fire_timer > 0:
            return

        # Phase 1: radial bullets
        if self.phase == 1:

            self.fire_timer = 0.85

            for angle in range(0, 360, 30):
                velocity = Vec(0, 230).rotate(
                    angle + self.rotation
                )

                enemy_bullets.append(
                    Bullet(self.pos, velocity, PURPLE, radius=5)
                )

        # Phase 2: aimed bullet fans
        elif self.phase == 2:

            self.fire_timer = 0.65

            direction = player.pos - self.pos

            if direction.length_squared() == 0:
                direction = Vec(0, 1)

            direction = direction.normalize()

            for angle in range(-60, 61, 12):
                enemy_bullets.append(
                    Bullet(
                        self.pos,
                        direction.rotate(angle) * 320,
                        RED,
                        radius=5
                    )
                )

        # Phase 3: rotating spiral barrage
        else:

            self.fire_timer = 0.20

            for angle in range(0, 360, 60):
                velocity = Vec(0, 340).rotate(
                    angle + self.rotation * 2
                )

                enemy_bullets.append(
                    Bullet(self.pos, velocity, PINK, radius=5)
                )

    def draw(self):

        x, y = self.pos

        color = [PURPLE, RED, PINK][self.phase - 1]

        # Warship body
        points = [
            (x, y - 70),
            (x - 65, y - 30),
            (x - 125, y - 40),
            (x - 100, y + 55),
            (x - 45, y + 35),
            (x, y + 80),
            (x + 45, y + 35),
            (x + 100, y + 55),
            (x + 125, y - 40),
            (x + 65, y - 30)
        ]

        pygame.draw.polygon(world, (30, 22, 48), points)
        pygame.draw.lines(world, color, True, points, 3)

        # Animated energy core
        core_radius = int(22 + math.sin(self.time * 6) * 5)

        pygame.draw.circle(
            world, color,
            point(self.pos), core_radius
        )

        pygame.draw.circle(
            world, WHITE,
            point(self.pos), core_radius // 2
        )

        glow(self.pos, color, 35)

        # Rotating energy ring
        for i in range(6):
            angle = math.radians(self.rotation + i * 60)

            position = self.pos + Vec(
                math.cos(angle),
                math.sin(angle)
            ) * 46

            pygame.draw.circle(
                world, color, point(position), 6
            )

            glow(position, color, 8)

        # Wing-mounted cannons
        for offset in [-80, 80]:

            cannon = self.pos + Vec(offset, 12)

            pygame.draw.circle(
                world, color, point(cannon), 13
            )

            pygame.draw.circle(
                world, WHITE, point(cannon), 5
            )

            glow(cannon, color, 12)


# ==========================================================
#                          POWER-UPS
# ==========================================================

POWERUPS = {
    "RAPID": (GOLD, "R"),
    "SPREAD": (PINK, "T"),
    "SHIELD": (BLUE, "S"),
    "HEALTH": (GREEN, "+"),
    "BOMB": (RED, "B")
}


class PowerUp:

    def __init__(self, position):
        self.pos = Vec(position)

        self.kind = random.choices(
            list(POWERUPS.keys()),
            [25, 25, 20, 20, 10]
        )[0]

        self.color, self.symbol = POWERUPS[self.kind]
        self.time = 0

    def update(self, dt):
        self.time += dt
        self.pos.y += 95 * dt
        self.pos.x += math.sin(self.time * 3) * 28 * dt

    def draw(self):
        radius = 18 + math.sin(self.time * 7) * 3

        pygame.draw.circle(
            world, self.color,
            point(self.pos), int(radius), 2
        )

        glow(self.pos, self.color, 18)

        text(
            world, self.symbol,
            self.pos.x, self.pos.y,
            WHITE
        )

    def activate(self):
        global shake

        if self.kind == "RAPID":
            player.rapid = 10

        elif self.kind == "SPREAD":
            player.spread = 12

        elif self.kind == "SHIELD":
            player.shield = 8

        elif self.kind == "HEALTH":
            player.health = min(
                player.max_health,
                player.health + 2
            )

        elif self.kind == "BOMB":

            enemy_bullets.clear()

            for enemy in enemies[:]:
                destroy_enemy(enemy, drop=False)

            if boss is not None:
                boss.hp -= 40

            shake = 1
            shockwaves.append(Shockwave(player.pos, WHITE))

        floating_texts.append(
            FloatingText(
                player.pos - Vec(0, 45),
                self.kind + " ACTIVATED",
                self.color
            )
        )


# ==========================================================
#                         GAME MANAGEMENT
# ==========================================================

def reset_game():

    global player, enemies, boss
    global player_bullets, enemy_bullets
    global particles, shockwaves, floating_texts, powerups
    global score, wave, wave_time, spawn_timer
    global game_time, combo, combo_timer, shake, announcement

    player = Player()

    enemies = []
    boss = None

    player_bullets = []
    enemy_bullets = []
    particles = []
    shockwaves = []
    floating_texts = []
    powerups = []

    score = 0
    wave = 1
    wave_time = 0
    spawn_timer = 0
    game_time = 0

    combo = 0
    combo_timer = 0
    shake = 0
    announcement = 3


def save_score():
    global high_score

    if score > high_score:
        high_score = score

        try:
            SAVE_FILE.write_text(str(high_score))
        except OSError:
            pass


def destroy_enemy(enemy, drop=True):
    global score, combo, combo_timer, shake

    if enemy not in enemies:
        return

    combo += 1
    combo_timer = 4

    multiplier = min(5, 1 + combo // 5)
    reward = enemy.points * multiplier

    score += reward

    floating_texts.append(
        FloatingText(enemy.pos, f"+{reward}", GOLD)
    )

    explode(enemy.pos, enemy.color, 35)

    shake = max(shake, 0.13)

    if drop and random.random() < 0.22:
        powerups.append(PowerUp(enemy.pos))

    enemies.remove(enemy)


def damage_player():
    global shake, combo

    if player.invincible > 0:
        return

    if player.shield > 0:

        player.shield = max(0, player.shield - 2)
        player.invincible = 0.3

        shockwaves.append(
            Shockwave(player.pos, BLUE)
        )

        return

    player.health -= 1
    player.invincible = 1.5

    combo = 0
    shake = 0.45

    explode(player.pos, CYAN, 35)


def next_wave():
    global wave, wave_time, boss, announcement, spawn_timer

    wave += 1
    wave_time = 0
    spawn_timer = 0
    announcement = 3

    enemy_bullets.clear()

    # Every third wave is exclusively a boss battle.
    if wave % 3 == 0:

        for enemy in enemies:
            explode(enemy.pos, enemy.color, 15)

        enemies.clear()
        boss = Boss(wave)


def update_game(dt):

    global game_time, wave_time, spawn_timer
    global combo, combo_timer, boss, score, shake
    global announcement, state

    game_time += dt
    wave_time += dt

    announcement = max(0, announcement - dt)
    shake = max(0, shake - dt)

    combo_timer -= dt

    if combo_timer <= 0:
        combo = 0

    player.update(dt, pygame.key.get_pressed())

    # Regular enemy waves
    if boss is None:

        spawn_timer += dt

        spawn_delay = max(0.28, 1.05 - wave * 0.06)

        if spawn_timer >= spawn_delay:
            enemies.append(Enemy(wave))
            spawn_timer = 0

        if wave_time >= 22:
            next_wave()

    else:
        boss.update(dt)

    # Player projectiles
    for bullet in player_bullets[:]:

        bullet.update(dt)

        if bullet.outside():
            player_bullets.remove(bullet)
            continue

        if boss is not None:

            if bullet.pos.distance_to(boss.pos) < boss.radius:

                boss.hp -= bullet.damage
                player_bullets.remove(bullet)

                particles.append(
                    Particle(bullet.pos, GOLD)
                )

                continue

        for enemy in enemies[:]:

            if bullet.pos.distance_to(enemy.pos) < enemy.radius:

                enemy.hp -= bullet.damage
                player_bullets.remove(bullet)

                for _ in range(4):
                    particles.append(
                        Particle(bullet.pos, CYAN)
                    )

                if enemy.hp <= 0:
                    destroy_enemy(enemy)

                break

    # Enemy ships and collision
    for enemy in enemies[:]:

        enemy.update(dt)

        if enemy.pos.y > HEIGHT + 70:

            enemies.remove(enemy)
            continue

        if enemy.pos.distance_to(player.pos) < enemy.radius + 15:

            damage_player()
            explode(enemy.pos, enemy.color)

            enemies.remove(enemy)

    # Enemy lasers
    for bullet in enemy_bullets[:]:

        bullet.update(dt)

        if bullet.outside():

            enemy_bullets.remove(bullet)
            continue

        collision_radius = 37 if player.shield > 0 else 17

        if bullet.pos.distance_to(player.pos) < collision_radius:

            damage_player()
            enemy_bullets.remove(bullet)

    # Collect upgrades
    for powerup in powerups[:]:

        powerup.update(dt)

        if powerup.pos.y > HEIGHT + 40:

            powerups.remove(powerup)
            continue

        if powerup.pos.distance_to(player.pos) < 40:

            powerup.activate()
            powerups.remove(powerup)

    # Boss destruction
    if boss is not None and boss.hp <= 0:

        boss_position = boss.pos.copy()

        score += 5000 * (wave // 3)

        explode(boss_position, WHITE, 100)
        explode(boss_position, PURPLE, 100)
        explode(boss_position, GOLD, 70)

        floating_texts.append(
            FloatingText(
                boss_position,
                "BOSS DESTROYED",
                GOLD
            )
        )

        for offset in [-70, 0, 70]:
            powerups.append(
                PowerUp(boss_position + Vec(offset, 0))
            )

        boss = None
        shake = 1.2

        next_wave()

    # Effect updates
    for collection in [particles, shockwaves, floating_texts]:

        for effect in collection[:]:

            effect.update(dt)

            if effect.life <= 0:
                collection.remove(effect)

    if player.health <= 0:

        explode(player.pos, CYAN, 100)
        save_score()

        state = "gameover"


# ==========================================================
#                          INTERFACE
# ==========================================================

def draw_hud():

    pygame.draw.rect(
        screen, (8, 14, 30),
        (0, 0, WIDTH, 75)
    )

    pygame.draw.line(
        screen, CYAN,
        (0, 75), (WIDTH, 75), 2
    )

    text(screen, "SCORE", 110, 17, CYAN, SMALL)
    text(screen, f"{score:08}", 110, 44)

    text(screen, f"WAVE {wave:02}", WIDTH / 2, 23, GOLD)

    text(
        screen, f"BEST {max(score, high_score):08}",
        WIDTH - 140, 30,
        GOLD
    )

    # Player health
    for i in range(player.max_health):

        color = GREEN if i < player.health else (40, 45, 65)

        pygame.draw.rect(
            screen, color,
            (WIDTH / 2 - 75 + i * 32, 47, 25, 10),
            border_radius=3
        )

    active = []

    if player.rapid > 0:
        active.append(("RAPID", player.rapid, GOLD))

    if player.spread > 0:
        active.append(("SPREAD", player.spread, PINK))

    if player.shield > 0:
        active.append(("SHIELD", player.shield, BLUE))

    for i, (name, timer, color) in enumerate(active):

        text(
            screen,
            f"{name} {timer:.1f}s",
            100, HEIGHT - 25 - i * 27,
            color, SMALL
        )

    if combo >= 2:

        multiplier = min(5, 1 + combo // 5)

        text(
            screen,
            f"{combo} COMBO | x{multiplier}",
            WIDTH - 150, HEIGHT - 32,
            GOLD
        )

    # Boss health bar
    if boss is not None:

        bar_width = 550
        ratio = max(0, boss.hp / boss.max_hp)

        text(
            screen, boss.name,
            WIDTH / 2, HEIGHT - 78, RED
        )

        pygame.draw.rect(
            screen, (30, 20, 40),
            (WIDTH / 2 - bar_width / 2,
             HEIGHT - 55, bar_width, 14),
            border_radius=7
        )

        pygame.draw.rect(
            screen, PINK,
            (WIDTH / 2 - bar_width / 2,
             HEIGHT - 55, bar_width * ratio, 14),
            border_radius=7
        )

        text(
            screen, f"PHASE {boss.phase}",
            WIDTH / 2, HEIGHT - 25,
            WHITE, SMALL
        )


def draw_game():

    for powerup in powerups:
        powerup.draw()

    for bullet in player_bullets:
        bullet.draw()

    for bullet in enemy_bullets:
        bullet.draw()

    for enemy in enemies:
        enemy.draw()

    if boss is not None:
        boss.draw()

    for particle in particles:
        particle.draw()

    for shockwave in shockwaves:
        shockwave.draw()

    for floating in floating_texts:
        floating.draw()

    if player.health > 0:
        player.draw()


def overlay():

    layer = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    layer.fill((0, 0, 12, 190))
    screen.blit(layer, (0, 0))


# ==========================================================
#                         MAIN GAME LOOP
# ==========================================================

reset_game()

state = "menu"
running = True
menu_time = 0

while running:

    dt = min(clock.tick(FPS) / 1000, 0.05)
    menu_time += dt

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_RETURN:

                if state in ("menu", "gameover"):
                    reset_game()
                    state = "playing"

            if event.key == pygame.K_p:

                if state == "playing":
                    state = "paused"

                elif state == "paused":
                    state = "playing"

    glow_layer.fill((0, 0, 0))

    if state != "paused":
        background.update(
            dt, 1.8 if boss else 1
        )

    background.draw()

    if state == "playing":
        update_game(dt)

    elif state == "gameover":
        for collection in [particles, shockwaves, floating_texts]:
            for effect in collection[:]:
                effect.update(dt)
                if effect.life <= 0:
                    collection.remove(effect)

    if state in ("playing", "paused", "gameover"):
        draw_game()

    # Add neon bloom
    world.blit(
        glow_layer,
        (0, 0),
        special_flags=pygame.BLEND_RGB_ADD
    )

    # Cinematic screen shake
    offset = 0 if state == "paused" else int(shake * 13)

    screen.fill(BLACK)

    screen.blit(
        world,
        (
            random.randint(-offset, offset),
            random.randint(-offset, offset)
        )
    )

    if state in ("playing", "paused", "gameover"):
        draw_hud()

    # Wave announcement
    if state == "playing" and announcement > 0:

        color = RED if boss else CYAN

        message = (
            "WARNING: BOSS INCOMING"
            if boss
            else f"WAVE {wave:02}"
        )

        text(
            screen, message,
            WIDTH / 2, HEIGHT / 2 - 40,
            color, LARGE
        )

    # Main Menu
    if state == "menu":

        text(
            screen, "STARFALL",
            WIDTH / 2, 190,
            CYAN, TITLE
        )

        text(
            screen, "G A L A C T I C   W A R F A R E",
            WIDTH / 2, 260,
            WHITE
        )

        pygame.draw.line(
            screen, CYAN,
            (WIDTH / 2 - 240, 295),
            (WIDTH / 2 + 240, 295), 2
        )

        text(
            screen, f"HIGH SCORE  {high_score:08}",
            WIDTH / 2, 350,
            GOLD
        )

        brightness = int(
            180 + math.sin(menu_time * 3) * 70
        )

        text(
            screen, "[ ENTER ] LAUNCH MISSION",
            WIDTH / 2, 430,
            (50, brightness, brightness)
        )

        text(
            screen, "WASD / ARROWS  —  MOVE",
            WIDTH / 2, 510,
            WHITE, SMALL
        )

        text(
            screen, "SPACE  —  FIRE   |   P  —  PAUSE",
            WIDTH / 2, 545,
            WHITE, SMALL
        )

        text(
            screen, "DEVELOPED BY DEEP DATTA CHAUDHURY",
            WIDTH / 2, HEIGHT - 35,
            (115, 145, 180), SMALL
        )

    elif state == "paused":

        overlay()

        text(
            screen, "MISSION PAUSED",
            WIDTH / 2, 300,
            CYAN, LARGE
        )

        text(
            screen, "[ P ] RESUME MISSION",
            WIDTH / 2, 380
        )

    elif state == "gameover":

        overlay()

        text(
            screen, "MISSION FAILED",
            WIDTH / 2, 220,
            RED, LARGE
        )

        text(
            screen, "FINAL SCORE",
            WIDTH / 2, 305,
            WHITE
        )

        text(
            screen, f"{score:08}",
            WIDTH / 2, 365,
            GOLD, TITLE
        )

        text(
            screen, f"WAVE REACHED: {wave}",
            WIDTH / 2, 450
        )

        text(
            screen, f"HIGH SCORE: {high_score}",
            WIDTH / 2, 490,
            GOLD
        )

        text(
            screen, "[ ENTER ] REDEPLOY",
            WIDTH / 2, 570,
            CYAN
        )

    pygame.display.flip()

save_score()

pygame.quit()