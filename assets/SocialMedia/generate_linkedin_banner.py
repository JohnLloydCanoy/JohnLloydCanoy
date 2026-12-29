import os
import random
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

# LinkedIn recommended banner dimensions (4:1 aspect ratio)
WIDTH = 1584
HEIGHT = 396

# Centered composition with exact even margins on both sides
INFO_W = 340
COL_GAP = 72
DESK_W = 420
RACK_GAP = 16
RACK_W = 94
SCENE_W = DESK_W + RACK_GAP + RACK_W  # 530
GROUP_W = INFO_W + COL_GAP + SCENE_W  # 942
MARGIN_X = (WIDTH - GROUP_W) // 2     # 321 (even left & right margins)
INFO_X = MARGIN_X                     # 321 .. 661
SCENE_X = MARGIN_X + INFO_W + COL_GAP # 733 .. 1263

# Shared vertical band (centered around HEIGHT / 2 = 198)
TOP_Y = 68
FLOOR_Y = 328

OUT_DIR = Path(__file__).resolve().parent
OUT_SVG = OUT_DIR / "linkedin_header.svg"
OUT_PNG = OUT_DIR / "linkedin_header.png"

# Deterministic RNG for subtle symmetrical background dots
rng = random.Random(20261229)

# Monochrome Swiss / 1-bit palette matching assets/Banner/JohnLloydCanoy
BG = "#181818"
FRAME = "#2B2B2B"
LIGHT = "#E8E8E8"
LIGHT_DIM = "#B8B8B8"
MID = "#8C8C8C"
TEXT_PRIMARY = "#F2F2F2"
TEXT_SECONDARY = "#DCDCDC"
TEXT_KEY = "#7A7A7A"


def rect(x, y, w, h, fill, opacity=None):
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{op}/>'


def pixel_grid_rects(origin_x, origin_y, px, rows, palette):
    """Emit crisp pixel-art rectangles from ASCII rows, merging horizontal runs."""
    out = []
    for r, row in enumerate(rows):
        c = 0
        n = len(row)
        while c < n:
            ch = row[c]
            if ch in palette:
                start = c
                while c < n and row[c] == ch:
                    c += 1
                out.append(
                    rect(
                        origin_x + start * px,
                        origin_y + r * px,
                        (c - start) * px,
                        px,
                        palette[ch],
                    )
                )
            else:
                c += 1
    return out


def find_browser():
    candidates = [
        Path(os.environ.get("ProgramFiles", "")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def export_png_via_browser(svg_path: Path, png_path: Path) -> bool:
    browser = find_browser()
    if browser is None:
        return False

    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<style>"
        f"html,body{{margin:0;padding:0;width:{WIDTH}px;height:{HEIGHT}px;overflow:hidden;background:{BG};}}"
        f"img{{display:block;width:{WIDTH}px;height:{HEIGHT}px;}}"
        "</style></head>"
        f"<body><img src='{svg_path.resolve().as_uri()}' alt=''/></body></html>"
    )

    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(html)
        tmp_html = Path(tmp.name)

    try:
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={WIDTH},{HEIGHT}",
            "--force-device-scale-factor=1",
            f"--screenshot={png_path.resolve()}",
            tmp_html.resolve().as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"Browser export failed ({result.returncode}): {result.stderr.strip()}")
        return png_path.is_file() and png_path.stat().st_size > 0
    finally:
        tmp_html.unlink(missing_ok=True)


