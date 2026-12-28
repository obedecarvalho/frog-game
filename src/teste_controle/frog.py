"""Uma brincadeira tranquila com um sapo e uma lagoa."""

import math
import random
from array import array

import pygame

WIDTH, HEIGHT = 1000, 700
POND = pygame.Rect(580, 210, 340, 300)
HOUSE = pygame.Rect(260, 44, 120, 75)
ROOM = pygame.Rect(80, 65, 840, 570)
BED = pygame.Rect(130, 110, 150, 200)
TABLE = pygame.Rect(710, 140, 150, 100)
POOL = pygame.Rect(130, 405, 200, 150)
STAIRS = pygame.Rect(720, 415, 120, 105)
SHOWER = pygame.Rect(130, 385, 200, 155)
SINK = pygame.Rect(140, 150, 180, 120)
POTTY = pygame.Rect(720, 155, 120, 100)
FURNITURE = (BED, TABLE, STAIRS)
FROG_RADIUS = 27
FROG_COLORS = [(89, 194, 90), (246, 190, 78), (128, 173, 237), (225, 135, 187)]
LAKE_PORTAL = (920, 625)
DEEP_PORTAL = (100, 110)
SLIDE = pygame.Rect(720, 145, 120, 409)
SLIDE_START = (SLIDE.centerx, SLIDE.top + 15)
SLIDE_END = (SLIDE.centerx, SLIDE.bottom - 15)
LIGHT_SWITCH = (500, 100)
DEADZONE = 0.18

def axis(joystick: pygame.joystick.Joystick, index: int) -> float:
    return joystick.get_axis(index) if index < joystick.get_numaxes() else 0.0


def filtered(x: float, y: float) -> tuple[float, float]:
    magnitude = math.hypot(x, y)
    if magnitude <= DEADZONE:
        return 0.0, 0.0
    scale = min(1.0, (magnitude - DEADZONE) / (1 - DEADZONE)) / magnitude
    return x * scale, y * scale

def tongue_hits_fly(start: tuple[float, float], end: tuple[float, float],
                    fly: tuple[float, float]) -> bool:
    """Verifica o contato da mosca com qualquer ponto da língua."""
    vx, vy = end[0] - start[0], end[1] - start[1]
    length_squared = vx * vx + vy * vy
    if not length_squared:
        return False
    t = max(0.0, min(1.0, ((fly[0] - start[0]) * vx + (fly[1] - start[1]) * vy) / length_squared))
    return math.hypot(fly[0] - start[0] - t * vx, fly[1] - start[1] - t * vy) <= 11


def in_pond(x: float, y: float) -> bool:
    return ((x - POND.centerx) / (POND.width / 2)) ** 2 + ((y - POND.centery) / (POND.height / 2)) ** 2 < 1


def in_water(x: float, y: float, inside: bool, upstairs: bool = False) -> bool:
    if not inside:
        return in_pond(x, y)
    if upstairs:
        return False
    return ((x - POOL.centerx) / (POOL.width / 2 - 12)) ** 2 + (
        (y - POOL.centery) / (POOL.height / 2 - 12)
    ) ** 2 < 1


def roof_points() -> list[tuple[int, int]]:
    return [(HOUSE.left - 10, HOUSE.top + 12), (HOUSE.centerx, HOUSE.top - 42),
            (HOUSE.right + 10, HOUSE.top + 12)]


def touches_roof(x: float, y: float) -> bool:
    """Colisão circular com o telhado triangular, inclusive nas bordas inclinadas."""
    points = roof_points()
    signs = []
    for start, end in zip(points, points[1:] + points[:1]):
        vx, vy = end[0] - start[0], end[1] - start[1]
        signs.append(vx * (y - start[1]) - vy * (x - start[0]))
        projection = max(0.0, min(1.0, ((x - start[0]) * vx + (y - start[1]) * vy) / (vx * vx + vy * vy)))
        if math.hypot(x - (start[0] + projection * vx),
                      y - (start[1] + projection * vy)) < FROG_RADIUS:
            return True
    return all(sign >= 0 for sign in signs) or all(sign <= 0 for sign in signs)


def can_stand(x: float, y: float, inside: bool, upstairs: bool = False,
              house_enabled: bool = True) -> bool:
    """Testa o espaço ocupado pelo sapo, mantendo a colisão independente do desenho."""
    if inside:
        if not (ROOM.left + FROG_RADIUS <= x <= ROOM.right - FROG_RADIUS
                and ROOM.top + FROG_RADIUS <= y <= ROOM.bottom - FROG_RADIUS):
            return False
        obstacles = (SHOWER, SINK, POTTY, STAIRS) if upstairs else FURNITURE
    else:
        if house_enabled and touches_roof(x, y):
            return False
        obstacles = (HOUSE,) if house_enabled else ()
    return not any(rect.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2).collidepoint(x, y)
                   for rect in obstacles)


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


