# interactive_experiment.py
# pip install pygame
import pygame, random, math, csv, time
from collections import deque

# ========= 参数 =========
WINDOW = 400
N_YELLOW = 100
cutoff = 80.0       # 感知半径
g = -0.1            # 规则里 g （负代表排斥）
alpha = 0.5         # 速度更新系数 (原来是 *0.5)
noise_amp = 0.0     # 噪声幅度（可用 M 开关）
dt = 1.0            # 隐含时间步 (保持为1实现原行为)

# ========= 初始化 =========
pygame.init()
screen = pygame.display.set_mode((WINDOW, WINDOW))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 18)

# ========= 工具 / 动力学 =========
def atom(x,y):
    return {"x":x,"y":y,"vx":0.0,"vy":0.0}

def randomxy():
    return random.random()*WINDOW

def create_group(n):
    return [atom(randomxy(), randomxy()) for _ in range(n)]

def rule_step(group1, group2, g, cutoff, alpha, noise_amp, boundary_reflect):
    # uses same algebra as your code: F = g/d ; fx += F*dx
    for a in group1:
        fx = fy = 0.0
        for b in group2:
            dx = a["x"] - b["x"]
            dy = a["y"] - b["y"]
            d = math.hypot(dx, dy)
            if 0 < d < cutoff:
                F = g / d
                fx += F * dx
                fy += F * dy
        # velocity update with alpha
        a["vx"] = (a["vx"] + fx) * alpha
        a["vy"] = (a["vy"] + fy) * alpha
        # add noise
        if noise_amp > 0:
            a["vx"] += (random.random()*2-1)*noise_amp
            a["vy"] += (random.random()*2-1)*noise_amp
        # position update
        a["x"] += a["vx"] * dt
        a["y"] += a["vy"] * dt
        # boundary
        if boundary_reflect:
            if a["x"] < 0:
                a["x"] = 0; a["vx"] *= -1
            if a["x"] > WINDOW:
                a["x"] = WINDOW; a["vx"] *= -1
            if a["y"] < 0:
                a["y"] = 0; a["vy"] *= -1
            if a["y"] > WINDOW:
                a["y"] = WINDOW; a["vy"] *= -1

# ========= 观测量 =========
def centroid(group):
    cx = sum(a["x"] for a in group)/len(group)
    cy = sum(a["y"] for a in group)/len(group)
    return cx, cy

def cluster_radius(group):
    cx, cy = centroid(group)
    r = sum(math.hypot(a["x"]-cx, a["y"]-cy) for a in group)/len(group)
    return r

def mean_speed(group):
    return sum(math.hypot(a["vx"], a["vy"]) for a in group)/len(group)

def outlier_count(group, factor=2.0):
    cx, cy = centroid(group)
    R = cluster_radius(group)
    return sum(1 for a in group if math.hypot(a["x"]-cx, a["y"]-cy) > factor*R)

# ========= 绘图 =========
def draw_group(surface, group, color, size=3):
    for a in group:
        pygame.draw.circle(surface, color, (int(a["x"]), int(a["y"])), size)

def draw_velocity(surface, group, scale=10):
    for a in group:
        x,y = a["x"], a["y"]
        vx,vy = a["vx"], a["vy"]
        pygame.draw.line(surface, (0,255,0), (x,y), (x+vx*scale, y+vy*scale), 1)

def draw_plot(surface, data, rect, color=(255,255,0), fixed_range=None):
    x,y,w,h = rect
    pygame.draw.rect(surface, (30,30,30), rect)
    pygame.draw.rect(surface, (120,120,120), rect, 1)
    if len(data) < 2:
        return
    if fixed_range is None:
        minv = min(data); maxv = max(data)
        if maxv == minv: maxv = minv + 1.0
    else:
        minv, maxv = fixed_range
    L = len(data)
    for i in range(1,L):
        x1 = x + (i-1)/(L-1)*w
        y1 = y + h - (data[i-1]-minv)/(maxv-minv)*h
        x2 = x + i/(L-1)*w
        y2 = y + h - (data[i]-minv)/(maxv-minv)*h
        pygame.draw.line(surface, color, (x1,y1), (x2,y2), 2)

# ========= 实验初始化 =========
yellow = create_group(N_YELLOW)

radius_hist = deque(maxlen=300)
speed_hist = deque(maxlen=300)
outlier_hist = deque(maxlen=300)
centroid_hist = deque(maxlen=300)

paused = True
step = False
boundary_reflect = True
use_fixed_plot = True
fixed_plot_range = (0, WINDOW/2)  # 固定绘图尺度
noise_on = False

# ========= 主循环 =========
while True:
    step = False
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            pygame.quit(); raise SystemExit
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_SPACE:
                paused = not paused
            elif ev.key == pygame.K_n:
                step = True
            elif ev.key == pygame.K_b:
                boundary_reflect = not boundary_reflect
            elif ev.key == pygame.K_f:
                use_fixed_plot = not use_fixed_plot
            elif ev.key == pygame.K_m:
                noise_on = not noise_on
            elif ev.key == pygame.K_s:
                # save csv of current histories
                t = int(time.time())
                fname = f"hist_{t}.csv"
                with open(fname, "w", newline="") as cf:
                    w = csv.writer(cf)
                    w.writerow(["frame","R","mean_v","outliers"])
                    for i,(R,sv,out) in enumerate(zip(radius_hist, speed_hist, outlier_hist)):
                        w.writerow([i, R, sv, out])
                print("Saved", fname)

    if not paused or step:
        # maybe toggle noise_amp based on noise_on
        old_noise = noise_amp
        noise_amp = 0.02 if noise_on else 0.0

        rule_step(yellow, yellow, g, cutoff, alpha, noise_amp, boundary_reflect)

        R = cluster_radius(yellow)
        radius_hist.append(R)
        speed_hist.append(mean_speed(yellow))
        outlier_hist.append(outlier_count(yellow))
        centroid_hist.append(centroid(yellow))

    # 绘制
    screen.fill((0,0,0))
    draw_group(screen, yellow, (255,255,0), 3)
    draw_velocity(screen, yellow, scale=5)

    # 小窗画 R(t) 与 mean_v, outlier
    plot_rect = (10, WINDOW-120, WINDOW-20, 100)
    draw_plot(screen, list(radius_hist), plot_rect,
              color=(255,255,0),
              fixed_range=(None if not use_fixed_plot else fixed_plot_range))

    # 显示数值
    text_lines = [
        f"g={g:.3f} alpha={alpha:.3f} cutoff={cutoff} boundary={'on' if boundary_reflect else 'off'}",
        f"noise={'on' if noise_on else 'off'} fixed_plot={'on' if use_fixed_plot else 'off'}",
        f"R={radius_hist[-1]:.2f}" if radius_hist else "R=...",
        f"mean_v={speed_hist[-1]:.3f}" if speed_hist else "",
        f"outliers={outlier_hist[-1]}" if outlier_hist else ""
    ]
    for i,ln in enumerate(text_lines):
        screen.blit(font.render(ln, True, (200,200,200)), (10, 10 + i*18))

    pygame.display.flip()
    clock.tick(30)
