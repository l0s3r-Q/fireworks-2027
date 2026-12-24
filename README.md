# 星火2027 • 青春跨年烟花夜

《Python程序设计》综合实践项目 —— 基于 **Pygame** 的跨年烟花秀程序。
以「星火 2027 • 青春跨年」为主题，搭配原创星空城市背景、原创合成配乐与 10 条青春祝福语，
所有烟花粒子统一由 `draw_explosion()` 绘制，并完成了个性化改造、交互功能与 Windows 目录版打包。

![主界面](docs/screenshots/menu.png)
![烟花秀](docs/screenshots/show.png)

## 功能特性

**基本功能**

- 启动显示 1280×800 主界面与窗口标题（标题、背景、音乐、音量等均从 `config.txt` 读取）
- 从 `blessings.txt` 读取祝福语，主界面显示读取数量（10 条）
- 空格键进入烟花秀；Esc 键或关闭窗口按钮正常退出
- 每轮 5 朵不同位置、颜色、造型的烟花（金菊、绯樱、青澜、紫环、翠羽），全部调用 `draw_explosion()`
- 祝福语自动更换（每 4 秒，淡入淡出，且不会连续两次显示同一条）
- 背景音乐循环播放；音频设备不可用或音乐加载失败时自动降级为静音，程序继续运行
- 背景图、字体、音乐均使用 `BASE_DIR` 相对路径解析，移动文件夹后仍然有效

**个性化改造**

| 项目 | 内容 |
| --- | --- |
| 主题与祝福语 | 标题「星火2027 • 青春跨年烟花夜」，10 条祝福语（第 1~4 条原创） |
| 烟花外观 | 5 朵烟花独立配色、粒子数、扩散速度、重力/阻力、造型（球状 / 双层 / 垂柳 / 星环） |
| 增加烟花 | 在 3 朵基础上新增「紫环」「翠羽」，共 5 朵，统一调用 `draw_explosion()` |
| 背景与音乐 | 原创星空城市背景 `night_sky_2027.png` + 原创配乐 `starfire_2027.mp3` |
| 文字与节奏 | 标题字体/位置、祝福语字号/颜色/停留时间、烟花速度均可配置；多轮烟花交叠播放 |
| 交互 | `M` 暂停/继续音乐 · `R` 重放烟花 · `S` 保存画面到 `screenshots/` |

## 操作说明

| 按键 | 功能 |
| --- | --- |
| `Space` | 从主界面进入烟花秀 |
| `M` | 暂停 / 继续背景音乐 |
| `R` | 重新开始烟花秀（仅烟花秀界面） |
| `S` | 保存当前画面到 `screenshots/` |
| `Esc` / 关闭按钮 | 正常退出程序 |

## 运行方式

**源码运行**

```bash
pip install pygame
python main.py
```

**可执行文件**

下载 [Releases](https://github.com/l0s3r-Q/fireworks-2027/releases/latest) 中的
`202404020524_ChenYujian_Fireworks_project.zip`（课程提交完整压缩包，解压后目录为
`202404020524_陈宇健_烟花项目/`），双击其中 `fireworks/Fireworks.exe` 即可运行
（无需安装 Python；`config.txt`、`blessings.txt`、`assets/` 需与 exe 保持同目录）。
本地提交压缩包也按要求命名为 `202404020524_陈宇健_烟花项目.zip`。

## 项目结构

```text
fireworks-2027/
├── main.py                 # 主程序（配置、烟花、祝福语、音乐、交互）
├── config.txt              # 标题 / 背景 / 音乐 / 音量 / 字体 / 节奏配置
├── blessings.txt           # 祝福语（10 条，第 1~4 条原创）
├── 项目说明.txt             # 课程提交用项目说明
├── assets/
│   ├── fonts/              # Ma Shan Zheng、ZCOOL XiaoWei（SIL OFL 1.1）
│   ├── images/             # night_sky_2027.png（原创背景）、fireworks.ico
│   └── music/              # starfire_2027.mp3（原创配乐）
└── docs/screenshots/       # README 预览图
```

## 配置说明

`config.txt` 为 `key = value` 格式，`#` 开头为注释，相对路径以 `BASE_DIR` 为基准：

| 键 | 说明 | 默认值 |
| --- | --- | --- |
| `title` | 作品标题（窗口标题 + 主界面标题） | `星火2027 • 青春跨年烟花夜` |
| `subtitle` | 主界面主题标语 | `以星火为约，赴 2027 的山海` |
| `window_width` / `window_height` | 窗口尺寸 | `1280` / `800` |
| `background` | 背景图片相对路径 | `assets/images/night_sky_2027.png` |
| `music` | 背景音乐相对路径（mp3 / ogg / wav） | `assets/music/starfire_2027.mp3` |
| `volume` | 背景音乐音量（0.0 ~ 1.0） | `0.55` |
| `title_font` / `body_font` | 标题字体 / 正文字体 | `assets/fonts/...ttf` |
| `blessing_interval` | 祝福语自动更换间隔（秒） | `4.0` |
| `firework_speed` | 烟花动画速度倍率 | `1.0` |

## 打包 exe

```bash
python -m PyInstaller --noconfirm --clean --onedir --windowed --name Fireworks --icon assets/images/fireworks.ico main.py
copy config.txt blessings.txt dist\Fireworks\
xcopy /E /I assets dist\Fireworks\assets
```

`FireworksShow` / `AudioManager` 等逻辑在源码与 exe 中完全一致；`BASE_DIR` 在打包后取
`sys.executable` 所在目录，因此移动整个 `fireworks` 文件夹后仍可找到配置与素材。

## 运行视频

[Releases](https://github.com/l0s3r-Q/fireworks-2027/releases/latest) 中附带约 60 秒运行视频
`202404020524_ChenYujian_Fireworks_demo.mp4`（1600×1036，含系统声音），依次展示：主界面与窗口标题 →
祝福语读取数量 → 空格进入烟花秀 → 多朵烟花与个性化效果 → 中文祝福语自动更换 → M/R/S 交互 → Esc 正常退出。

## 素材与许可

- 背景图 `night_sky_2027.png`：原创，使用 Python（Pillow）绘制
- 配乐 `starfire_2027.mp3`：原创，使用 Python（numpy）合成
- 字体：Ma Shan Zheng、ZCOOL XiaoWei，均采用 SIL Open Font License 1.1（见 `assets/fonts/OFL-*.txt`）

## 作者

陈宇健（GitHub: [@l0s3r-Q](https://github.com/l0s3r-Q)） · 学号 202404020524 · 《Python程序设计》综合实践