def build_background_texture():
    """Symmetrical subtle dot texture across the full banner + corner crosshairs."""
    elems = []

    # Subtle mirrored dot field spanning the entire banner (slightly more visible than before)
    half_cols = list(range(48, WIDTH // 2, 32))
    for dx in half_cols:
        for y in range(48, HEIGHT - 40, 32):
            roll = rng.random()
            if roll < 0.34:
                elems.append(rect(dx, y, 2, 2, "#3A3A3A"))
                elems.append(rect(WIDTH - dx - 2, y, 2, 2, "#3A3A3A"))
            elif roll < 0.42:
                elems.append(rect(dx, y, 4, 4, "#2F2F2F"))
                elems.append(rect(WIDTH - dx - 4, y, 4, 4, "#2F2F2F"))

    # Four symmetrical corner crosshairs
    for cx, cy in [(48, 48), (48, HEIGHT - 48), (WIDTH - 48, 48), (WIDTH - 48, HEIGHT - 48)]:
        elems.append(rect(cx - 5, cy, 11, 1, "#4A4A4A"))
        elems.append(rect(cx, cy - 5, 1, 11, "#4A4A4A"))

    return elems


def build_info_block():
    """Static centered-left info block (no animations, no blinking cursor)."""
    x0 = INFO_X
    elems = [
        f'<text x="{x0}" y="102" class="sans" font-size="48" font-weight="600" letter-spacing="-1.5" fill="{TEXT_PRIMARY}">John Lloyd</text>',
        f'<text x="{x0}" y="152" class="sans" font-size="48" font-weight="600" letter-spacing="-1.5" fill="{TEXT_PRIMARY}">D. Canoy</text>',
        f'<text x="{x0}" y="184" class="mono" font-size="11.5" fill="#8E8E8E" letter-spacing="1.2">PHILIPPINES  //  @JohnLloydCanoy</text>',
        f'<line x1="{x0}" y1="206" x2="{x0 + INFO_W}" y2="206" stroke="#2D2D2D" stroke-width="1"/>',
    ]

    rows_data = [
        (
            "LOC",
            "Philippines",
            '<path d="M6 1.2C3.9 1.2 2.2 2.9 2.2 5c0 2.9 3.8 5.9 3.8 5.9S9.8 7.9 9.8 5c0-2.1-1.7-3.8-3.8-3.8z" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><circle cx="6" cy="4.9" r="1.35" fill="#8C8C8C"/>',
        ),
        (
            "MAIL",
            "canoy.john812@gmail.com",
            '<rect x="1.2" y="2.6" width="9.6" height="6.8" rx="1" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><path d="M1.6 3.2L6 6.5l4.4-3.3" fill="none" stroke="#8C8C8C" stroke-width="1.15"/>',
        ),
        (
            "IN",
            "in/john-lloyd-canoy-5a92913a2",
            '<rect x="1.3" y="1.3" width="9.4" height="9.4" rx="1.4" fill="none" stroke="#8C8C8C" stroke-width="1.1"/><circle cx="3.8" cy="4.0" r="0.7" fill="#8C8C8C"/><path d="M3.8 5.4v3.1M5.8 8.5V5.4m0 1.2c.3-.8 1-1.2 1.7-1.2.8 0 1.3.5 1.3 1.4v1.7" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linecap="round"/>',
        ),
        (
            "BSKY",
            "@john-lloyd-canoy.bsky.social",
            '<path d="M6 6.2C4.6 3.6 2.1 2.2 1.4 3.3c-.4.7.1 2.6.9 3.6.7.8 2.3.7 2.8.4-.9.4-2.2 1.2-1.7 2.4.5 1.1 2 .5 2.6-.9.6 1.4 2.1 2 2.6.9.5-1.2-.8-2-1.7-2.4.5.3 2.1.4 2.8-.4.8-1 1.3-2.9.9-3.6-.7-1.1-3.2.3-4.6 2.9z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>',
        ),
        (
            "X",
            "@CanoyJohn_Lloyd",
            '<path d="M2 1.8h2.2l2.1 3 2.5-3H10L6.8 5.6 10.3 10.2H8.1L5.8 7 3.1 10.2H1.8l3.4-4.1z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>',
        ),
    ]

    for idx, (key, val, icon_svg) in enumerate(rows_data):
        y = 232 + idx * 24
        elems.append(
            f'<g transform="translate({x0},{y - 10})">{icon_svg}</g>'
            f'<text x="{x0 + 22}" y="{y}" class="mono" font-size="11" fill="{TEXT_KEY}" letter-spacing="0.8">{escape(key)}</text>'
            f'<text x="{x0 + 80}" y="{y}" class="mono" font-size="12" fill="{TEXT_SECONDARY}" letter-spacing="0.2">{escape(val)}</text>'
        )
    return elems


def build_desk_scene():
    """Minimal monochrome 1-bit pixel coding desk (no person, no chair)."""
    elems = []
    ox = SCENE_X
    desk_top_y = 228
    floor_y = FLOOR_Y

    # Subtle background window aligned to TOP_Y
    wx, wy, ww, wh = ox + 178, TOP_Y, 212, 118
    elems.append(rect(wx, wy, ww, wh, "#141414"))
    elems.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="none" stroke="#2D2D2D" stroke-width="2"/>')
    elems.append(f'<line x1="{wx + ww // 2}" y1="{wy}" x2="{wx + ww // 2}" y2="{wy + wh}" stroke="#2A2A2A" stroke-width="2"/>')
    elems.append(f'<line x1="{wx}" y1="{wy + wh // 2 + 4}" x2="{wx + ww}" y2="{wy + wh // 2 + 4}" stroke="#2A2A2A" stroke-width="2"/>')
    for sx, sy in [(wx + 24, wy + 22), (wx + 56, wy + 44), (wx + 82, wy + 18), (wx + 140, wy + 34), (wx + 182, wy + 20), (wx + 132, wy + 56), (wx + 36, wy + 80), (wx + 176, wy + 84)]:
        elems.append(rect(sx, sy, 3, 3, "#505050"))
    moon_rows = [
        "..##.",
        ".#...",
        "#....",
        "#....",
        ".#...",
        "..##.",
    ]
    elems.extend(pixel_grid_rects(wx + 158, wy + 28, 4, moon_rows, {"#": "#A8A8A8"}))

    # Minimal wall shelf (left above desk, clear of vertical monitor)
    sx, sy = ox + 10, TOP_Y + 26
    elems.append(rect(sx, sy, 108, 6, "#5E5E5E"))
    elems.append(rect(sx + 8, sy + 6, 6, 8, "#383838"))
    elems.append(rect(sx + 94, sy + 6, 6, 8, "#383838"))
    elems.append(rect(sx + 12, sy - 26, 8, 26, "#A8A8A8"))
    elems.append(rect(sx + 22, sy - 32, 10, 32, "#DCDCDC"))
    elems.append(rect(sx + 34, sy - 22, 8, 22, "#7A7A7A"))
    elems.append(rect(sx + 44, sy - 28, 10, 28, "#B8B8B8"))
    plant_rows = [
        "..#.#..",
        ".#####.",
        "..###..",
        "...#...",
    ]
    elems.extend(pixel_grid_rects(sx + 68, sy - 28, 4, plant_rows, {"#": "#B8B8B8"}))
    elems.append(rect(sx + 72, sy - 12, 20, 12, "#8C8C8C"))
    elems.append(rect(sx + 72, sy - 12, 20, 3, "#DCDCDC"))

    # Soft light cone from desk lamp (subtle dither dots)
    for gy in range(152, desk_top_y, 12):
        span = (gy - 140) // 2
        for gx in range(ox + 344 - span, ox + 394, 12):
            if ((gx + gy) // 12) % 2 == 0:
                elems.append(rect(gx, gy, 2, 2, "#2A2A2A"))

    # Floor baseline & subtle shadow spanning desk + server rack
    elems.append(rect(ox, floor_y, SCENE_W, 2, "#323232"))
    elems.append(rect(ox + 18, floor_y + 2, DESK_W - 36, 4, "#121212"))
    rack_x = ox + DESK_W + RACK_GAP
    elems.append(rect(rack_x + 6, floor_y + 2, RACK_W - 12, 4, "#121212"))

    # Subtle power/data cable running along floor from PC tower to server rack
    elems.append(rect(ox + 372, floor_y - 6, rack_x - (ox + 372), 2, "#404040"))

    # Desk slab & legs
    elems.append(rect(ox, desk_top_y, DESK_W, 12, LIGHT))
    elems.append(rect(ox, desk_top_y + 12, DESK_W, 4, MID))
    elems.append(rect(ox + 16, desk_top_y + 16, 12, floor_y - (desk_top_y + 16), "#6E6E6E"))
    elems.append(rect(ox + DESK_W - 28, desk_top_y + 16, 12, floor_y - (desk_top_y + 16), "#6E6E6E"))
    elems.append(rect(ox + 28, floor_y - 24, DESK_W - 56, 6, "#3A3A3A"))

    # Under-desk PC tower
    pc_x, pc_y, pc_w, pc_h = ox + 306, 258, 66, 70
    elems.append(rect(pc_x, pc_y, pc_w, pc_h, "#2B2B2B"))
    elems.append(f'<rect x="{pc_x}" y="{pc_y}" width="{pc_w}" height="{pc_h}" fill="none" stroke="#8C8C8C" stroke-width="2"/>')
    elems.append(rect(pc_x + 10, pc_y + 10, 10, 4, TEXT_PRIMARY))
    elems.append(rect(pc_x + 26, pc_y + 10, 6, 4, MID))
    for vy in range(pc_y + 24, pc_y + 60, 8):
        elems.append(rect(pc_x + 10, vy, 46, 3, "#4A4A4A"))

    # Main wide horizontal monitor + attached vertical monitor (single unified mount)
    mon_x, mon_y, mon_w, mon_h = ox + 142, 122, 138, 84
    smon_w, smon_h = 46, 90
    smon_x, smon_y = mon_x - smon_w, 118

    # Shared center stand under main monitor (no separate stand for vertical monitor)
    elems.append(rect(mon_x + 61, mon_y + mon_h, 16, 16, MID))
    elems.append(rect(mon_x + 43, desk_top_y - 6, 52, 6, LIGHT_DIM))

    # Joined vertical monitor bezel flush against main monitor's left edge
    elems.append(rect(smon_x, smon_y, smon_w, smon_h, LIGHT_DIM))
    elems.append(rect(smon_x + 4, smon_y + 4, smon_w - 8, smon_h - 8, "#121212"))
    for i, (bw, col) in enumerate([(24, "#A8A8A8"), (18, "#7A7A7A"), (28, "#DCDCDC"), (14, "#6E6E6E"), (26, "#8C8C8C"), (20, "#B8B8B8"), (24, "#6E6E6E"), (14, "#DCDCDC"), (22, "#8C8C8C"), (16, "#7A7A7A")]):
        elems.append(rect(smon_x + 8, smon_y + 11 + i * 7, bw, 3, col))

    # Main horizontal monitor bezel & screen
    elems.append(rect(mon_x, mon_y, mon_w, mon_h, LIGHT))
    elems.append(rect(mon_x + 6, mon_y + 6, mon_w - 12, mon_h - 12, "#121212"))
    # Flush seam connectors binding both bezels together
    elems.append(rect(mon_x - 2, mon_y + 18, 4, 8, MID))
    elems.append(rect(mon_x - 2, mon_y + 58, 4, 8, MID))
    elems.append(rect(mon_x + 12, mon_y + 12, 4, 4, "#6E6E6E"))
    elems.append(rect(mon_x + 20, mon_y + 12, 4, 4, "#505050"))
    elems.append(rect(mon_x + 28, mon_y + 12, 4, 4, "#3A3A3A"))
    code_bars = [
        (12, 24, 34, TEXT_PRIMARY),
        (52, 24, 22, "#7A7A7A"),
        (20, 34, 46, "#DCDCDC"),
        (72, 34, 28, "#8C8C8C"),
        (20, 44, 26, "#8C8C8C"),
        (52, 44, 54, "#DCDCDC"),
        (28, 54, 42, "#F2F2F2"),
        (76, 54, 18, "#6E6E6E"),
        (20, 64, 30, "#A8A8A8"),
        (56, 64, 6, TEXT_PRIMARY),
    ]
    for dx, dy, bw, col in code_bars:
        elems.append(rect(mon_x + dx, mon_y + dy, bw, 4, col))

    # Mechanical keyboard centered on desk front-left
    kb_x = ox + 178
    elems.append(rect(kb_x, desk_top_y - 6, 66, 6, TEXT_PRIMARY))
    for kx in range(kb_x + 4, kb_x + 62, 8):
        elems.append(rect(kx, desk_top_y - 10, 5, 4, "#A8A8A8"))

    # Coffee mug on left side of desk for visual balance
    mug_x, mug_y = ox + 30, desk_top_y - 20
    elems.append(rect(mug_x, mug_y, 18, 20, LIGHT))
    elems.append(rect(mug_x + 18, mug_y + 4, 6, 12, LIGHT_DIM))
    elems.append(rect(mug_x + 18, mug_y + 7, 3, 6, BG))
    elems.append(rect(mug_x + 4, mug_y - 10, 3, 6, "#5E5E5E"))
    elems.append(rect(mug_x + 10, mug_y - 15, 3, 7, "#484848"))
    elems.append(rect(mug_x + 12, mug_y - 22, 3, 4, "#363636"))

    # Articulated minimalist desk lamp (right edge of desk)
    lamp_base_x = ox + 362
    elems.append(rect(lamp_base_x, desk_top_y - 6, 36, 6, LIGHT_DIM))
    elems.append(rect(lamp_base_x + 22, desk_top_y - 44, 6, 38, MID))
    elems.append(rect(lamp_base_x + 8, desk_top_y - 80, 6, 40, LIGHT_DIM))
    elems.append(rect(lamp_base_x + 14, desk_top_y - 46, 10, 6, LIGHT))
    shade_rows = [
        "..####",
        ".#####",
        "######",
        ".####.",
    ]
    elems.extend(pixel_grid_rects(lamp_base_x - 18, desk_top_y - 90, 6, shade_rows, {"#": LIGHT}))
    elems.append(rect(lamp_base_x - 14, desk_top_y - 70, 14, 4, TEXT_PRIMARY))

    # Side server rack / cabinet standing right of the desk
    rx, ry, rw, rh = rack_x, 148, RACK_W, floor_y - 148 - 4
    # Cabinet body, top bevel, border, and feet
    elems.append(rect(rx, ry, rw, rh, "#1E1E1E"))
    elems.append(rect(rx, ry, rw, 6, LIGHT_DIM))
    elems.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="none" stroke="#7A7A7A" stroke-width="2"/>')
    elems.append(rect(rx + 8, floor_y - 4, 12, 4, "#5E5E5E"))
    elems.append(rect(rx + rw - 20, floor_y - 4, 12, 4, "#5E5E5E"))

    # Small router / switch sitting on top of the cabinet with twin antennas
    rtr_x, rtr_y = rx + 18, ry - 12
    elems.append(rect(rtr_x, rtr_y, 58, 12, "#2B2B2B"))
    elems.append(f'<rect x="{rtr_x}" y="{rtr_y}" width="58" height="12" fill="none" stroke="{LIGHT_DIM}" stroke-width="1.5"/>')
    elems.append(rect(rtr_x + 10, rtr_y - 18, 2, 18, "#8C8C8C"))
    elems.append(rect(rtr_x + 46, rtr_y - 18, 2, 18, "#8C8C8C"))
    elems.append(rect(rtr_x + 8, rtr_y + 4, 4, 4, TEXT_PRIMARY))
    elems.append(rect(rtr_x + 16, rtr_y + 4, 4, 4, "#8C8C8C"))
    elems.append(rect(rtr_x + 24, rtr_y + 4, 4, 4, "#5E5E5E"))

    # Rack Bay 1: patch panel with port grid & status LEDs
    by = ry + 14
    elems.append(rect(rx + 8, by, rw - 16, 22, "#262626"))
    elems.append(rect(rx + 14, by + 6, 4, 4, TEXT_PRIMARY))
    elems.append(rect(rx + 22, by + 6, 4, 4, "#A8A8A8"))
    for px_i in range(rx + 36, rx + rw - 14, 7):
        elems.append(rect(px_i, by + 6, 4, 4, "#5E5E5E"))
        elems.append(rect(px_i, by + 13, 4, 4, "#404040"))

    # Rack Bay 2: drive array (vertical HDD slots)
    by += 28
    elems.append(rect(rx + 8, by, rw - 16, 30, "#242424"))
    for dx in range(rx + 14, rx + rw - 16, 11):
        elems.append(rect(dx, by + 5, 7, 20, "#343434"))
        elems.append(rect(dx + 2, by + 8, 3, 3, "#DCDCDC" if (dx // 11) % 3 == 0 else "#5E5E5E"))

    # Rack Bay 3: vented compute blade with LED bar
    by += 36
    elems.append(rect(rx + 8, by, rw - 16, 26, "#262626"))
    elems.append(rect(rx + 14, by + 6, 4, 4, TEXT_PRIMARY))
    elems.append(rect(rx + 22, by + 6, 4, 4, "#6E6E6E"))
    for vx in range(rx + 34, rx + rw - 14, 6):
        elems.append(rect(vx, by + 6, 3, 14, "#484848"))

    # Rack Bay 4: UPS / monitor module
    by += 32
    elems.append(rect(rx + 8, by, rw - 16, 24, "#242424"))
    elems.append(rect(rx + 14, by + 6, 26, 12, "#141414"))
    elems.append(rect(rx + 18, by + 10, 12, 4, "#DCDCDC"))
    elems.append(rect(rx + 48, by + 10, 28, 3, "#505050"))

    # Rack Bay 5: lower cabinet drawer with minimal handle
    by += 30
    drawer_h = (ry + rh - 8) - by
    elems.append(rect(rx + 8, by, rw - 16, drawer_h, "#222222"))
    elems.append(rect(rx + 32, by + 10, rw - 64, 4, "#8C8C8C"))

    return elems


def generate():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="John Lloyd D. Canoy — LinkedIn Header">',
        "  <style>",
        "    .sans{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',Arial,sans-serif}",
        "    .mono{font-family:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,'Courier New',monospace}",
        "  </style>",
        f'  <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>',
        "  <g>",
    ]
    parts.extend(f"    {line}" for line in build_background_texture())
    parts.append("  </g>")
    parts.append("  <!-- Centered composition: static info block -->")
    parts.append("  <g>")
    parts.extend(f"    {line}" for line in build_info_block())
    parts.append("  </g>")
    parts.append("  <!-- Centered composition: minimal 1-bit pixel coding desk -->")
    parts.append("  <g>")
    parts.extend(f"    {line}" for line in build_desk_scene())
    parts.append("  </g>")
    parts.append(f'  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" fill="none" stroke="{FRAME}" stroke-width="1"/>')
    parts.append("</svg>\n")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text("\n".join(parts), encoding="utf-8")
    print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")

    if export_png_via_browser(OUT_SVG, OUT_PNG):
        print(f"Wrote {OUT_PNG} ({OUT_PNG.stat().st_size} bytes)")
    else:
        print("Skipped PNG export: Chrome/Edge executable not found.")


if __name__ == "__main__":
    generate()
