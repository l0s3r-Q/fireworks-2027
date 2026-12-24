#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
星火2027 • 青春跨年烟花夜
《Python程序设计》综合实践项目

在章节 6.5 烟花程序的基础上完成个性化改造：
  1. 从 config.txt 读取标题、背景图片、背景音乐、音量、字体等配置；
  2. 从 blessings.txt 读取祝福语，并在主界面显示读取数量；
  3. 空格键进入烟花秀，Esc 键或关闭窗口按钮正常退出；
  4. 5 朵不同中心、颜色、造型的烟花统一调用 draw_explosion() 绘制；
  5. 祝福语在烟花秀中自动更换，并且不会连续两次显示同一条；
  6. 交互：M 暂停/继续音乐，R 重放烟花，S 保存当前画面；
  7. 背景图片/字体/音乐缺失或音频设备不可用时，程序降级处理后继续运行。

源码运行：python main.py
打包命令：python -m PyInstaller --noconfirm --clean --onedir --windowed --name Fireworks main.py
"""

import math
import os
import random
import sys
import time
from datetime import datetime

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_VIDEO_CENTERED", "1")

import pygame


# ============================================================
# 路径模板（BASE_DIR）：源码运行取 main.py 所在目录，
# 打包成 exe 后取 exe 所在目录，资源放在 exe 旁边即可。
# ============================================================
def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_dir()


def resource_path(relative_path):
    """把配置中的相对路径转换为基于 BASE_DIR 的绝对路径。"""
    relative_path = relative_path.replace("/", os.sep).replace("\\", os.sep)
    return os.path.normpath(os.path.join(BASE_DIR, relative_path))


def log(message):
    """在无控制台的 windowed 模式下也能安全输出调试信息。"""
    try:
        if sys.stdout is not None:
            print(message, flush=True)
    except Exception:
        pass


# ============================================================
# 配置与文本读取
# ============================================================
DEFAULT_CONFIG = {
    "title": "星火2027 • 青春跨年烟花夜",
    "subtitle": "以星火为约，赴 2027 的山海",
    "window_width": "1280",
    "window_height": "800",
    "background": "assets/images/night_sky_2027.png",
    "music": "assets/music/starfire_2027.mp3",
    "volume": "0.55",
    "title_font": "assets/fonts/MaShanZheng-Regular.ttf",
    "body_font": "assets/fonts/ZCOOLXiaoWei-Regular.ttf",
    "blessing_interval": "4.0",
    "firework_speed": "1.0",
}


def read_text_file(path):
    """按常见编码依次尝试读取文本文件；文件不存在时返回 None。"""
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, "r", encoding=encoding) as handle:
                return handle.read()
        except (OSError, UnicodeDecodeError):
            continue
    return None


def load_config(filename="config.txt"):
    """读取 key = value 形式的配置文件，缺失的配置项使用内置默认值。"""
    config = dict(DEFAULT_CONFIG)
    text = read_text_file(resource_path(filename))
    if not text:
        log("[配置] 未找到 config.txt，使用内置默认配置。")
        return config

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if "=" in line:
            key, value = line.split("=", 1)
        elif "：" in line:
            key, value = line.split("：", 1)
        else:
            continue
        key = key.strip().lower()
        value = value.strip()
        if key:
            config[key] = value
    return config


def config_number(config, key, default, as_int=False):
    try:
        value = float(config.get(key, default))
        return int(value) if as_int else value
    except (TypeError, ValueError):
        return default


def load_lines(filename):
    """读取 blessings.txt：忽略空行和 # 开头的注释行，返回有效祝福语列表。"""
    text = read_text_file(resource_path(filename))
    if not text:
        log("[祝福语] 未找到 blessings.txt。")
        return []
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#"):
            lines.append(line)
    return lines