def make_theme(notes: tuple[int, ...], beat: float = 0.16) -> pygame.mixer.Sound | None:
    """Cria uma pequena melodia suave, sem depender de arquivos externos."""
    if not pygame.mixer.get_init():
        return None
    rate, _, channels = pygame.mixer.get_init()
    samples = array("h")
    count = int(rate * beat)
    for frequency in notes:
        for i in range(count):
            t = i / rate
            envelope = min(1.0, i / (rate * 0.015)) * (1 - i / count) ** 1.4
            value = int(2400 * envelope * (
                math.sin(2 * math.pi * frequency * t)
                + 0.25 * math.sin(4 * math.pi * frequency * t)))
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
    themes = {
        "bubble": make_theme((523, 659, 784, 1047)),
        "eyes": make_theme((659, 784, 988)),
        "mouth": make_theme((392, 494, 587)),
        "fart": make_theme((392, 330, 262), 0.19),
        "color": make_theme((523, 659, 784, 659, 1047)),
        "turn": make_theme((392, 494, 587, 784)),
        "dive": make_theme((784, 659, 523, 392), 0.2),
        "left_hand": make_theme((440, 554, 659)),
        "right_hand": make_theme((494, 622, 740)),
        "jump": make_theme((392, 523, 784)),
        # Canção de ninar descendente; notas repetidas deixam o embalo calmo.
        "sleeping": make_theme((392, 392, 330, 330, 294, 294, 262, 262), 0.38),
        # Gotas saltitantes sobem e descem durante o banho.
        "showering": make_theme((784, 988, 880, 1175, 988, 784, 880, 1047), 0.18),
        # Alternância ritmada sugere o movimento de escovar.
        "brushing": make_theme((523, 659, 523, 659, 587, 698, 587, 784), 0.15),
        # Uma sequência leve e brincalhona acompanha a ida ao penico.
        "using_potty": make_theme((392, 494, 440, 349, 392, 523, 494, 392), 0.21),
        # Pequenas notas repetidas lembram mastigadas, seguidas de satisfação.
        "eating": make_theme((523, 523, 659, 659, 587, 587, 784, 1047), 0.19),
        "stairs": make_theme((330, 392, 494, 659), 0.18),
        "fly": make_theme((659, 784, 988, 1047), 0.14),
        "tongue": make_theme((440, 659, 880), 0.09),
        "slide": make_theme((523, 659, 784, 659, 523, 392), 0.15),
    }
    background = make_theme((262, 330, 392, 330, 294, 349, 440, 349,
                             330, 392, 494, 392, 294, 349, 392, 330), 0.42)
    deep_background = make_theme((196, 247, 294, 247, 220, 262, 330, 262,
                                  247, 294, 370, 294, 220, 262, 294, 247), 0.52)
    background_channel = None
    if pygame.mixer.get_init() and background:
        pygame.mixer.set_reserved(1)
        background_channel = pygame.mixer.Channel(0)
        background_channel.set_volume(0.18)
        background_channel.play(background, loops=-1)
    sound_on = True
    background_on = True
    action_speeds = [("Rápida", 3.0), ("Normal", 5.0), ("Lenta", 10.0)]
    speed_index = 1

    def play(name: str) -> None:
        sound = themes.get(name) or sounds.get(name)
        if sound_on and sound:
            sound.play()

    def update_sound_setting() -> None:
        if background_channel:
            background_channel.set_volume(0.18 if sound_on and background_on else 0.0)
        if not sound_on and pygame.mixer.get_init():
            for channel in range(1, pygame.mixer.get_num_channels()):
                pygame.mixer.Channel(channel).stop()

    joystick = None
    x, y = 320.0, 390.0
    inside = False
    underwater = False
    portal_transition = 0.0
    portal_switched = False
    portal_ready = True
    slide_time = 0.0
    slide_bubble_timer = 0.0
    slide_ready = True
    house_enabled = True
    upstairs = False
    stairs_cooldown = 0.0
    stairs_ready = True
    stair_transition = 0.0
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
    sleeping = 0.0
    bed_cooldown = 0.0
    showering = 0.0
    shower_cooldown = 0.0
    brushing = 0.0
    sink_cooldown = 0.0
    using_potty = 0.0
    potty_cooldown = 0.0
    eating = 0.0
    eating_duration = action_speeds[speed_index][1]
    worm_wait = 0.0
    table_cooldown = 0.0
    flies_eaten = 0
    worms_eaten = 0
    fireflies_eaten = 0
    light_on = True
    switch_ready = True
    fly_clock = 0.0
    fly_respawn = 0.0
    lake_worm_respawn = 0.0
    firefly_respawn = 0.0
    caught_fly: tuple[float, float] | None = None
    catch_time = 0.0
    previous_activity = None
    tongue_was_active = False
    running = True

    def leave_disabled_scenes() -> None:
        nonlocal inside, upstairs, underwater, x, y, portal_transition, slide_time, caught_fly
        nonlocal sleeping, showering, brushing, eating, using_potty, stair_transition
        if inside:
            inside, upstairs = False, False
            x, y = float(HOUSE.centerx), float(HOUSE.bottom + FROG_RADIUS + 23)
            sleeping = showering = brushing = eating = using_potty = stair_transition = 0.0
        if underwater:
            underwater = False
            caught_fly = None
            x, y = 855.0, 625.0
            if background_channel and background:
                background_channel.play(background, loops=-1)
        portal_transition = slide_time = 0.0
        effects.clear()
        bubbles.clear()

    def action(name: str) -> None:
        nonlocal color
        if name == "turn" and not underwater and in_water(x, y, inside, upstairs):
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
                        menu_choice = (menu_choice - 1) % 6
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        menu_choice = (menu_choice + 1) % 6
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if menu_choice == 0:
                            menu = False
                        elif menu_choice == 1:
                            sound_on = not sound_on
                            update_sound_setting()
                        elif menu_choice == 2:
                            background_on = not background_on
                            update_sound_setting()
                        elif menu_choice == 3:
                            house_enabled = not house_enabled
                            if not house_enabled:
                                leave_disabled_scenes()
                        elif menu_choice == 4:
                            speed_index = (speed_index + 1) % len(action_speeds)
                        else:
                            running = False
                elif not sleeping and not showering and not brushing and not using_potty and not eating and not stair_transition and not portal_transition and not slide_time and event.key in key_actions:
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
                        update_sound_setting()
                    elif menu_choice == 2:
                        background_on = not background_on
                        update_sound_setting()
                    elif menu_choice == 3:
                        house_enabled = not house_enabled
                        if not house_enabled:
                            leave_disabled_scenes()
                    elif menu_choice == 4:
                        speed_index = (speed_index + 1) % len(action_speeds)
                    else:
                        running = False
                elif not menu and not sleeping and not showering and not brushing and not using_potty and not eating and not stair_transition and not portal_transition and not slide_time and event.button in actions:
                    if not underwater and event.button in (6, 7) and {6, 7}.issubset(held_triggers):
                        effects.pop("left_hand", None)
                        effects.pop("right_hand", None)
                        effects["jump"] = 0.8
                        play("jump")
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
        if keys[pygame.K_SPACE] and not menu and not (tongue_x or tongue_y):
            tongue_x, tongue_y = facing
        if menu:
            menu_dy = 0.0
            if joystick:
                menu_dy = axis(joystick, 1)
                if joystick.get_numhats() and joystick.get_hat(0)[1]:
                    menu_dy = -joystick.get_hat(0)[1]
            if abs(menu_dy) < 0.3:
                menu_move_ready = True
            elif menu_move_ready:
                menu_choice = (menu_choice + (1 if menu_dy > 0 else -1)) % 6
                menu_move_ready = False
        else:
            fly_clock += dt
            fly_respawn = max(0.0, fly_respawn - dt)
            lake_worm_respawn = max(0.0, lake_worm_respawn - dt)
            firefly_respawn = max(0.0, firefly_respawn - dt)
            if inside:
                switch_distance = math.hypot(x - LIGHT_SWITCH[0], y - LIGHT_SWITCH[1])
                if switch_distance > 65:
                    switch_ready = True
                if switch_ready and switch_distance < 38:
                    light_on = not light_on
                    switch_ready = False
                    caught_fly = None
                    play("eyes")
            portal = DEEP_PORTAL if underwater else LAKE_PORTAL
            if math.hypot(x - portal[0], y - portal[1]) > 75:
                portal_ready = True
            if house_enabled and not inside and not portal_transition and portal_ready and not slide_time and math.hypot(x - portal[0], y - portal[1]) < 42:
                portal_transition = 0.7
                portal_switched = False
                portal_ready = False
                effects.clear()
                bubbles.clear()
                caught_fly = None
                play("bubble")
            if portal_transition:
                portal_transition = max(0.0, portal_transition - dt)
                if portal_transition <= 0.35 and not portal_switched:
                    underwater = not underwater
                    portal_switched = True
                    x, y = (165.0, 110.0) if underwater else (855.0, 625.0)
                    if background_channel:
                        track = deep_background if underwater else background
                        if track:
                            background_channel.play(track, loops=-1)
            if underwater:
                if math.hypot(x - SLIDE_START[0], y - SLIDE_START[1]) > 70:
                    slide_ready = True
                if not portal_transition and not slide_time and slide_ready and math.hypot(x - SLIDE_START[0], y - SLIDE_START[1]) < 35:
                    slide_time = 1.6
                    slide_bubble_timer = 0.0
                    slide_ready = False
                    effects.clear()
                    play("slide")
                if slide_time and not portal_transition:
                    slide_time = max(0.0, slide_time - dt)
                    progress = 1 - slide_time / 1.6
                    x = SLIDE_START[0] + (SLIDE_END[0] - SLIDE_START[0]) * progress
                    y = SLIDE_START[1] + (SLIDE_END[1] - SLIDE_START[1]) * progress
                    slide_bubble_timer -= dt
                    if slide_bubble_timer <= 0:
                        bubbles.append([x + random.uniform(-25, 25), y,
                                        random.uniform(5, 10), random.uniform(-18, 18)])
                        slide_bubble_timer = 0.12
            transitioning = stair_transition > 0
            if transitioning:
                stair_transition = max(0.0, stair_transition - dt)
                progress = 1 - stair_transition / 0.9
                x = float(STAIRS.centerx)
                y = STAIRS.top + 25 + progress * (STAIRS.height - 50)
                if not stair_transition:
                    upstairs = not upstairs
                    x, y = float(STAIRS.centerx), float(STAIRS.bottom + FROG_RADIUS + 8)
                    stairs_cooldown = 1.0
                    stairs_ready = False
            bed_cooldown = max(0.0, bed_cooldown - dt)
            shower_cooldown = max(0.0, shower_cooldown - dt)
            sink_cooldown = max(0.0, sink_cooldown - dt)
            potty_cooldown = max(0.0, potty_cooldown - dt)
            table_cooldown = max(0.0, table_cooldown - dt)
            stairs_cooldown = max(0.0, stairs_cooldown - dt)
            if inside and not STAIRS.inflate((FROG_RADIUS + 20) * 2, (FROG_RADIUS + 20) * 2).collidepoint(x, y):
                stairs_ready = True
            worm_wait = max(0.0, worm_wait - dt)
            if sleeping:
                sleeping = max(0.0, sleeping - dt)
                if not sleeping:
                    x, y = float(BED.centerx), float(BED.bottom + FROG_RADIUS + 8)
                    bed_cooldown = 1.0
            if showering:
                showering = max(0.0, showering - dt)
                if not showering:
                    x, y = float(SHOWER.centerx), float(SHOWER.bottom + FROG_RADIUS + 8)
                    shower_cooldown = 1.0
            if brushing:
                brushing = max(0.0, brushing - dt)
                if not brushing:
                    x, y = float(SINK.centerx), float(SINK.bottom + FROG_RADIUS + 25)
                    sink_cooldown = 1.0
            if using_potty:
                using_potty = max(0.0, using_potty - dt)
                if not using_potty:
                    x, y = float(POTTY.centerx), float(POTTY.bottom + FROG_RADIUS + 25)
                    potty_cooldown = 1.0
            if eating:
                eating = max(0.0, eating - dt)
                if not eating:
                    worm_wait = 5.0
                    x, y = float(TABLE.centerx), float(TABLE.bottom + FROG_RADIUS + 30)
                    table_cooldown = 1.0
            magnitude = math.hypot(dx, dy)
            if "jump" in effects or sleeping or showering or brushing or using_potty or eating or transitioning or portal_transition or slide_time:
                dx, dy, magnitude = 0.0, 0.0, 0.0
            if magnitude > 1:
                dx, dy = dx / magnitude, dy / magnitude
            swimming = underwater or in_water(x, y, inside, upstairs)
            if magnitude > 0:
                facing = (dx / math.hypot(dx, dy), dy / math.hypot(dx, dy))
                next_x = max(45, min(WIDTH - 45, x + dx * (135 if swimming else 180) * dt))
                next_y = max(45, min(HEIGHT - 45, y + dy * (135 if swimming else 180) * dt))
                bed_contact = BED.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2)
                stair_contact = STAIRS.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2)
                if underwater:
                    x, y = next_x, next_y
                elif inside and stairs_ready and not stairs_cooldown and stair_contact.collidepoint(next_x, next_y):
                    stair_transition = 0.9
                    x, y = float(STAIRS.centerx), float(STAIRS.top + 25)
                    stairs_ready = False
                    bubbles.clear()
                    effects.clear()
                    hop_phase = 0
                elif inside and not upstairs and not bed_cooldown and bed_contact.collidepoint(next_x, next_y):
                    sleeping = action_speeds[speed_index][1]
                    x, y = float(BED.centerx), float(BED.centery + 20)
                    effects.clear()
                    hop_phase = 0
                elif inside and upstairs and not shower_cooldown and SHOWER.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2).collidepoint(next_x, next_y):
                    showering = action_speeds[speed_index][1]
                    x, y = float(SHOWER.centerx), float(SHOWER.centery + 10)
                    effects.clear()
                    hop_phase = 0
                elif inside and upstairs and not sink_cooldown and SINK.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2).collidepoint(next_x, next_y):
                    brushing = action_speeds[speed_index][1]
                    x, y = float(SINK.centerx), float(SINK.bottom + FROG_RADIUS + 3)
                    effects.clear()
                    hop_phase = 0
                elif inside and upstairs and not potty_cooldown and POTTY.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2).collidepoint(next_x, next_y):
                    using_potty = action_speeds[speed_index][1]
                    x, y = float(POTTY.centerx), float(POTTY.bottom + FROG_RADIUS + 3)
                    effects.clear()
                    hop_phase = 0
                elif inside and not upstairs and not table_cooldown and not worm_wait and TABLE.inflate(FROG_RADIUS * 2, FROG_RADIUS * 2).collidepoint(next_x, next_y):
                    eating_duration = action_speeds[speed_index][1]
                    eating = eating_duration
                    x, y = float(TABLE.centerx), float(TABLE.bottom + FROG_RADIUS + 3)
                    effects.clear()
                    hop_phase = 0
                elif (not inside and house_enabled and dy < 0
                      and HOUSE.centerx - 25 <= next_x <= HOUSE.centerx + 25
                      and y >= HOUSE.bottom + FROG_RADIUS
                      and next_y <= HOUSE.bottom + FROG_RADIUS):
                    inside = True
                    caught_fly = None
                    x, y = 500.0, 550.0
                    bubbles.clear()
                    effects.pop("dive", None)
                elif inside and not upstairs and dy > 0 and 460 <= next_x <= 540 and next_y >= 605:
                    inside = False
                    caught_fly = None
                    x, y = float(HOUSE.centerx), float(HOUSE.bottom + FROG_RADIUS + 23)
                    bubbles.clear()
                else:
                    # Testar cada eixo separadamente permite deslizar pelas paredes.
                    if can_stand(next_x, y, inside, upstairs, house_enabled) and ("dive" not in effects or in_water(next_x, y, inside, upstairs)):
                        x = next_x
                    if can_stand(x, next_y, inside, upstairs, house_enabled) and ("dive" not in effects or in_water(x, next_y, inside, upstairs)):
                        y = next_y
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

        activity = ("sleeping" if sleeping else "showering" if showering else
                    "brushing" if brushing else "using_potty" if using_potty else
                    "eating" if eating else "stairs" if stair_transition else None)
        if not menu:
            if activity and activity != previous_activity:
                play(activity)
            previous_activity = activity

        if underwater:
            screen.fill((118, 205, 229))
            for rx, ry, rw, rh in ((130, 205, 110, 40), (350, 85, 90, 30),
                                    (390, 455, 120, 35), (750, 120, 95, 35),
                                    (760, 565, 100, 30)):
                pygame.draw.arc(screen, (190, 236, 242), (rx, ry, rw, rh), 0.3, 2.7, 3)
            for rock_x, rock_y, w, h in ((135, 525, 75, 48), (350, 600, 90, 55),
                                         (530, 365, 70, 44), (870, 560, 90, 52),
                                         (320, 245, 65, 40)):
                pygame.draw.ellipse(screen, (126, 158, 153), (rock_x, rock_y, w, h))
                pygame.draw.ellipse(screen, (164, 184, 173), (rock_x + 6, rock_y + 4, w - 15, h - 14))
            for plant_x, plant_y in ((70, 360), (245, 440), (440, 165), (570, 565),
                                     (870, 290), (945, 450)):
                for side in (-1, 0, 1):
                    leaf = (plant_x + side * 12, plant_y + abs(side) * 5)
                    pygame.draw.ellipse(screen, (72, 157, 120),
                                        (leaf[0] - 7, leaf[1] - 18, 14, 36))
                pygame.draw.circle(screen, (57, 139, 108), (plant_x, plant_y + 5), 7)
            for i in range(18):
                bx = 35 + i * 55 + int(8 * math.sin(elapsed + i))
                by = int((650 - elapsed * (22 + i % 3 * 5) - i * 41) % 680)
                pygame.draw.circle(screen, (178, 226, 231), (bx, by), 4 + i % 5, 2)
            pygame.draw.rect(screen, (226, 73, 73), SLIDE, border_radius=8)
            pygame.draw.rect(screen, (250, 245, 235), SLIDE.inflate(-16, -12), border_radius=4)
            for slide_y in range(SLIDE.top + 26, SLIDE.bottom - 6, 25):
                pygame.draw.line(screen, (226, 73, 73), (SLIDE.left + 10, slide_y),
                                 (SLIDE.right - 10, slide_y), 4)
        elif not inside:
            screen.fill((157, 215, 119))
            for gx, gy in [(65, 90), (240, 145), (430, 75), (120, 570), (380, 600),
                           (520, 500), (900, 100), (925, 610), (650, 620)]:
                pygame.draw.line(screen, (110, 186, 91), (gx, gy), (gx - 5, gy - 10), 3)
                pygame.draw.line(screen, (110, 186, 91), (gx, gy), (gx + 5, gy - 12), 3)
            pygame.draw.ellipse(screen, (107, 190, 219), POND.inflate(14, 14))
            pygame.draw.ellipse(screen, (118, 205, 229), POND)
            pygame.draw.arc(screen, (190, 236, 242), (650, 275, 90, 35), 0.3, 2.7, 3)
            pygame.draw.arc(screen, (190, 236, 242), (785, 410, 70, 25), 0.3, 2.7, 3)
            if house_enabled:
                pygame.draw.rect(screen, (165, 113, 68), HOUSE)
                for plank_y in range(HOUSE.top + 20, HOUSE.bottom, 24):
                    pygame.draw.line(screen, (133, 86, 54), (HOUSE.left, plank_y), (HOUSE.right, plank_y), 2)
                roof = roof_points()
                pygame.draw.polygon(screen, (120, 80, 54), roof)
                pygame.draw.lines(screen, (98, 65, 45), False, roof, 5)
                door = pygame.Rect(HOUSE.centerx - 22, HOUSE.bottom - 49, 44, 49)
                pygame.draw.rect(screen, (105, 69, 43), door)
                pygame.draw.circle(screen, (231, 192, 108), (door.right - 8, door.centery), 3)
                window = pygame.Rect(HOUSE.left + 8, door.top, 26, 26)
                pygame.draw.rect(screen, (113, 76, 49), window)
                pygame.draw.rect(screen, (164, 209, 211), window.inflate(-7, -7))
        else:
            screen.fill((189, 157, 122))
            pygame.draw.rect(screen, (246, 224, 181), ROOM, border_radius=10)
            for floor_y in range(120, ROOM.bottom, 70):
                pygame.draw.line(screen, (233, 206, 163), (ROOM.left + 5, floor_y), (ROOM.right - 5, floor_y), 2)
            if not upstairs:
                pygame.draw.rect(screen, (146, 102, 70), BED, border_radius=10)
                pygame.draw.rect(screen, (240, 244, 226), BED.inflate(-14, -14), border_radius=8)
                pygame.draw.rect(screen, (153, 197, 220), (BED.x + 8, BED.y + 85, BED.width - 16, BED.height - 93), border_radius=6)
                pygame.draw.rect(screen, (255, 252, 235), (BED.x + 30, BED.y + 24, BED.width - 60, 48), border_radius=14)
                pygame.draw.ellipse(screen, (224, 224, 211), POOL.inflate(8, 8))
                pygame.draw.ellipse(screen, (255, 252, 237), POOL)
                pygame.draw.ellipse(screen, (118, 205, 229), POOL.inflate(-24, -24))
                pygame.draw.arc(screen, (190, 236, 242), (POOL.x + 40, POOL.y + 50, 65, 25), 0.3, 2.7, 3)
                pygame.draw.circle(screen, (156, 168, 165), (POOL.right - 27, POOL.centery - 42), 7)
                pygame.draw.rect(screen, (180, 121, 75), TABLE, border_radius=12)
                pygame.draw.rect(screen, (204, 151, 97), TABLE.inflate(-12, -12), border_radius=8)
                pygame.draw.circle(screen, (239, 239, 220), TABLE.center, 28)
                pygame.draw.circle(screen, (203, 215, 205), TABLE.center, 20, 2)
                if not worm_wait:
                    worm_length = 1.0 if not eating else eating / eating_duration
                    points = [(TABLE.centerx - 16 + i * 4,
                               TABLE.centery + int(4 * math.sin(i * 0.8 - elapsed * 5)))
                              for i in range(max(2, int(9 * worm_length)))]
                    pygame.draw.lines(screen, (196, 113, 121), False, points, 6)
                pygame.draw.rect(screen, (141, 92, 60), (450, ROOM.bottom - 12, 100, 12))
                pygame.draw.rect(screen, (205, 159, 102), (460, ROOM.bottom - 6, 80, 6))
            else:
                pygame.draw.ellipse(screen, (83, 166, 90), POTTY)
                pygame.draw.ellipse(screen, (139, 211, 124), POTTY.inflate(-12, -12))
                pygame.draw.ellipse(screen, (74, 142, 78), POTTY.inflate(-42, -37))
                pygame.draw.rect(screen, (210, 190, 155), SINK, border_radius=10)
                pygame.draw.ellipse(screen, (249, 250, 235), SINK.inflate(-18, -22))
                pygame.draw.ellipse(screen, (207, 229, 226), SINK.inflate(-38, -38))
                pygame.draw.circle(screen, (145, 163, 159), SINK.center, 5)
                pygame.draw.line(screen, (155, 170, 167), (SINK.centerx, SINK.top + 4),
                                 (SINK.centerx, SINK.top + 27), 7)
                pygame.draw.rect(screen, (212, 226, 220), SHOWER, border_radius=10)
                pygame.draw.rect(screen, (240, 246, 238), SHOWER.inflate(-12, -12), border_radius=8)
                for tile_x in range(SHOWER.left + 40, SHOWER.right, 40):
                    pygame.draw.line(screen, (218, 230, 224), (tile_x, SHOWER.top + 8),
                                     (tile_x, SHOWER.bottom - 8), 2)
                pygame.draw.circle(screen, (161, 176, 173), (SHOWER.centerx, SHOWER.bottom - 26), 9)
                pygame.draw.line(screen, (155, 170, 167), (SHOWER.centerx, SHOWER.top + 8),
                                 (SHOWER.centerx, SHOWER.top + 31), 6)
                pygame.draw.ellipse(screen, (155, 170, 167),
                                    (SHOWER.centerx - 22, SHOWER.top + 26, 44, 13))
            pygame.draw.rect(screen, (125, 79, 49), STAIRS, border_radius=8)
            pygame.draw.rect(screen, (184, 132, 83), STAIRS.inflate(-16, -12), border_radius=4)
            for stair_y in range(STAIRS.top + 26, STAIRS.bottom - 6, 25):
                pygame.draw.line(screen, (125, 79, 49), (STAIRS.left + 10, stair_y),
                                 (STAIRS.right - 10, stair_y), 4)
        swimming = underwater or in_water(x, y, inside, upstairs)
        jumping = "jump" in effects
        jump = (math.sin((0.8 - effects["jump"]) / 0.8 * math.pi) * 85
                if jumping else abs(math.sin((0.9 - stair_transition) * 15)) * 6
                if stair_transition else 0 if swimming else abs(math.sin(hop_phase)) * 18)
        fx, fy = int(x), int(y - jump)
        frog_color = FROG_COLORS[color]
        pulse_puff = (1 + math.sin(elapsed * 4)) / 2
        pulse_eyes = abs(math.sin((0.8 - effects["eyes"]) / 0.8 * math.pi * 3)) if "eyes" in effects else 0
        diving = "dive" in effects and not jumping
        turned = "turn" in effects
        tongue_allowed = (not portal_transition and not slide_time and not sleeping and not showering and not brushing
                          and not using_potty and not eating and not stair_transition
                          and not diving and not turned)
        if caught_fly is not None and not menu:
            if (inside and light_on) or not tongue_allowed:
                caught_fly = None
            else:
                catch_time = max(0.0, catch_time - dt)
                if not catch_time:
                    caught_fly = None
                    if inside:
                        fireflies_eaten += 1
                        firefly_respawn = 3.0
                    elif underwater:
                        worms_eaten += 1
                        lake_worm_respawn = 3.0
                    else:
                        flies_eaten += 1
                        fly_respawn = 3.0
                    effects["mouth"] = 0.8
                    play("fly")
        fly_pos = (490 + 165 * math.sin(fly_clock * 0.9),
                   130 + 50 * math.sin(fly_clock * 1.7))
        lake_worm_pos = (410 + 130 * math.sin(fly_clock * 0.7),
                         350 + 85 * math.sin(fly_clock * 1.1))
        firefly_pos = (490 + 150 * math.sin(fly_clock * 0.8),
                       340 + 120 * math.sin(fly_clock * 1.2))
        tongue_visible = tongue_allowed and (caught_fly is not None or math.hypot(tongue_x, tongue_y) > 0)
        if not menu:
            if tongue_visible and not tongue_was_active and caught_fly is None:
                play("tongue")
            tongue_was_active = tongue_visible
        prey_available = (not firefly_respawn and not light_on if inside else
                          not lake_worm_respawn if underwater else not fly_respawn)
        prey_pos = firefly_pos if inside else lake_worm_pos if underwater else fly_pos
        if not menu and prey_available and caught_fly is None and tongue_visible:
            tongue_end = (fx + tongue_x * 120, fy + tongue_y * 120)
            if tongue_hits_fly((fx, fy), tongue_end, prey_pos):
                caught_fly = prey_pos
                catch_time = 0.45
        if swimming and not diving and not jumping and not underwater:
            pygame.draw.ellipse(screen, (191, 238, 244), (fx - 47, fy + 8, 94, 22), 3)
        elif not diving and not underwater:
            pygame.draw.ellipse(screen, (107, 172, 88), (int(x) - 37, int(y) + 24, 74, 15))
            pygame.draw.ellipse(screen, frog_color, (fx - 47, fy + 10, 35, 22))
            pygame.draw.ellipse(screen, frog_color, (fx + 12, fy + 10, 35, 22))
        if not diving:
            size = int(35 + 8 * pulse_puff)
            if underwater:
                for side in (-1, 1):
                    stroke = math.sin(elapsed * 7 + (0 if side == 1 else math.pi))
                    hand = (fx + side * (45 + int(7 * stroke)), fy - 2 + int(9 * stroke))
                    foot = (fx + side * (32 + int(6 * stroke)), fy + 28 + int(7 * stroke))
                    if not slide_time and ("left_hand" if side == -1 else "right_hand") not in effects:
                        pygame.draw.line(screen, frog_color, (fx + side * 23, fy + 5), hand, 10)
                        pygame.draw.circle(screen, frog_color, hand, 7)
                    pygame.draw.line(screen, frog_color, (fx + side * 18, fy + 20), foot, 11)
                    pygame.draw.ellipse(screen, frog_color, (foot[0] - 10, foot[1] - 5, 20, 11))
            pygame.draw.ellipse(screen, frog_color, (fx - size, fy - 29, size * 2, 60))
            for side, name in ((-1, "left_hand"), (1, "right_hand")):
                if name in effects or jumping or slide_time:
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
                if sleeping or showering:
                    pygame.draw.arc(screen, (38, 53, 39), (fx + ex - 8, fy - 30, 16, 9), math.pi, math.tau, 2)
                elif not turned:
                    pygame.draw.circle(screen, (255, 255, 239), (fx + ex, fy - 27), eye_size)
                    pygame.draw.circle(screen, (38, 53, 39), (fx + ex + int(facing[0] * 3), fy - 27 + int(facing[1] * 3)), 4)
            if not turned and not sleeping and not showering:
                if "mouth" in effects or tongue_visible or eating or brushing:
                    opening = (1.0 if brushing else (0.3 + 0.7 * abs(math.sin(elapsed * 8))) if eating else 1.0 if tongue_visible else
                               abs(math.sin((0.8 - effects["mouth"]) / 0.8 * math.pi * 3)))
                    pygame.draw.ellipse(screen, (105, 43, 49), (fx - 19, fy - 8, 38, max(2, int(30 * opening))))
                    if brushing:
                        for tooth in range(4):
                            pygame.draw.rect(screen, (255, 255, 244),
                                             (fx - 13 + tooth * 7, fy - 3, 6, 9), border_radius=2)
                else:
                    pygame.draw.arc(screen, (45, 100, 49), (fx - 14, fy - 10, 28, 19), 3.3, 6.1, 2)
        else:
            for i in range(4):
                pygame.draw.circle(screen, (225, 250, 250), (fx - 20 + i * 13, fy + int(5 * math.sin(elapsed * 5 + i))), 3 + i % 2, 2)
        if swimming and not diving and not jumping and not underwater:
            pygame.draw.arc(screen, (191, 238, 244), (fx - 48, fy + 4, 96, 28), 3.15, 6.2, 3)
        if tongue_visible:
            if caught_fly is not None:
                progress = catch_time / 0.45
                end = (int(fx + (caught_fly[0] - fx) * progress),
                       int(fy + (caught_fly[1] - fy) * progress))
            else:
                end = (int(fx + tongue_x * 120), int(fy + tongue_y * 120))
            pygame.draw.line(screen, (239, 110, 133), (fx, fy), end, 9)
            pygame.draw.circle(screen, (239, 110, 133), end, 6)
        if "fart" in effects and not diving:
            for i in range(3):
                pygame.draw.circle(screen, (219, 235, 185), (fx - 45 - i * 15, fy + 10 - i * 5), 7 + i * 2)
        for bx, by, radius, _ in bubbles:
            pygame.draw.circle(screen, (226, 249, 250), (int(bx), int(by)), int(radius), 2)
            pygame.draw.circle(screen, (255, 255, 255), (int(bx - radius / 3), int(by - radius / 3)), 2)

        if sleeping:
            zzz = small.render("Zzz...", True, (90, 105, 155))
            screen.blit(zzz, (fx + 35, fy - 60 - int(5 * math.sin(elapsed * 2))))
        elif inside and (showering or eating):
            # Braço e mão acompanham o objeto enquanto o sapo estiver por perto.
            hand = (fx + 48, fy - 12)
            pygame.draw.line(screen, frog_color, (fx + 25, fy + 8), hand, 12)
            pygame.draw.circle(screen, frog_color, hand, 8)
            if showering:
                pygame.draw.line(screen, (164, 105, 66), hand, (fx + 55, fy - 33), 5)
                pygame.draw.rect(screen, (239, 200, 120), (fx + 47, fy - 43, 17, 13), border_radius=3)
                for bristle_x in (49, 53, 57, 61):
                    pygame.draw.line(screen, (255, 245, 211), (fx + bristle_x, fy - 43),
                                     (fx + bristle_x, fy - 48), 2)
            else:
                pygame.draw.line(screen, (210, 215, 211), hand, (fx + 55, fy - 32), 5)
                pygame.draw.ellipse(screen, (235, 239, 233), (fx + 49, fy - 42, 12, 15))

        if showering:
            for i in range(12):
                drop_x = SHOWER.centerx - 30 + (i % 4) * 20
                drop_y = SHOWER.top + 43 + int((elapsed * 100 + (i // 4) * 29) % 85)
                pygame.draw.line(screen, (110, 196, 222), (drop_x, drop_y), (drop_x - 2, drop_y + 7), 3)
        if brushing:
            brush_x = fx + int(12 * math.sin(elapsed * 9))
            pygame.draw.line(screen, frog_color, (fx + 25, fy + 13), (brush_x + 20, fy + 4), 10)
            pygame.draw.line(screen, (116, 182, 222), (brush_x - 8, fy + 4), (brush_x + 22, fy + 4), 5)
            pygame.draw.rect(screen, (246, 250, 240), (brush_x - 10, fy - 1, 14, 6), border_radius=3)
            for i in range(4):
                bubble_x = brush_x - 13 + i * 8
                bubble_y = fy - 7 - int((elapsed * 14 + i * 4) % 10)
                pygame.draw.circle(screen, (220, 245, 246), (bubble_x, bubble_y), 3 + i % 2, 1)
        if using_potty:
            start = (fx + 14, fy + 9)
            end = (POTTY.centerx + 14, POTTY.centery + 5)
            control = (fx + 42, end[1] - 28)

            def stream_point(t: float) -> tuple[int, int]:
                return (int((1 - t) ** 2 * start[0] + 2 * (1 - t) * t * control[0] + t ** 2 * end[0]),
                        int((1 - t) ** 2 * start[1] + 2 * (1 - t) * t * control[1] + t ** 2 * end[1]))

            pygame.draw.lines(screen, (235, 190, 68), False,
                              [stream_point(i / 24) for i in range(25)], 3)
            for i in range(5):
                t = (elapsed * 1.8 + i / 5) % 1
                pygame.draw.circle(screen, (255, 229, 109), stream_point(t), 3)
            for i in range(4):
                phase = (elapsed * 2 + i / 4) % 1
                splash_x = end[0] + int((i - 1.5) * 6 * phase)
                splash_y = end[1] - int(15 * math.sin(phase * math.pi))
                pygame.draw.circle(screen, (255, 225, 105), (splash_x, splash_y), 2)
            pygame.draw.arc(screen, (202, 229, 157), (end[0] - 15, end[1] - 3, 30, 12), 3.2, 6.1, 2)

        if inside and not light_on:
            darkness = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            darkness.fill((12, 24, 40, 165))
            screen.blit(darkness, (0, 0))
        if inside:
            switch_rect = pygame.Rect(LIGHT_SWITCH[0] - 12, LIGHT_SWITCH[1] - 18, 24, 36)
            pygame.draw.rect(screen, (226, 223, 199), switch_rect, border_radius=5)
            pygame.draw.rect(screen, (107, 115, 104), (LIGHT_SWITCH[0] - 4,
                             LIGHT_SWITCH[1] - 10 if light_on else LIGHT_SWITCH[1], 8, 10),
                             border_radius=2)
        if inside and not light_on and (caught_fly is not None or not firefly_respawn):
            firefly_x, firefly_y = end if caught_fly is not None and tongue_visible else map(int, firefly_pos)
            glow = pygame.Surface((66, 66), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 232, 102, 35), (33, 33), 30)
            pygame.draw.circle(glow, (255, 235, 122, 65), (33, 33), 18)
            screen.blit(glow, (firefly_x - 33, firefly_y - 33))
            pygame.draw.ellipse(screen, (219, 237, 223), (firefly_x - 10, firefly_y - 9, 9, 7))
            pygame.draw.ellipse(screen, (219, 237, 223), (firefly_x + 1, firefly_y - 9, 9, 7))
            pygame.draw.circle(screen, (255, 233, 108), (firefly_x, firefly_y), 6)
            pygame.draw.circle(screen, (80, 77, 50), (firefly_x, firefly_y - 3), 3)

        # A mosca voa acima do sapo e permanece visível quando seus caminhos se cruzam.
        if not inside and not underwater and (caught_fly is not None or not fly_respawn):
            fly_x, fly_y = end if caught_fly is not None and tongue_visible else map(int, fly_pos)
            pygame.draw.ellipse(screen, (225, 244, 249), (fly_x - 12, fly_y - 13, 12, 11))
            pygame.draw.ellipse(screen, (225, 244, 249), (fly_x, fly_y - 13, 12, 11))
            pygame.draw.circle(screen, (55, 60, 55), (fly_x, fly_y), 6)

        if underwater and (caught_fly is not None or not lake_worm_respawn):
            worm_x, worm_y = end if caught_fly is not None and tongue_visible else map(int, lake_worm_pos)
            worm_points = [(worm_x - 16 + i * 4,
                            worm_y + int(4 * math.sin(i * 0.8 - fly_clock * 5)))
                           for i in range(9)]
            pygame.draw.lines(screen, (196, 113, 121), False, worm_points, 6)
            pygame.draw.circle(screen, (78, 54, 52), (worm_x + 15, worm_y - 1), 2)

        if not inside and house_enabled:
            portal = DEEP_PORTAL if underwater else LAKE_PORTAL
            pygame.draw.circle(screen, (220, 250, 252), portal, 29, 3)
            pygame.draw.circle(screen, (255, 255, 255), (portal[0] - 10, portal[1] - 10), 5)
        if portal_transition:
            for i in range(14):
                radius = 5 + i % 4 * 3
                bx = int(WIDTH / 2 + math.sin(i * 2.4) * (120 + i * 25))
                by = int((i * 93 + portal_transition * 280) % HEIGHT)
                pygame.draw.circle(screen, (217, 248, 250), (bx, by), radius, 2)

        counter_color = (235, 230, 165) if inside and not light_on else (45, 90, 58)
        counter = small.render(f"Moscas: {flies_eaten}", True, counter_color)
        screen.blit(counter, (20, 18))
        worm_counter = small.render(f"Minhocas: {worms_eaten}", True, counter_color)
        screen.blit(worm_counter, (20, 43))
        firefly_counter = small.render(f"Vagalumes: {fireflies_eaten}", True, counter_color)
        screen.blit(firefly_counter, (20, 68))

        if menu:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((30, 50, 35, 145))
            screen.blit(overlay, (0, 0))
            pygame.draw.rect(screen, (255, 252, 227), (290, 130, 420, 480), border_radius=24)
            heading = font.render("Menu", True, (45, 90, 58))
            screen.blit(heading, heading.get_rect(center=(500, 220)))
            options = ["Continuar", f"Sons: {'ligados' if sound_on else 'desligados'}",
                       f"Música de fundo: {'ligada' if background_on else 'desligada'}",
                       f"Cenas: {'habilitada' if house_enabled else 'desabilitada'}",
                       f"Ações: {action_speeds[speed_index][0]} ({int(action_speeds[speed_index][1])} s)",
                       "Sair do jogo"]
            for i, label in enumerate(options):
                rect = pygame.Rect(340, 250 + i * 57, 320, 48)
                if i == menu_choice:
                    pygame.draw.rect(screen, (181, 224, 151), rect, border_radius=12)
                image = small.render(label, True, (45, 90, 58))
                screen.blit(image, image.get_rect(center=rect.center))
        pygame.display.flip()
    pygame.quit()

if __name__ == "__main__":
    main()
