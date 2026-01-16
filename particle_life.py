# pip install pygame
import pygame
import random
import math

# ================== 基本设置 ==================
window_size = 300
pygame.init()
window = pygame.display.set_mode((window_size, window_size))
clock = pygame.time.Clock()

atoms = []

# ================== 绘制函数 ==================
def draw_particle(surface, x, y, color, size):
    pygame.draw.circle(surface, color, (int(x), int(y)), size)

def draw_velocity(surface, a, scale=10):
    x, y = a["x"], a["y"]
    vx, vy = a["vx"], a["vy"]
    pygame.draw.line(
        surface,
        (0, 255, 0),
        (x, y),
        (x + vx * scale, y + vy * scale),
        1
    )

# ================== 粒子定义 ==================
def atom(x, y, c):
    return {"x": x, "y": y, "vx": 0.0, "vy": 0.0, "color": c}

def randomxy():
    return random.random() * window_size

def create(number, color):
    group = []
    for _ in range(number):
        a = atom(randomxy(), randomxy(), color)
        group.append(a)
        atoms.append(a)
    return group

# ================== 规则函数 ==================
def rule(atoms1, atoms2, g):
    for a in atoms1:
        fx = fy = 0.0
        for b in atoms2:
            dx = a["x"] - b["x"]
            dy = a["y"] - b["y"]
            d = math.hypot(dx, dy)
            if 0 < d < 80:
                F = g / d
                fx += F * dx
                fy += F * dy

        # 速度更新（强阻尼）
        a["vx"] = (a["vx"] + fx) * 0.5
        a["vy"] = (a["vy"] + fy) * 0.5

        # 位置更新
        a["x"] += a["vx"]
        a["y"] += a["vy"]

        # 边界反弹
        if a["x"] <= 0 or a["x"] >= window_size:
            a["vx"] *= -1
        if a["y"] <= 0 or a["y"] >= window_size:
            a["vy"] *= -1

# ================== 物理量：团簇半径 ==================
def cluster_radius(group):
    cx = sum(a["x"] for a in group) / len(group)
    cy = sum(a["y"] for a in group) / len(group)

    r = 0.0
    for a in group:
        dx = a["x"] - cx
        dy = a["y"] - cy
        r += math.hypot(dx, dy)

    return r / len(group)

# ================== 绘制 R(t) 曲线 ==================
def draw_radius_plot(surface, data, x, y, w, h):
    if len(data) < 2:
        return

    max_r = max(data)
    min_r = min(data)
    if max_r == min_r:
        max_r += 1

    # 背景
    pygame.draw.rect(surface, (40, 40, 40), (x, y, w, h))
    pygame.draw.rect(surface, (200, 200, 200), (x, y, w, h), 1)

    # 曲线
    for i in range(1, len(data)):
        x1 = x + (i - 1) / (len(data) - 1) * w
        y1 = y + h - (data[i - 1] - min_r) / (max_r - min_r) * h
        x2 = x + i / (len(data) - 1) * w
        y2 = y + h - (data[i] - min_r) / (max_r - min_r) * h
        pygame.draw.line(surface, (255, 255, 0), (x1, y1), (x2, y2), 2)

# ================== 初始化系统 ==================
yellow = create(100, (255, 255, 0))  # 只研究黄色

radius_history = []
max_history = 200

paused = True
step = False
run = True

# ================== 主循环 ==================
while run:

    step = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                paused = not paused
            elif event.key == pygame.K_n:
                step = True

    # 演化系统
    if not paused or step:
        rule(yellow, yellow, -0.1)

        R = cluster_radius(yellow)
        radius_history.append(R)
        if len(radius_history) > max_history:
            radius_history.pop(0)

    # ================== 绘制 ==================
    window.fill((0, 0, 0))

    for a in yellow:
        draw_particle(window, a["x"], a["y"], a["color"], 3)
        draw_velocity(window, a)

    draw_radius_plot(
        window,
        radius_history,
        x=10,
        y=window_size - 110,
        w=window_size - 20,
        h=100
    )

    pygame.display.flip()
    clock.tick(10)  # 慢放：10 FPS

pygame.quit()