# ============================================================
# 字体与绘制辅助函数
# ============================================================
def load_font(font_path, size):
    """优先加载项目自带的中文字体，失败时回退到系统字体。"""
    if font_path and os.path.isfile(font_path):
        try:
            return pygame.font.Font(font_path, size)
        except Exception as exc:
            log("[字体] 加载失败 %s：%s" % (font_path, exc))
    return pygame.font.SysFont("microsoftyahei,simhei,simsun", size)


def fit_font(font_path, text, max_size, max_width):
    """从 max_size 开始逐级缩小字号，保证文字宽度不超过 max_width。"""
    size = max_size
    while size > 20:
        font = load_font(font_path, size)
        if font.size(text)[0] <= max_width:
            return font
        size -= 2
    return load_font(font_path, 20)


def draw_text(surface, text, font, color, position, anchor="center",
              shadow=True, alpha=255, shadow_offset=(2, 3)):
    """带描边阴影的文字绘制，alpha 用于淡入淡出。"""
    text_surface = font.render(text, True, color)
    if alpha < 255:
        text_surface.set_alpha(max(0, min(255, alpha)))
    rect = text_surface.get_rect(**{anchor: (int(position[0]), int(position[1]))})

    if shadow:
        shadow_surface = font.render(text, True, (0, 0, 0))
        shadow_surface.set_alpha(max(0, min(255, int(alpha * 0.72))))
        shadow_rect = shadow_surface.get_rect(
            **{anchor: (int(position[0] + shadow_offset[0]), int(position[1] + shadow_offset[1]))}
        )
        surface.blit(shadow_surface, shadow_rect)
    surface.blit(text_surface, rect)
    return rect


def draw_panel(surface, rect, fill=(8, 12, 38, 145), radius=18, border=None):
    """绘制半透明圆角面板。"""
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=radius)
    if border is not None:
        pygame.draw.rect(panel, border, panel.get_rect(), width=2, border_radius=radius)
    surface.blit(panel, rect.topleft)


def make_fallback_background(width, height):
    """背景图片缺失时的星空渐变兜底，保证程序仍能正常启动。"""
    surface = pygame.Surface((width, height)).convert()
    top = (6, 10, 34)
    bottom = (46, 28, 92)
    for y in range(height):
        t = y / max(1, height - 1)
        color = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.line(surface, color, (0, y), (width, y))
    return surface


# ============================================================
# 烟花粒子与爆炸绘制
# ============================================================
class Particle:
    """单个烟花粒子。"""

    __slots__ = ("x", "y", "vx", "vy", "age", "life", "size", "color", "twinkle", "phase")

    def __init__(self, x, y, vx, vy, life, size, color):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.age = 0.0
        self.life = life
        self.size = size
        self.color = color
        self.twinkle = random.uniform(22.0, 40.0)
        self.phase = random.uniform(0.0, math.tau)


class Firework:
    """一朵烟花：保存自己的中心位置、配色、造型和粒子运动状态。"""

    def __init__(self, name, center, colors, count, speed_range, life,
                 size, gravity, drag, delay, shape):
        self.name = name
        self.center = center
        self.colors = colors
        self.count = count
        self.speed_range = speed_range
        self.life = life
        self.size = size
        self.gravity = gravity
        self.drag = drag
        self.delay = delay
        self.shape = shape
        self.elapsed = -delay
        self.started = False
        self.finished = False
        self.particles = []

    def _spawn_particles(self):
        """爆炸瞬间生成粒子：不同造型对应不同的角度/速度分布。"""
        cx, cy = self.center
        v_min, v_max = self.speed_range
        spin = random.uniform(0.0, math.tau)
        for index in range(self.count):
            if self.shape == "ring":
                # 星环造型：外圈 + 内圈两层，角度均匀分布，围成椭圆光环
                angle = spin + index * math.tau / self.count + random.uniform(-0.03, 0.03)
                if index % 3 == 0:
                    speed = random.uniform(v_min, v_max) * 0.58
                else:
                    speed = random.uniform(v_min, v_max)
            elif self.shape == "double":
                # 双层牡丹：约三分之一的粒子组成内层小花
                angle = random.uniform(0.0, math.tau)
                speed = random.uniform(v_min, v_max) * (0.55 if index % 3 == 0 else 1.0)
            else:
                # 球状菊花 / 垂柳：角度均匀铺开，速度形成饱满的球壳
                angle = random.uniform(0.0, math.tau)
                speed = random.uniform(v_min, v_max)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            if self.shape == "ring":
                vy *= 0.76
            particle_life = self.life * random.uniform(0.84, 1.0)
            particle_size = self.size * random.uniform(0.78, 1.25)
            color = random.choice(self.colors)
            self.particles.append(
                Particle(cx, cy, vx, vy, particle_life, particle_size, color)
            )

    def update(self, dt, speed_scale=1.0):
        """更新粒子运动：空气阻力 + 重力 + 生命周期。"""
        step = dt * speed_scale
        self.elapsed += step
        if self.elapsed < 0.0:
            return
        if not self.started:
            self.started = True
            self._spawn_particles()

        damping = math.exp(-self.drag * step)
        alive = False
        for particle in self.particles:
            if particle.age >= particle.life:
                continue
            particle.age += step
            if particle.age >= particle.life:
                continue
            particle.vx *= damping
            particle.vy = particle.vy * damping + self.gravity * step
            particle.x += particle.vx * step
            particle.y += particle.vy * step
            alive = True
        self.finished = not alive


