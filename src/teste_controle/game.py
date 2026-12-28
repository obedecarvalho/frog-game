"""Um pequeno playground para experimentar um controle USB."""

import math

import pygame

WIDTH, HEIGHT = 1100, 680
FIELD_WIDTH = 710
DEADZONE = 0.18


def axis(joystick: pygame.joystick.Joystick, index: int) -> float:
    return joystick.get_axis(index) if index < joystick.get_numaxes() else 0.0


def filtered(x: float, y: float) -> tuple[float, float]:
    magnitude = math.hypot(x, y)
    if magnitude <= DEADZONE:
        return 0.0, 0.0
    scale = min(1.0, (magnitude - DEADZONE) / (1 - DEADZONE)) / magnitude
    return x * scale, y * scale


def text(screen: pygame.Surface, font: pygame.font.Font, value: str,
         x: int, y: int, color: tuple[int, int, int] = (225, 232, 245)) -> None:
    screen.blit(font.render(value, True, color), (x, y))


def main() -> None:
    pygame.init()
    pygame.joystick.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Playground do controle")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 23)
    small = pygame.font.Font(None, 20)
    title = pygame.font.Font(None, 32)
    joystick = None
    x, y = FIELD_WIDTH / 2, HEIGHT / 2
    facing = (0.0, -1.0)
    color_index = 0
    colors = [(80, 190, 255), (255, 133, 140), (150, 230, 140), (244, 200, 90)]
    trail: list[tuple[int, int]] = []
    show_trail = True
    running = True

    while running:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_c:
                    color_index = (color_index + 1) % len(colors)
                elif event.key == pygame.K_r:
                    x, y = FIELD_WIDTH / 2, HEIGHT / 2
                    trail.clear()
                elif event.key == pygame.K_t:
                    show_trail = not show_trail
            elif event.type == pygame.JOYDEVICEADDED and joystick is None:
                joystick = pygame.joystick.Joystick(event.device_index)
                joystick.init()
            elif event.type == pygame.JOYDEVICEREMOVED and joystick is not None:
                if event.instance_id == joystick.get_instance_id():
                    joystick.quit()
                    joystick = None
            elif event.type == pygame.JOYBUTTONDOWN and joystick is not None:
                if event.instance_id == joystick.get_instance_id():
                    if event.button == 0:
                        color_index = (color_index + 1) % len(colors)
                    elif event.button == 1:
                        x, y = FIELD_WIDTH / 2, HEIGHT / 2
                        trail.clear()
                    elif event.button == 2:
                        show_trail = not show_trail
            # O primeiro controle disponível é selecionado; reconexões também funcionam.
        if joystick is None and pygame.joystick.get_count():
            joystick = pygame.joystick.Joystick(0)
            joystick.init()

        keys = pygame.key.get_pressed()
        dx = float(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - float(keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = float(keys[pygame.K_DOWN] or keys[pygame.K_s]) - float(keys[pygame.K_UP] or keys[pygame.K_w])
        aim_x, aim_y = 0.0, 0.0
        if joystick:
            jx, jy = filtered(axis(joystick, 0), axis(joystick, 1))
            dx += jx
            dy += jy
            if joystick.get_numhats():
                hx, hy = joystick.get_hat(0)
                dx += hx
                dy -= hy
            aim_x, aim_y = filtered(axis(joystick, 2), axis(joystick, 3))
        magnitude = math.hypot(dx, dy)
        if magnitude > 1:
            dx, dy = dx / magnitude, dy / magnitude
        speed = 380 if keys[pygame.K_LSHIFT] or (joystick and joystick.get_numbuttons() > 5 and joystick.get_button(5)) else 220
        x = max(20, min(FIELD_WIDTH - 20, x + dx * speed * dt))
        y = max(20, min(HEIGHT - 20, y + dy * speed * dt))
        if math.hypot(aim_x, aim_y) > 0:
            facing = (aim_x, aim_y)
        elif math.hypot(dx, dy) > 0:
            facing = (dx, dy)
        if show_trail and math.hypot(dx, dy) > 0:
            trail.append((int(x), int(y)))
            trail = trail[-100:]

        screen.fill((19, 26, 39))
        for gx in range(0, FIELD_WIDTH, 50):
            pygame.draw.line(screen, (29, 39, 55), (gx, 0), (gx, HEIGHT))
        for gy in range(0, HEIGHT, 50):
            pygame.draw.line(screen, (29, 39, 55), (0, gy), (FIELD_WIDTH, gy))
        if len(trail) > 1:
            pygame.draw.lines(screen, (58, 85, 103), False, trail, 3)
        pygame.draw.circle(screen, colors[color_index], (int(x), int(y)), 18)
        pygame.draw.circle(screen, (245, 250, 255),
                           (int(x + facing[0] * 12), int(y + facing[1] * 12)), 4)
        pygame.draw.rect(screen, (28, 36, 51), (FIELD_WIDTH, 0, WIDTH - FIELD_WIDTH, HEIGHT))
        px = FIELD_WIDTH + 18
        text(screen, title, "CONTROLE / DIAGNÓSTICO", px, 16)
        if joystick:
            text(screen, font, joystick.get_name()[:34], px, 53, (120, 220, 160))
            text(screen, small, f"ID: {joystick.get_instance_id()}  |  GUID: {joystick.get_guid()[:20]}", px, 79)
            text(screen, font, "Eixos (valor e posição)", px, 110)
            row = 138
            for i in range(min(joystick.get_numaxes(), 8)):
                value = joystick.get_axis(i)
                text(screen, small, f"{i}: {value:+.2f}", px, row)
                pygame.draw.line(screen, (100, 112, 130), (px + 95, row + 8), (px + 275, row + 8), 3)
                pygame.draw.circle(screen, (100, 205, 255), (int(px + 185 + value * 90), row + 8), 5)
                row += 25
            row += 8
            text(screen, font, "Botões pressionados em azul", px, row)
            row += 27
            for i in range(min(joystick.get_numbuttons(), 32)):
                bx, by = px + (i % 8) * 43, row + (i // 8) * 30
                active = joystick.get_button(i)
                pygame.draw.rect(screen, (56, 150, 210) if active else (60, 70, 86), (bx, by, 35, 24), border_radius=4)
                text(screen, small, str(i), bx + 9, by + 3)
            row += ((min(joystick.get_numbuttons(), 32) + 7) // 8) * 30 + 10
            hats = [joystick.get_hat(i) for i in range(joystick.get_numhats())]
            text(screen, small, f"Direcionais (hats): {hats or 'nenhum'}", px, row)
        else:
            text(screen, font, "Conecte um controle USB.", px, 65, (255, 190, 120))
            text(screen, small, "O teclado também funciona.", px, 94)
        text(screen, small, "Analógico esq. / direcional: mover", px, 545)
        text(screen, small, "Analógico dir.: olhar | botão 5: correr", px, 568)
        text(screen, small, "Botões 0: cor | 1: centro | 2: rastro", px, 591)
        text(screen, small, "WASD/setas | Shift | C cor | R centro", px, 614)
        text(screen, small, "T rastro | Esc sair", px, 637)
        pygame.display.flip()
    pygame.quit()
