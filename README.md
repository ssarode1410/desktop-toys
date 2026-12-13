<div align="center">

<div align="center">

# Desktop Toys

**A 60 FPS cross-platform suite of 10 interactive desktop sandboxes for Windows 11 and Linux Mint.**

[![Latest Release](https://img.shields.io/github/v/release/ssarode1410/desktop-toys?style=flat-square&color=8fa89b)](https://github.com/ssarode1410/desktop-toys/releases/latest)
[![Platform](https://img.shields.io/badge/platform-Windows%2011%20%7C%20Linux%20Mint-6b8e9b?style=flat-square)](https://github.com/ssarode1410/desktop-toys/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-c9a86a?style=flat-square)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-a08fb2?style=flat-square)](LICENSE)

[itch.io](https://sshantanuss.itch.io/desktop-toys) • [Download Portables](https://github.com/ssarode1410/desktop-toys/releases/latest) • [Included Toys](#included-toys) • [Controls](#global-controls) • [Run from Source](#run-from-source)

</div>

---

## Overview

**Desktop Toys** captures a live snapshot of your desktop and turns it into a responsive, borderless 60 FPS playground. Every visual effect, custom cursor, sticker, and sound effect is generated procedurally in Python—meaning **zero external asset files** and a clean, self-contained portable build for both Windows and Linux.

### Key Features

- **10 Distinct Sandboxes:** Switch instantly between classic destruction, falling-sand chemistry, ragdoll physics, desktop pets, glitch shaders, ant swarms, wrecking balls, ambient rain, fireworks, and real-time fluid paint.
- **Calm Pastel Frosted-Glass UI:** Pre-blurred desktop launcher with a soft twilight-aurora wash, drifting pastel bokeh motes, 2-column card grid, lazy-loaded toy modules, and a unified top-left pill HUD.
- **Procedural Audio & Graphics:** Synthesized in-memory SFX (gunfire, glass cracks, rain ambience, thunder, sheep *baas*, explosions, firework whistles, fluid swoosh) with graceful fallback if audio is unavailable.
- **Multi-Monitor Spanning:** Spans across your full virtual desktop by default, with a `--primary` flag to limit capture to your main monitor.
- **Instant Snapshots (`F12`):** Save clean PNG screenshots of your creations straight to `Pictures/DesktopToys` (or `Desktop/DesktopToys`).

---

## Preview

<!-- Drag and drop 2–3 F12 screenshots here in GitHub's editor -->
> *Tip: Press `F12` inside any toy to capture a clean PNG and drop your favorites right here.*

---

## Download & Play (No Python Required)

Download the latest standalone binary from **[itch.io](https://sshantanuss.itch.io/desktop-toys)** or the GitHub **[Releases](https://github.com/ssarode1410/desktop-toys/releases/latest)** page:

### Windows 11
1. Download `DesktopToys-Windows.exe`.
2. Double-click to launch.
   > *Windows SmartScreen usually flags unsigned indie executables. Click **More info → Run anyway** to launch.*

### Linux Mint (X11)
1. Download `DesktopToys-Linux`.
2. Make it executable:
   ```bash
   chmod +x DesktopToys-Linux
   ./DesktopToys-Linux
   ```
   *(Or right-click the file → **Properties → Permissions → Allow executing file as program**, then double-click.)*

### Launch Options
```bash
# Span all connected monitors (default)
./DesktopToys-Linux

# Capture primary monitor only (recommended for mixed-DPI multi-monitor setups)
./DesktopToys-Linux --primary
```

---

## Included Toys

### 1. Desktop Destroyer
Classic desktop demolition with 10 weapons, custom scaled cursors, procedural SFX, and screen shake.
- **Tools (`1`–`0` / Scroll):** `1` Hammer, `2` Machine Gun, `3` Flamethrower, `4` Chainsaw, `5` Paintball, `6` Termites, `7` Washer, `8` Stamps & Stickers, `9` Laser Beam, `0` Time Bomb
- **Extras:** `Right-Click` / `Q` / `E` cycles through 6 stickers when Stamps (`8`) is active.

### 2. Desktop Sand
Vectorized NumPy cellular automata with `2px` textured grains, 3D surface shading, additive fire/lava glow, and automatic desktop-ledge detection.
- **Elements (`1`–`8`):** `1` Sand, `2` Water, `3` Oil, `4` Gunpowder, `5` Fire, `6` Wood, `7` Lava, `8` Eraser
- **Reactions:** Sand + Water → Wet Sand; Lava + Water → Stone + Steam; Wood + Heat → Glowing Embers → Ash; Gunpowder + Heat → Explosive sparks.
- **Extras:** `Scroll` / `[` `]` brush size • `E` toggle desktop ledges • `C` show ledges • `G` toggle fire/lava glow.

### 3. Desktop Ragdoll
Verlet-physics stickmen that collide with each other, bounce off open window bars and the taskbar, and react to impacts.
- **Tools (`1`–`5` / Scroll):** `1` Grab & Pin, `2` Cannon, `3` Black Hole, `4` Trampoline, `5` Spawn Ragdoll
- **Extras:** `Right-Click` pins/unpins joints (Tool 1) or removes trampolines/ragdolls • `E` toggle ledges • `C` show ledges • `G` toggle Zero-Gravity • `P` unpin all.

### 4. Desktop Sheep
An autonomous herd of fluffy desktop pets that walk, hop, nap, chase clover snacks, and react when picked up or petted.
- **Tools (`1`–`4` / Scroll):** `1` Hand (Grab/Fling), `2` Drop Clover, `3` Spawn Sheep, `4` UFO Tractor Beam
- **Extras:** `Right-Click` pets a sheep (Tool 1).

### 5. Desktop Glitch & Melt
Real-time local pixel-warping brushes and falling desktop tiles.
- **Tools (`1`–`5` / Scroll):** `1` Melt Brush, `2` Vortex Swirl, `3` RGB Glitch, `4` Tile Shatter, `5` Matrix Rain
- **Extras:** `Right-Click` reverses vortex direction (Tool 2) • `[` `]` brush size • `SPACE` toggles full-screen Matrix rain.

### 6. Desktop Ant Colony
Swarm simulation with evaporating pheromone trails so foraging ants organically form highways around your walls.
- **Tools (`1`–`4` / Scroll):** `1` Drop Crumbs, `2` Draw Wall, `3` Swat / Scatter, `4` Spawn Ants
- **Extras:** `Right-Click` erases walls (Tool 2) • `P` toggles glowing pheromone-trail vision.

### 7. Desktop Wrecking Ball
A Verlet-physics steel chain and heavy iron ball that smashes loose `36×36` chunks out of your desktop.
- **Tools (`1`–`4` / Scroll):** `1` Wrecking Ball, `2` Cannon, `3` Place Fan (click & drag to aim), `4` Demolition Blast
- **Extras:** `Right-Click` removes the nearest fan (Tool 3).

### 8. Desktop Rain & Ripples
Calm ambient rain that splashes off your taskbar and open windows, paired with soft rain audio and distant thunder.
- **Tools (`1`–`3`):** `1` Water Ripples, `2` Umbrella Dome, `3` Lightning
- **Extras:** `Scroll` / `[` `]` rain intensity • `W` cycle wind • `D` cycle mood (Dusk / Night / Clear) • `E` toggle ledges • `C` show ledges.

### 9. Desktop Fireworks
Whistling shells, gravity spark trails, placeable ground fountains, and grand finales over a dimmable night sky.
- **Tools ('1'–'5' / Scroll):** 1 Peony Burst, 2 Golden Willow, 3 Double Ring, 4 Crackle Strobe, 5 Place Fountain
- **Extras:** Right-Click removes the nearest fountain (Tool 5) • SPACE triggers a grand finale • A toggles Auto-Show • D cycles sky dim (Night / Dusk / Clear).

### 10. Desktop Fluid Paint
Real-time 60 FPS Navier-Stokes neon smoke and swirling paint simulation in pure NumPy.
- **Tools ('1'–'3')**: 1 Neon Smoke, 2 Swirl Push, 3 Vortex Emitter
- **Extras:** Right-Click removes the nearest emitter (Tool 3) • Scroll / [ ] brush size • P cycles palette (Aurora / Sunset / Cyber / Pastel) • G toggles Glow / Paint blend • D cycles backdrop dim (Dark / Soft / Clear).

---

## Global Controls

| Key | Action |
| :--- | :--- |
| **`1`–`8`** or **Click** | Launch a toy from the menu |
| **`TAB`** or **`ESC`** | Return to the launcher from inside any toy (`ESC` on the launcher exits) |
| **`F12`** | Save a PNG snapshot to `Pictures/DesktopToys` |
| **`R`** | Reset the current toy |
| **`M`** | Mute / unmute procedural sound effects |
| **`H`** | Hide / show the top-left HUD bar |

---

## Run from Source

Requires **Python 3.10+**.

```bash
git clone [https://github.com/ssarode1410/desktop-toys.git](https://github.com/ssarode1410/desktop-toys.git)
cd desktop-toys
python3 -m venv .venv
```

Activate the virtual environment and install dependencies:

**Linux Mint / macOS**
```bash
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

**Windows 11 (PowerShell)**
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

---

## Project Structure

```text
desktop-toys/
├── main.py                  # 60 FPS loop, frosted-glass launcher, F12 snapshots
├── core.py                  # DPI awareness, multi-monitor capture, HUD & audio helpers
├── requirements.txt         # pygame-ce, mss, numpy
├── toys/
│   ├── __init__.py          # Static toy registry (PyInstaller-friendly)
│   ├── destroyer.py         # 1. Desktop Destroyer
│   ├── sand.py              # 2. Desktop Sand
│   ├── ragdoll.py           # 3. Desktop Ragdoll
│   ├── sheep.py             # 4. Desktop Sheep
│   ├── glitch.py            # 5. Desktop Glitch & Melt
│   ├── ants.py              # 6. Desktop Ant Colony
│   ├── wrecking_ball.py     # 7. Desktop Wrecking Ball
│   └── rain.py              # 8. Desktop Rain & Ripples
└── .github/
    └── workflows/
        └── release.yml      # Automated Windows & Linux portable builds
```

---

## Platform Notes & Troubleshooting

- **Windows 11 DPI Scaling:** Per-monitor DPI awareness is enabled at startup so the captured desktop matches native resolution. If you run mixed-DPI displays (e.g., 150% laptop screen + 100% external monitor) and notice offset alignment, launch with `--primary`.
- **Linux Mint (X11 vs. Wayland):** Designed for Cinnamon's default **X11** session. Experimental **Wayland** sessions restrict silent full-screen capture for security.
- **Building Portables Locally:**
  ```bash
  pip install pyinstaller
  pyinstaller --onefile --noconsole --name DesktopToys main.py
  ```

---

## Contributing

Bug reports, new toy ideas, and pull requests are welcome. Each toy is an isolated subclass of `BaseToy` in `toys/` implementing `handle_event`, `update`, and `draw`, making it straightforward to add new sandboxes.

## License

Released under the [MIT License](LICENSE).
