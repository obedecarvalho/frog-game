"""Uma brincadeira tranquila com um sapo e uma lagoa."""

import math
import random
from array import array

import pygame

from .game import axis, filtered

WIDTH, HEIGHT = 1000, 700
POND = pygame.Rect(580, 210, 340, 300)
FROG_COLORS = [(89, 194, 90), (246, 190, 78), (128, 173, 237), (225, 135, 187)]


def in_pond(x: float, y: float) -> bool:
    return ((x - POND.centerx) / (POND.width / 2)) ** 2 + ((y - POND.centery) / (POND.height / 2)) ** 2 < 1


def make_sound(frequency: int, duration: float, descending: bool = False) -> pygame.mixer.Sound | None:
    if not pygame.mixer.get_init():
        return None
    rate, _, channels = pygame.mixer.get_init()
    samples = array("h")
    count = int(rate * duration)
    phase = 0.0
    for i in range(count):
        t = i / count
        phase += 2 * math.pi * frequency * (1 - 0.55 * t if descending else 1) / rate
        value = int(2800 * math.sin(phase) * (1 - t))
        samples.extend([value] * channels)
    return pygame.mixer.Sound(buffer=samples)


def main() -> None:
    pygame.init()
    pygame.joystick.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("O sapinho")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 42)
    small = pygame.font.Font(None, 27)
    sounds = {
        "hop": make_sound(350, 0.09, True),
        "bubble": make_sound(650, 0.14),
        "eyes": make_sound(530, 0.13),
        "mouth": make_sound(220, 0.2),
        "turn": make_sound(300, 0.2, True),
        "dive": make_sound(300, 0.2, True),
        "fart": make_sound(100, 0.3, True),
        "color": make_sound(760, 0.15),
        "left_hand": make_sound(430, 0.12),
        "right_hand": make_sound(490, 0.12),
    }
    sound_on = True

    def play(name: str) -> None:
        if sound_on and sounds[name]:
            sounds[name].play()

    joystick = None
    x, y = 320.0, 390.0
    facing = (1.0, 0.0)
    color = 0
    bubbles: list[list[float]] = []
    effects: dict[str, float] = {}
    hop_phase = 0.0
    hop_sound_timer = 0.0
    elapsed = 0.0
    menu = False
    menu_choice = 0
    menu_move_ready = True
    held_triggers: set[int] = set()
    running = True

    def action(name: str) -> None:
        nonlocal color
        if name == "turn" and in_pond(x, y):
            name = "dive"
        if name == "dive":
            effects.pop("turn", None)
        elif name == "turn":
            effects.pop("dive", None)
        effects[name] = 1.2 if name in ("turn", "dive") else 0.8
        if name == "bubble":
            for _ in range(3):
                bubbles.append([x + random.uniform(-20, 20), y - 25,
                                random.uniform(9, 17), random.uniform(-18, 18)])
        elif name == "color":
            color = (color + 1) % len(FROG_COLORS)
        play(name)

    actions = {0: "bubble", 1: "eyes", 2: "mouth", 3: "fart",
               4: "color", 5: "turn", 6: "left_hand", 7: "right_hand"}
    key_actions = {pygame.K_1: "bubble", pygame.K_2: "eyes", pygame.K_3: "mouth",
                   pygame.K_4: "fart", pygame.K_5: "color",
                   pygame.K_6: "left_hand", pygame.K_7: "right_hand",
                   pygame.K_8: "turn"}

    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        elapsed += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.JOYDEVICEADDED and joystick is None:
                joystick = pygame.joystick.Joystick(event.device_index)
                joystick.init()
            elif event.type == pygame.JOYDEVICEREMOVED and joystick is not None:
                if event.instance_id == joystick.get_instance_id():
                    joystick.quit()
                    joystick = None
                    held_triggers.clear()
            elif event.type == pygame.JOYBUTTONUP and joystick is not None and event.instance_id == joystick.get_instance_id():
                held_triggers.discard(event.button)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    menu = not menu
                elif menu:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        menu_choice = (menu_choice - 1) % 3
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        menu_choice = (menu_choice + 1) % 3
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if menu_choice == 0:
                            menu = False
                        elif menu_choice == 1:
                            sound_on = not sound_on
                        else:
                            running = False
                elif event.key in key_actions:
                    action(key_actions[event.key])
            elif event.type == pygame.JOYBUTTONDOWN and joystick is not None and event.instance_id == joystick.get_instance_id():
                if event.button in (6, 7):
                    held_triggers.add(event.button)
                if event.button in (8, 9):
                    menu = not menu
                elif menu and event.button == 2:
                    if menu_choice == 0:
                        menu = False
                    elif menu_choice == 1:
                        sound_on = not sound_on
                    else:
                        running = False
                elif not menu and event.button in actions:
                    if event.button in (6, 7) and {6, 7}.issubset(held_triggers):
                        effects.pop("left_hand", None)
                        effects.pop("right_hand", None)
                        effects["jump"] = 0.8
                        play("hop")
                    else:
                        action(actions[event.button])
        if joystick is None and pygame.joystick.get_count():
            joystick = pygame.joystick.Joystick(0)
            joystick.init()

        keys = pygame.key.get_pressed()
        dx = float(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - float(keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = float(keys[pygame.K_DOWN] or keys[pygame.K_s]) - float(keys[pygame.K_UP] or keys[pygame.K_w])
        tongue_x, tongue_y = 0.0, 0.0
        if joystick:
            jx, jy = filtered(axis(joystick, 0), axis(joystick, 1))
            dx += jx
            dy += jy
            if joystick.get_numhats():
                hx, hy = joystick.get_hat(0)
                dx += hx
                dy -= hy
            tongue_x, tongue_y = filtered(axis(joystick, 2), axis(joystick, 3))
        if menu:
            menu_dy = 0.0
            if joystick:
                menu_dy = axis(joystick, 1)
                if joystick.get_numhats() and joystick.get_hat(0)[1]:
                    menu_dy = -joystick.get_hat(0)[1]
            if abs(menu_dy) < 0.3:
                menu_move_ready = True
            elif menu_move_ready:
                menu_choice = (menu_choice + (1 if menu_dy > 0 else -1)) % 3
                menu_move_ready = False
        else:
            magnitude = math.hypot(dx, dy)
            if "jump" in effects:
                dx, dy, magnitude = 0.0, 0.0, 0.0
            if magnitude > 1:
                dx, dy = dx / magnitude, dy / magnitude
            swimming = in_pond(x, y)
            if magnitude > 0:
                facing = (dx / math.hypot(dx, dy), dy / math.hypot(dx, dy))
                next_x = max(45, min(WIDTH - 45, x + dx * (135 if swimming else 180) * dt))
                next_y = max(45, min(HEIGHT - 45, y + dy * (135 if swimming else 180) * dt))
                if "dive" not in effects or in_pond(next_x, next_y):
                    x, y = next_x, next_y
                hop_phase += dt * 10
                hop_sound_timer -= dt
                if hop_sound_timer <= 0 and not swimming:
                    play("hop")
                    hop_sound_timer = 0.65
            else:
                hop_phase = 0
                hop_sound_timer = 0
            for name in list(effects):
                effects[name] -= dt
                if effects[name] <= 0:
                    del effects[name]
            for bubble in bubbles:
                bubble[0] += bubble[3] * dt
                bubble[1] -= 45 * dt
            bubbles = [b for b in bubbles if b[1] > -25]

        screen.fill((157, 215, 119))
        # Marcas de grama, sem obstáculos.
        for gx, gy in [(65, 90), (240, 145), (430, 75), (120, 570), (380, 600),
                       (520, 500), (900, 100), (925, 610), (650, 620)]:
            pygame.draw.line(screen, (110, 186, 91), (gx, gy), (gx - 5, gy - 10), 3)
            pygame.draw.line(screen, (110, 186, 91), (gx, gy), (gx + 5, gy - 12), 3)
        pygame.draw.ellipse(screen, (107, 190, 219), POND.inflate(14, 14))
        pygame.draw.ellipse(screen, (118, 205, 229), POND)
        pygame.draw.arc(screen, (190, 236, 242), (650, 275, 90, 35), 0.3, 2.7, 3)
        pygame.draw.arc(screen, (190, 236, 242), (785, 410, 70, 25), 0.3, 2.7, 3)
        swimming = in_pond(x, y)
        jumping = "jump" in effects
        jump = (math.sin((0.8 - effects["jump"]) / 0.8 * math.pi) * 85
                if jumping else 0 if swimming else abs(math.sin(hop_phase)) * 18)
        fx, fy = int(x), int(y - jump)
        frog_color = FROG_COLORS[color]
        pulse_puff = (1 + math.sin(elapsed * 4)) / 2
        pulse_eyes = abs(math.sin((0.8 - effects["eyes"]) / 0.8 * math.pi * 3)) if "eyes" in effects else 0
        diving = "dive" in effects and not jumping
        turned = "turn" in effects
        if swimming and not diving and not jumping:
            pygame.draw.ellipse(screen, (191, 238, 244), (fx - 47, fy + 8, 94, 22), 3)
        elif not diving:
            pygame.draw.ellipse(screen, (107, 172, 88), (int(x) - 37, int(y) + 24, 74, 15))
            pygame.draw.ellipse(screen, frog_color, (fx - 47, fy + 10, 35, 22))
            pygame.draw.ellipse(screen, frog_color, (fx + 12, fy + 10, 35, 22))
        if not diving:
            size = int(35 + 8 * pulse_puff)
            pygame.draw.ellipse(screen, frog_color, (fx - size, fy - 29, size * 2, 60))
            for side, name in ((-1, "left_hand"), (1, "right_hand")):
                if name in effects or jumping:
                    start = (fx + side * 28, fy + 8)
                    end = (fx + side * 48, fy - 25)
                    pygame.draw.line(screen, frog_color, start, end, 12)
                    pygame.draw.circle(screen, frog_color, end, 8)
                if jumping:
                    pygame.draw.line(screen, frog_color, (fx + side * 20, fy + 19),
                                     (fx + side * 48, fy + 43), 12)
                    pygame.draw.circle(screen, frog_color, (fx + side * 48, fy + 43), 8)
            eye_size = int(11 + 5 * pulse_eyes)
            for ex in (-20, 20):
                pygame.draw.circle(screen, frog_color, (fx + ex, fy - 26), eye_size + 4)
                if not turned:
                    pygame.draw.circle(screen, (255, 255, 239), (fx + ex, fy - 27), eye_size)
                    pygame.draw.circle(screen, (38, 53, 39), (fx + ex + int(facing[0] * 3), fy - 27 + int(facing[1] * 3)), 4)
            if not turned:
                tongue_visible = not menu and math.hypot(tongue_x, tongue_y) > 0
                if "mouth" in effects or tongue_visible:
                    opening = (1.0 if tongue_visible else
                               abs(math.sin((0.8 - effects["mouth"]) / 0.8 * math.pi * 3)))
                    pygame.draw.ellipse(screen, (105, 43, 49), (fx - 19, fy - 8, 38, max(2, int(30 * opening))))
                else:
                    pygame.draw.arc(screen, (45, 100, 49), (fx - 14, fy - 10, 28, 19), 3.3, 6.1, 2)
        else:
            for i in range(4):
                pygame.draw.circle(screen, (225, 250, 250), (fx - 20 + i * 13, fy + int(5 * math.sin(elapsed * 5 + i))), 3 + i % 2, 2)
        if swimming and not diving and not jumping:
            pygame.draw.arc(screen, (191, 238, 244), (fx - 48, fy + 4, 96, 28), 3.15, 6.2, 3)
        if not menu and not diving and not turned and math.hypot(tongue_x, tongue_y) > 0:
            end = (int(fx + tongue_x * 120), int(fy + tongue_y * 120))
            pygame.draw.line(screen, (239, 110, 133), (fx, fy), end, 9)
            pygame.draw.circle(screen, (239, 110, 133), end, 6)
        if "fart" in effects and not diving:
            for i in range(3):
                pygame.draw.circle(screen, (219, 235, 185), (fx - 45 - i * 15, fy + 10 - i * 5), 7 + i * 2)
        for bx, by, radius, _ in bubbles:
            pygame.draw.circle(screen, (226, 249, 250), (int(bx), int(by)), int(radius), 2)
            pygame.draw.circle(screen, (255, 255, 255), (int(bx - radius / 3), int(by - radius / 3)), 2)

        # A mosca voa acima do sapo e permanece visível quando seus caminhos se cruzam.
        fly_x = int(490 + 165 * math.sin(elapsed * 0.9))
        fly_y = int(130 + 50 * math.sin(elapsed * 1.7))
        pygame.draw.ellipse(screen, (225, 244, 249), (fly_x - 12, fly_y - 13, 12, 11))
        pygame.draw.ellipse(screen, (225, 244, 249), (fly_x, fly_y - 13, 12, 11))
        pygame.draw.circle(screen, (55, 60, 55), (fly_x, fly_y), 6)

        if menu:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((30, 50, 35, 145))
            screen.blit(overlay, (0, 0))
            pygame.draw.rect(screen, (255, 252, 227), (290, 170, 420, 360), border_radius=24)
            heading = font.render("Menu", True, (45, 90, 58))
            screen.blit(heading, heading.get_rect(center=(500, 220)))
            options = ["Continuar", f"Sons: {'ligados' if sound_on else 'desligados'}", "Sair do jogo"]
            for i, label in enumerate(options):
                rect = pygame.Rect(340, 265 + i * 65, 320, 50)
                if i == menu_choice:
                    pygame.draw.rect(screen, (181, 224, 151), rect, border_radius=12)
                image = small.render(label, True, (45, 90, 58))
                screen.blit(image, image.get_rect(center=rect.center))
        pygame.display.flip()
    pygame.quit()