def draw_explosion(surface, firework):
    """绘制一朵烟花的爆炸效果（全程序唯一的粒子绘制循环）。

    每一朵烟花（金菊、绯樱、青澜、紫环、翠羽）都通过调用本函数完成绘制，
    主循环中没有复制任何一份粒子绘制循环。
    """
    if not firework.started:
        return

    # 爆炸瞬间的中心闪光
    if 0.0 <= firework.elapsed < 0.22:
        k = 1.0 - firework.elapsed / 0.22
        cx, cy = firework.center
        radius = max(2, int(40 * k))
        pygame.draw.circle(surface, (int(120 * k), int(112 * k), int(88 * k)), (cx, cy), radius)
        pygame.draw.circle(surface, (int(232 * k), int(220 * k), int(186 * k)), (cx, cy), max(2, radius // 2))

    for particle in firework.particles:
        if particle.age >= particle.life:
            continue
        t = particle.age / particle.life
        fade = (1.0 - t) ** 1.2
        twinkle = 0.78 + 0.22 * math.sin(particle.age * particle.twinkle + particle.phase)
        k = fade * twinkle
        if k <= 0.02:
            continue

        cr = int(particle.color[0] * k)
        cg = int(particle.color[1] * k)
        cb = int(particle.color[2] * k)
        x = int(particle.x)
        y = int(particle.y)
        radius = max(1, int(round(particle.size * (0.55 + 0.45 * fade))))

        # 拖尾：沿速度反方向画一段渐隐线，叠加层上形成流星般的轨迹
        trail_x = int(particle.x - particle.vx * 0.07)
        trail_y = int(particle.y - particle.vy * 0.07)
        pygame.draw.line(surface, (cr // 2, cg // 2, cb // 2), (x, y), (trail_x, trail_y), max(1, radius // 2))
        # 外层光晕 + 粒子本体 + 亮核
        pygame.draw.circle(surface, (cr // 2, cg // 2, cb // 2), (x, y), radius + 2)
        pygame.draw.circle(surface, (cr, cg, cb), (x, y), radius)
        if radius >= 2:
            core = (min(255, cr + 70), min(255, cg + 70), min(255, cb + 55))
            pygame.draw.circle(surface, core, (x, y), max(1, radius // 2))


def create_fireworks(width, height):
    """创建一轮 5 朵烟花：在原有 3 朵的基础上新增 2 朵。

    每朵烟花的中心位置、配色、粒子数量、扩散速度、粒子大小和造型都不相同：
      金菊（金色球状）、绯樱（粉色双层）、青澜（青蓝垂柳）、
      紫环（紫色星环，新增）、翠羽（翠绿球状，新增）。
    """
    specs = [
        # 名称, (中心 x, y), 颜色表, 粒子数, 速度范围, 生命(秒), 粒子大小, 重力, 阻力, 延迟(秒), 造型
        ("金菊", (0.305, 0.360), [(255, 214, 130), (255, 180, 80), (255, 242, 190)],
         172, (130, 330), 2.40, 3.1, 62, 1.00, 0.00, "sphere"),
        ("绯樱", (0.705, 0.330), [(255, 138, 190), (255, 92, 150), (255, 214, 232)],
         186, (115, 310), 2.60, 3.1, 52, 1.05, 0.50, "double"),
        ("青澜", (0.205, 0.540), [(118, 222, 255), (70, 172, 255), (198, 242, 255)],
         150, (100, 265), 3.10, 2.8, 92, 1.25, 1.00, "sphere"),
        ("紫环", (0.515, 0.300), [(196, 142, 255), (146, 96, 255), (230, 206, 255)],
         150, (195, 222), 2.50, 2.9, 42, 0.98, 1.50, "ring"),
        ("翠羽", (0.800, 0.560), [(126, 255, 178), (66, 222, 136), (214, 255, 226)],
         162, (115, 295), 2.60, 2.8, 58, 1.08, 2.00, "sphere"),
    ]

    fireworks = []
    for (name, (rx, ry), colors, count, speed_range, life,
         size, gravity, drag, delay, shape) in specs:
        center = (int(rx * width), int(ry * height))
        fireworks.append(
            Firework(name, center, colors, count, speed_range, life, size, gravity, drag, delay, shape)
        )
    return fireworks


class FireworksShow:
    """管理烟花的轮次发射、前后交叠与自动重放。"""

    def __init__(self, width, height, speed_scale=1.0):
        self.width = width
        self.height = height
        self.speed_scale = max(0.3, speed_scale)
        self.fireworks = []
        self.round_interval = 3.4   # 每 3.4 秒开启一轮，各轮前后交叠，画面持续有烟花
        self.round_timer = 0.0
        self.start_new_round()

    def start_new_round(self):
        self.fireworks.extend(create_fireworks(self.width, self.height))
        self.round_timer = 0.0

    def reset(self):
        """重新开始烟花秀：清空当前烟花并立即开启新一轮。"""
        self.fireworks = []
        self.start_new_round()

    def update(self, dt):
        self.round_timer += dt
        if self.round_timer >= self.round_interval:
            self.start_new_round()
        for firework in self.fireworks:
            firework.update(dt, self.speed_scale)
        # 及时清理已经结束的烟花，列表不会无限增长
        self.fireworks = [firework for firework in self.fireworks if not firework.finished]

    def draw(self, fx_layer):
        """逐朵调用 draw_explosion()，把所有烟花绘制到叠加发光层。"""
        for firework in self.fireworks:
            draw_explosion(fx_layer, firework)


# ============================================================
# 祝福语管理
# ============================================================
class BlessingManager:
    """管理祝福语的自动切换、淡入淡出，并避免连续两条重复。"""

    def __init__(self, blessings, interval):
        self.blessings = list(blessings) or ["新年快乐，万事顺意！"]
        self.interval = max(1.0, interval)
        self.index = 0
        self.timer = 0.0

    @property
    def count(self):
        return len(self.blessings)

    @property
    def current(self):
        return self.blessings[self.index]

    def reset(self, advance=False):
        self.timer = 0.0
        if advance:
            self.next()

    def next(self):
        if len(self.blessings) <= 1:
            self.index = 0
            return
        current = self.blessings[self.index]
        pool = [i for i, text in enumerate(self.blessings) if text != current]
        if pool:
            self.index = random.choice(pool)

    def update(self, dt):
        if len(self.blessings) <= 1:
            return
        self.timer += dt
        if self.timer >= self.interval:
            self.timer -= self.interval
            self.next()

    def alpha(self):
        """返回 0~1 的淡入淡出系数。"""
        fade = min(0.55, self.interval * 0.25)
        if self.timer < fade:
            return self.timer / fade
        if self.timer > self.interval - fade:
            return max(0.0, (self.interval - self.timer) / fade)
        return 1.0


# ============================================================
# 背景音乐管理（音频不可用时自动降级为静音）
# ============================================================
class AudioManager:
    def __init__(self, music_path, volume):
        self.ok = False
        self.paused = False
        self.volume = max(0.0, min(1.0, volume))

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            if not os.path.isfile(music_path):
                raise FileNotFoundError("未找到音乐文件：%s" % music_path)
            pygame.mixer.music.load(music_path)
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.play(-1)
            self.ok = True
            log("[音频] 背景音乐已开始循环播放，音量 %.2f" % self.volume)
        except Exception as exc:
            self.ok = False
            log("[音频] 背景音乐不可用，程序将在静音模式下继续运行：%s" % exc)

    def toggle(self):
        """暂停 / 继续背景音乐；音频不可用时返回 False。"""
        if not self.ok:
            return False
        try:
            if self.paused:
                pygame.mixer.music.unpause()
                self.paused = False
            else:
                pygame.mixer.music.pause()
                self.paused = True
            return True
        except Exception as exc:
            log("[音频] 暂停/继续失败：%s" % exc)
            self.ok = False
            return False

    @property
    def state_text(self):
        if not self.ok:
            return "静音模式"
        return "已暂停" if self.paused else "播放中"

    def stop(self):
        if self.ok:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass


# ============================================================
# 主程序
# ============================================================
def main():
    config = load_config()

    title = config.get("title") or DEFAULT_CONFIG["title"]
    subtitle = config.get("subtitle", "")
    width = max(800, config_number(config, "window_width", 1280, as_int=True))
    height = max(500, config_number(config, "window_height", 800, as_int=True))
    volume = config_number(config, "volume", 0.55)
    blessing_interval = config_number(config, "blessing_interval", 4.0)
    firework_speed = config_number(config, "firework_speed", 1.0)

    # 初始化（先设置 mixer 参数，再统一初始化）
    try:
        pygame.mixer.pre_init(44100, -16, 2, 512)
    except Exception:
        pass
    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption(title)
    clock = pygame.time.Clock()

    # ---------- 背景图片 ----------
    background_path = resource_path(config.get("background", ""))
    try:
        background = pygame.image.load(background_path).convert()
        if background.get_size() != (width, height):
            background = pygame.transform.smoothscale(background, (width, height))
    except Exception as exc:
        log("[背景] 背景图片加载失败，使用渐变背景兜底：%s" % exc)
        background = make_fallback_background(width, height)

    # ---------- 字体 ----------
    title_font_path = resource_path(config.get("title_font", ""))
    body_font_path = resource_path(config.get("body_font", ""))

    menu_title_font = fit_font(title_font_path, title, 96, width - 140)
    tag_font = load_font(body_font_path, 22)
    subtitle_font = fit_font(body_font_path, subtitle, 38, width - 220) if subtitle else None
    count_font = load_font(body_font_path, 38)
    status_font = load_font(body_font_path, 25)
    prompt_text = "按 空格键 进入烟花秀"
    prompt_font = fit_font(body_font_path, prompt_text, 42, width - 340)
    hint_font = load_font(body_font_path, 21)
    footer_font = load_font(body_font_path, 18)

    show_title_font = fit_font(title_font_path, title, 56, width - 380)
    show_hint_font = load_font(body_font_path, 19)
    show_status_font = load_font(body_font_path, 21)
    blessing_meta_font = load_font(body_font_path, 20)
    toast_font = load_font(body_font_path, 23)

    # ---------- 祝福语 ----------
    blessings = load_lines("blessings.txt")
    blessing_manager = BlessingManager(blessings, blessing_interval)
    blessing_count = len(blessings)
    blessing_fonts = {
        text: fit_font(body_font_path, text, 50, width - 160)
        for text in blessing_manager.blessings
    }

    # ---------- 音乐 ----------
    audio = AudioManager(resource_path(config.get("music", "")), volume)

    # ---------- 烟花 ----------
    show = FireworksShow(width, height, firework_speed)
    fx_layer = pygame.Surface((width, height)).convert()
    bloom_small = pygame.Surface((max(1, width // 4), max(1, height // 4))).convert()
    bloom_layer = pygame.Surface((width, height)).convert()

    # 底部渐暗遮罩：让提示文字与祝福语在亮色楼群上依然清晰
    shade_layer = pygame.Surface((width, height), pygame.SRCALPHA)
    shade_start = int(height * 0.66)
    for y in range(shade_start, height):
        t = (y - shade_start) / max(1, height - shade_start - 1)
        alpha = int(205 * (t ** 1.25))
        pygame.draw.line(shade_layer, (3, 5, 18, alpha), (0, y), (width, y))

    state = "menu"
    running = True
    toast_text = ""
    toast_time = 0.0
    started_at = time.perf_counter()

    def show_toast(text, seconds=2.4):
        nonlocal toast_text, toast_time
        toast_text = text
        toast_time = seconds

    def save_screenshot():
        folder = os.path.join(BASE_DIR, "screenshots")
        try:
            os.makedirs(folder, exist_ok=True)
            filename = "fireworks_%s.png" % datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = os.path.join(folder, filename)
            pygame.image.save(screen, save_path)
            show_toast("画面已保存：screenshots/" + filename)
            log("[截图] %s" % save_path)
        except Exception as exc:
            show_toast("保存画面失败：%s" % exc)

    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        elapsed_total = time.perf_counter() - started_at

        # ---------------- 事件处理 ----------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    if state == "menu":
                        state = "show"
                        show.reset()
                        blessing_manager.reset()
                elif event.key == pygame.K_m:
                    if audio.toggle():
                        show_toast("背景音乐已暂停" if audio.paused else "背景音乐继续播放")
                    else:
                        show_toast("音频设备不可用，当前为静音模式")
                elif event.key == pygame.K_r:
                    if state == "show":
                        show.reset()
                        blessing_manager.reset(advance=True)
                        show_toast("烟花秀已重新开始")
                elif event.key == pygame.K_s:
                    save_screenshot()
        if not running:
            break

        # ---------------- 逻辑更新 ----------------
        if state == "show":
            show.update(dt)
            blessing_manager.update(dt)
        if toast_time > 0.0:
            toast_time = max(0.0, toast_time - dt)

        # ---------------- 绘制 ----------------
        screen.blit(background, (0, 0))
        screen.blit(shade_layer, (0, 0))

        if state == "menu":
            # 顶部小标
            draw_text(
                screen,
                "2 0 2 7   •   N E W   Y E A R   F I R E W O R K S",
                tag_font,
                (255, 214, 140),
                (width // 2, 140),
                shadow_offset=(1, 2),
            )
            # 主标题与主题标语
            draw_text(screen, title, menu_title_font, (255, 236, 196), (width // 2, 240))
            if subtitle_font is not None:
                draw_text(screen, subtitle, subtitle_font, (255, 224, 176), (width // 2, 338))

            # 信息卡片：祝福语读取数量 + 背景音乐状态
            card = pygame.Rect(width // 2 - 335, 388, 670, 150)
            draw_panel(screen, card, fill=(8, 12, 38, 150), radius=20, border=(255, 214, 140, 70))
            draw_text(
                screen,
                "祝福语读取数量：%d 条" % blessing_count,
                count_font,
                (255, 246, 222),
                (width // 2, 434),
            )
            if audio.ok:
                music_line = "背景音乐：已就绪（音量 %d%%）" % int(round(volume * 100))
                music_color = (176, 224, 255)
            else:
                music_line = "背景音乐：不可用，已切换为静音模式"
                music_color = (255, 188, 150)
            draw_text(screen, music_line, status_font, music_color, (width // 2, 494), shadow=False)

            # 进入提示（呼吸闪烁）
            pulse = 0.5 + 0.5 * math.sin(elapsed_total * 2.6)
            prompt_alpha = int(160 + 95 * pulse)
            prompt_width = prompt_font.size(prompt_text)[0] + 96
            pill = pygame.Rect(width // 2 - prompt_width // 2, 560, prompt_width, 78)
            draw_panel(
                screen,
                pill,
                fill=(255, 208, 120, 20 + int(16 * pulse)),
                radius=39,
                border=(255, 218, 150, 95 + int(95 * pulse)),
            )
            draw_text(
                screen,
                prompt_text,
                prompt_font,
                (255, 250, 232),
                (width // 2, 599),
                alpha=prompt_alpha,
            )

            # 交互提示与页脚
            draw_text(
                screen,
                "M 暂停 / 继续音乐   •   R 重放烟花   •   S 保存画面   •   ESC 退出",
                hint_font,
                (220, 228, 250),
                (width // 2, 714),
                shadow_offset=(1, 2),
            )
            draw_text(
                screen,
                "《Python程序设计》综合实践   •   星火2027",
                footer_font,
                (176, 188, 228),
                (width // 2, 758),
                shadow_offset=(1, 2),
            )

        else:
            # 烟花发光层：每朵烟花统一调用 draw_explosion()，再用缩小放大做柔光叠加
            fx_layer.fill((0, 0, 0))
            show.draw(fx_layer)
            pygame.transform.smoothscale(fx_layer, bloom_small.get_size(), bloom_small)
            pygame.transform.smoothscale(bloom_small, (width, height), bloom_layer)
            screen.blit(fx_layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            screen.blit(bloom_layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

            # 顶部标题
            draw_text(screen, title, show_title_font, (255, 238, 200), (width // 2, 56))

            # 左上角音乐状态、右上角操作提示
            if audio.ok:
                music_color = (255, 220, 160) if audio.paused else (180, 225, 255)
                music_state = "背景音乐：" + audio.state_text
            else:
                music_color = (180, 186, 210)
                music_state = "背景音乐：静音模式"
            draw_text(
                screen, music_state, show_status_font, music_color,
                (32, 26), anchor="topleft", shadow_offset=(1, 2),
            )
            draw_text(
                screen,
                "M 音乐   •   R 重放   •   S 截图   •   ESC 退出",
                show_hint_font,
                (184, 194, 230),
                (width - 32, 28),
                anchor="topright",
                shadow_offset=(1, 2),
            )

            # 祝福语（自动更换 + 淡入淡出）
            fade_alpha = blessing_manager.alpha()
            alpha = int(255 * fade_alpha)
            if alpha > 4:
                text = blessing_manager.current
                text_font = blessing_fonts.get(text) or fit_font(body_font_path, text, 50, width - 160)
                draw_text(
                    screen, text, text_font, (255, 246, 218),
                    (width // 2, 676), alpha=alpha, shadow_offset=(2, 3),
                )
                meta = "第 %d / %d 条   •   每 %g 秒自动更换" % (
                    blessing_manager.index + 1, blessing_manager.count, blessing_manager.interval,
                )
                draw_text(
                    screen, meta, blessing_meta_font, (206, 200, 236),
                    (width // 2, 740), alpha=int(220 * fade_alpha), shadow=False,
                )

        # 提示条（保存画面、重放、音乐状态等）
        if toast_time > 0.0 and toast_text:
            alpha = int(255 * min(1.0, toast_time / 0.35))
            toast_width = toast_font.size(toast_text)[0] + 56
            toast_rect = pygame.Rect(width // 2 - toast_width // 2, 104, toast_width, 48)
            draw_panel(
                screen,
                toast_rect,
                fill=(8, 12, 38, min(190, alpha)),
                radius=24,
                border=(255, 214, 140, min(120, alpha)),
            )
            draw_text(
                screen, toast_text, toast_font, (255, 244, 220),
                (width // 2, 128), alpha=alpha, shadow=False,
            )

        pygame.display.flip()

    audio.stop()
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
