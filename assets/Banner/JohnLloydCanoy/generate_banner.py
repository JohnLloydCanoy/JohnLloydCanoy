import random
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1200
HEIGHT = 420

# Scene layout aligned with the left Swiss spec sheet (x=52..490, bottom y=344)
DESK_W = 420
RACK_GAP = 16
RACK_W = 94
SCENE_W = DESK_W + RACK_GAP + RACK_W  # 530
SCENE_X = 610                         # 610 .. 1140 (60px right margin vs 52px left)
TOP_Y = 84
FLOOR_Y = 344
DESK_TOP_Y = FLOOR_Y - 100            # 244

OUT_SVG = Path(__file__).resolve().parent / "JohnLloydCanoy.svg"

# Deterministic RNG for subtle background dot texture
rng = random.Random(20261229)

# Monochrome Swiss / 1-bit palette (dark dominant)
BG = "#181818"
FRAME = "#2B2B2B"
LIGHT = "#E8E8E8"
LIGHT_DIM = "#B8B8B8"
MID = "#8C8C8C"
TEXT_PRIMARY = "#F2F2F2"
TEXT_SECONDARY = "#DCDCDC"
TEXT_KEY = "#7A7A7A"


def rect(x, y, w, h, fill, cls=None, extra=""):
    c = f' class="{cls}"' if cls else ""
    e = f" {extra}" if extra else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{c}{e}/>'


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


def build_background_texture():
    """Symmetrical subtle dot texture across the full banner + corner crosshairs."""
    elems = []
    for dx in range(40, WIDTH // 2, 32):
        for y in range(40, HEIGHT - 32, 32):
            roll = rng.random()
            if roll < 0.34:
                elems.append(rect(dx, y, 2, 2, "#3A3A3A"))
                elems.append(rect(WIDTH - dx - 2, y, 2, 2, "#3A3A3A"))
            elif roll < 0.42:
                elems.append(rect(dx, y, 4, 4, "#2F2F2F"))
                elems.append(rect(WIDTH - dx - 4, y, 4, 4, "#2F2F2F"))

    for cx, cy in [(36, 36), (36, HEIGHT - 36), (WIDTH - 36, 36), (WIDTH - 36, HEIGHT - 36)]:
        elems.append(rect(cx - 5, cy, 11, 1, "#4A4A4A"))
        elems.append(rect(cx, cy - 5, 1, 11, "#4A4A4A"))

    return elems


def build_scene():
    """Animated 1-bit monochrome coding desk + joined dual monitors + server rack."""
    elems = []
    ox = SCENE_X
    desk_top_y = DESK_TOP_Y
    floor_y = FLOOR_Y
    rack_x = ox + DESK_W + RACK_GAP

    # Night window with moving moon & sparkling stars (clipped inside window)
    wx, wy, ww, wh = ox + 178, TOP_Y, 212, 118
    elems.append(rect(wx, wy, ww, wh, "#141414"))
    elems.append('<g clip-path="url(#windowClip)">')

    # Sparkling stars
    star_coords = [
        (wx + 24, wy + 22, "star-a"),
        (wx + 56, wy + 44, "star-b"),
        (wx + 82, wy + 18, "star-c"),
        (wx + 124, wy + 34, "star-a"),
        (wx + 148, wy + 18, "star-d"),
        (wx + 182, wy + 26, "star-b"),
        (wx + 132, wy + 58, "star-c"),
        (wx + 36, wy + 80, "star-d"),
        (wx + 88, wy + 92, "star-b"),
        (wx + 176, wy + 84, "star-a"),
    ]
    for sx, sy, scls in star_coords:
        elems.append(rect(sx, sy, 3, 3, "#B8B8B8", cls=scls))

    # Static crescent moon in the upper-right pane
    moon_rows = [
        "..##.",
        ".#...",
        "#....",
        "#....",
        ".#...",
        "..##.",
    ]
    elems.extend(pixel_grid_rects(wx + 150, wy + 28, 4, moon_rows, {"#": "#DCDCDC"}))
    elems.append("</g>")

    # Window frame mullions drawn on top so moon passes cleanly behind them
    elems.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="none" stroke="#2D2D2D" stroke-width="2"/>')
    elems.append(f'<line x1="{wx + ww // 2}" y1="{wy}" x2="{wx + ww // 2}" y2="{wy + wh}" stroke="#2A2A2A" stroke-width="2"/>')
    elems.append(f'<line x1="{wx}" y1="{wy + wh // 2 + 4}" x2="{wx + ww}" y2="{wy + wh // 2 + 4}" stroke="#2A2A2A" stroke-width="2"/>')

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

    # Shared floor baseline & subtle shadows
    elems.append(rect(ox, floor_y, SCENE_W, 2, "#323232"))
    elems.append(rect(ox + 18, floor_y + 2, DESK_W - 36, 4, "#121212"))
    elems.append(rect(rack_x + 6, floor_y + 2, RACK_W - 12, 4, "#121212"))
    elems.append(rect(ox + 372, floor_y - 6, rack_x - (ox + 372), 2, "#404040"))

    # Desk slab & legs
    elems.append(rect(ox, desk_top_y, DESK_W, 12, LIGHT))
    elems.append(rect(ox, desk_top_y + 12, DESK_W, 4, MID))
    elems.append(rect(ox + 16, desk_top_y + 16, 12, floor_y - (desk_top_y + 16), "#6E6E6E"))
    elems.append(rect(ox + DESK_W - 28, desk_top_y + 16, 12, floor_y - (desk_top_y + 16), "#6E6E6E"))
    elems.append(rect(ox + 28, floor_y - 24, DESK_W - 56, 6, "#3A3A3A"))

    # Under-desk PC tower
    pc_x, pc_y, pc_w, pc_h = ox + 306, desk_top_y + 30, 66, 70
    elems.append(rect(pc_x, pc_y, pc_w, pc_h, "#2B2B2B"))
    elems.append(f'<rect x="{pc_x}" y="{pc_y}" width="{pc_w}" height="{pc_h}" fill="none" stroke="#8C8C8C" stroke-width="2"/>')
    elems.append(rect(pc_x + 10, pc_y + 10, 10, 4, TEXT_PRIMARY, cls="led-slow"))
    elems.append(rect(pc_x + 26, pc_y + 10, 6, 4, MID))
    for vy in range(pc_y + 24, pc_y + 60, 8):
        elems.append(rect(pc_x + 10, vy, 46, 3, "#4A4A4A"))

    # Main wide horizontal monitor + attached vertical monitor (single unified mount)
    mon_x, mon_y, mon_w, mon_h = ox + 142, desk_top_y - 106, 138, 84
    smon_w, smon_h = 46, 90
    smon_x, smon_y = mon_x - smon_w, desk_top_y - 110

    # Shared center stand under main monitor
    elems.append(rect(mon_x + 61, mon_y + mon_h, 16, 16, MID))
    elems.append(rect(mon_x + 43, desk_top_y - 6, 52, 6, LIGHT_DIM))

    # Joined vertical monitor bezel flush against main monitor's left edge
    elems.append(rect(smon_x, smon_y, smon_w, smon_h, LIGHT_DIM))
    elems.append(rect(smon_x + 4, smon_y + 4, smon_w - 8, smon_h - 8, "#121212"))
    side_bars = [
        (24, "#A8A8A8"), (18, "#7A7A7A"), (28, "#DCDCDC"), (14, "#6E6E6E"), (26, "#8C8C8C"),
        (20, "#B8B8B8"), (24, "#6E6E6E"), (14, "#DCDCDC"), (22, "#8C8C8C"), (16, "#7A7A7A"),
    ]
    side_loop_h = len(side_bars) * 7  # 70px exact seamless tile height
    elems.append('<g clip-path="url(#sideScreenClip)"><g class="scroll-side">')
    for copy in (0, 1):
        base_y = smon_y + 8 + copy * side_loop_h
        for i, (bw, col) in enumerate(side_bars):
            elems.append(rect(smon_x + 8, base_y + i * 7, bw, 3, col))
    elems.append("</g></g>")

    # Main horizontal monitor bezel & seamlessly scrolling coding screen
    elems.append(rect(mon_x, mon_y, mon_w, mon_h, LIGHT))
    elems.append(rect(mon_x + 6, mon_y + 6, mon_w - 12, mon_h - 12, "#121212"))
    # Flush seam connectors binding both bezels together
    elems.append(rect(mon_x - 2, mon_y + 18, 4, 8, MID))
    elems.append(rect(mon_x - 2, mon_y + 58, 4, 8, MID))
    # Window chrome dots (pinned above scrolling code area)
    elems.append(rect(mon_x + 12, mon_y + 12, 4, 4, "#6E6E6E"))
    elems.append(rect(mon_x + 20, mon_y + 12, 4, 4, "#505050"))
    elems.append(rect(mon_x + 28, mon_y + 12, 4, 4, "#3A3A3A"))

    # Progressive line-by-line code generation on main horizontal monitor
    code_lines = [
        (12, 24, 34, TEXT_PRIMARY, "cl-1"),
        (52, 24, 22, "#7A7A7A", "cl-1"),
        (20, 34, 46, "#DCDCDC", "cl-2"),
        (72, 34, 28, "#8C8C8C", "cl-2"),
        (20, 44, 26, "#8C8C8C", "cl-3"),
        (52, 44, 54, "#DCDCDC", "cl-3"),
        (28, 54, 42, "#F2F2F2", "cl-4"),
        (76, 54, 18, "#6E6E6E", "cl-4"),
        (20, 64, 30, "#A8A8A8", "cl-5"),
    ]
    for dx, dy, bw, col, ccls in code_lines:
        elems.append(rect(mon_x + dx, mon_y + dy, bw, 4, col, cls=ccls))
    # Blinking editor block cursor
    elems.append(rect(mon_x + 56, mon_y + 64, 6, 4, TEXT_PRIMARY, cls="editor-cursor"))

    # Mechanical keyboard centered under main monitor
    kb_x = ox + 178
    elems.append(rect(kb_x, desk_top_y - 6, 66, 6, TEXT_PRIMARY))
    for kx in range(kb_x + 4, kb_x + 62, 8):
        elems.append(rect(kx, desk_top_y - 10, 5, 4, "#A8A8A8"))

    # Coffee mug with rising/evaporating steam
    mug_x, mug_y = ox + 30, desk_top_y - 20
    elems.append(rect(mug_x, mug_y, 18, 20, LIGHT))
    elems.append(rect(mug_x + 18, mug_y + 4, 6, 12, LIGHT_DIM))
    elems.append(rect(mug_x + 18, mug_y + 7, 3, 6, BG))
    elems.append(rect(mug_x + 4, mug_y - 10, 3, 6, "#8C8C8C", cls="steam s1"))
    elems.append(rect(mug_x + 9, mug_y - 12, 3, 6, "#7A7A7A", cls="steam s2"))
    elems.append(rect(mug_x + 13, mug_y - 9, 3, 5, "#6E6E6E", cls="steam s3"))

    # Side server rack / cabinet standing right of the desk
    rx, ry, rw, rh = rack_x, desk_top_y - 80, RACK_W, floor_y - (desk_top_y - 80) - 4
    elems.append(rect(rx, ry, rw, rh, "#1E1E1E"))
    elems.append(rect(rx, ry, rw, 6, LIGHT_DIM))
    elems.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="none" stroke="#7A7A7A" stroke-width="2"/>')
    elems.append(rect(rx + 8, floor_y - 4, 12, 4, "#5E5E5E"))
    elems.append(rect(rx + rw - 20, floor_y - 4, 12, 4, "#5E5E5E"))

    # Top router with blinking status LEDs & twin antennas
    rtr_x, rtr_y = rx + 18, ry - 12
    elems.append(rect(rtr_x, rtr_y, 58, 12, "#2B2B2B"))
    elems.append(f'<rect x="{rtr_x}" y="{rtr_y}" width="58" height="12" fill="none" stroke="{LIGHT_DIM}" stroke-width="1.5"/>')
    elems.append(rect(rtr_x + 10, rtr_y - 18, 2, 18, "#8C8C8C"))
    elems.append(rect(rtr_x + 46, rtr_y - 18, 2, 18, "#8C8C8C"))
    elems.append(rect(rtr_x + 8, rtr_y + 4, 4, 4, TEXT_PRIMARY, cls="rtr-led-1"))
    elems.append(rect(rtr_x + 16, rtr_y + 4, 4, 4, "#D4D4D4", cls="rtr-led-2"))
    elems.append(rect(rtr_x + 24, rtr_y + 4, 4, 4, "#9A9A9A", cls="rtr-led-3"))

    # Rack Bay 1: patch panel with port grid & status LEDs
    by = ry + 14
    elems.append(rect(rx + 8, by, rw - 16, 22, "#262626"))
    elems.append(rect(rx + 14, by + 6, 4, 4, TEXT_PRIMARY, cls="rtr-led-2"))
    elems.append(rect(rx + 22, by + 6, 4, 4, "#A8A8A8", cls="rtr-led-3"))
    for px_i in range(rx + 36, rx + rw - 14, 7):
        elems.append(rect(px_i, by + 6, 4, 4, "#5E5E5E"))
        elems.append(rect(px_i, by + 13, 4, 4, "#404040"))

    # Rack Bay 2: drive array (vertical HDD slots)
    by += 28
    elems.append(rect(rx + 8, by, rw - 16, 30, "#242424"))
    for idx, dx in enumerate(range(rx + 14, rx + rw - 16, 11)):
        elems.append(rect(dx, by + 5, 7, 20, "#343434"))
        led_cls = "led-slow" if idx == 0 else ("rtr-led-3" if idx == 3 else None)
        elems.append(rect(dx + 2, by + 8, 3, 3, "#DCDCDC" if idx % 3 == 0 else "#5E5E5E", cls=led_cls))

    # Rack Bay 3: vented compute blade with LED bar
    by += 36
    elems.append(rect(rx + 8, by, rw - 16, 26, "#262626"))
    elems.append(rect(rx + 14, by + 6, 4, 4, TEXT_PRIMARY, cls="rtr-led-1"))
    elems.append(rect(rx + 22, by + 6, 4, 4, "#6E6E6E"))
    for vx in range(rx + 34, rx + rw - 14, 6):
        elems.append(rect(vx, by + 6, 3, 14, "#484848"))

    # Rack Bay 4: UPS / monitor module
    by += 32
    elems.append(rect(rx + 8, by, rw - 16, 24, "#242424"))
    elems.append(rect(rx + 14, by + 6, 26, 12, "#141414"))
    elems.append(rect(rx + 18, by + 10, 12, 4, "#DCDCDC", cls="code-pulse-b"))
    elems.append(rect(rx + 48, by + 10, 28, 3, "#505050"))

    # Rack Bay 5: lower cabinet drawer with minimal handle
    by += 30
    drawer_h = (ry + rh - 8) - by
    elems.append(rect(rx + 8, by, rw - 16, drawer_h, "#222222"))
    elems.append(rect(rx + 32, by + 10, rw - 64, 4, "#8C8C8C"))

    return elems


def build_info_block():
    """Left Swiss spec-sheet content (kept unchanged from original README banner)."""
    elems = [
        f'<text x="52" y="112" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">John Lloyd</text>',
        f'<text x="52" y="168" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">D. Canoy</text>',
        f'<rect x="266" y="133" width="10" height="35" fill="{LIGHT}" class="cursor-block"/>',
        '<text x="52" y="200" class="mono" font-size="11.5" fill="#8E8E8E" letter-spacing="1.2">PHILIPPINES  //  @JohnLloydCanoy</text>',
        '<line x1="52" y1="222" x2="490" y2="222" stroke="#2D2D2D" stroke-width="1"/>',
    ]

    rows_data = [
        ("LOC", "Philippines", '<path d="M6 1.2C3.9 1.2 2.2 2.9 2.2 5c0 2.9 3.8 5.9 3.8 5.9S9.8 7.9 9.8 5c0-2.1-1.7-3.8-3.8-3.8z" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><circle cx="6" cy="4.9" r="1.35" fill="#8C8C8C"/>'),
        ("MAIL", "canoy.john812@gmail.com", '<rect x="1.2" y="2.6" width="9.6" height="6.8" rx="1" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><path d="M1.6 3.2L6 6.5l4.4-3.3" fill="none" stroke="#8C8C8C" stroke-width="1.15"/>'),
        ("IN", "in/john-lloyd-canoy-5a92913a2", '<rect x="1.3" y="1.3" width="9.4" height="9.4" rx="1.4" fill="none" stroke="#8C8C8C" stroke-width="1.1"/><circle cx="3.8" cy="4.0" r="0.7" fill="#8C8C8C"/><path d="M3.8 5.4v3.1M5.8 8.5V5.4m0 1.2c.3-.8 1-1.2 1.7-1.2.8 0 1.3.5 1.3 1.4v1.7" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linecap="round"/>'),
        ("BSKY", "@john-lloyd-canoy.bsky.social", '<path d="M6 6.2C4.6 3.6 2.1 2.2 1.4 3.3c-.4.7.1 2.6.9 3.6.7.8 2.3.7 2.8.4-.9.4-2.2 1.2-1.7 2.4.5 1.1 2 .5 2.6-.9.6 1.4 2.1 2 2.6.9.5-1.2-.8-2-1.7-2.4.5.3 2.1.4 2.8-.4.8-1 1.3-2.9.9-3.6-.7-1.1-3.2.3-4.6 2.9z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>'),
        ("X", "@CanoyJohn_Lloyd", '<path d="M2 1.8h2.2l2.1 3 2.5-3H10L6.8 5.6 10.3 10.2H8.1L5.8 7 3.1 10.2H1.8l3.4-4.1z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>'),
    ]
    for idx, (key, val, icon_svg) in enumerate(rows_data):
        y = 248 + idx * 24
        elems.append(
            f'<g transform="translate(52,{y - 10})">{icon_svg}</g>'
            f'<text x="74" y="{y}" class="mono" font-size="11" fill="{TEXT_KEY}" letter-spacing="0.8">{escape(key)}</text>'
            f'<text x="132" y="{y}" class="mono" font-size="12" fill="{TEXT_SECONDARY}" letter-spacing="0.2">{escape(val)}</text>'
        )
    return elems


def generate():
    wx, wy, ww, wh = SCENE_X + 178, TOP_Y, 212, 118
    mon_x, mon_y, mon_w, mon_h = SCENE_X + 142, DESK_TOP_Y - 106, 138, 84
    smon_w, smon_h = 46, 90
    smon_x, smon_y = mon_x - smon_w, DESK_TOP_Y - 110
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="John Lloyd D. Canoy — Profile Banner">',
        "  <defs>",
        '    <clipPath id="canvasClip">',
        f'      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}"/>',
        "    </clipPath>",
        '    <clipPath id="windowClip">',
        f'      <rect x="{wx + 1}" y="{wy + 1}" width="{ww - 2}" height="{wh - 2}"/>',
        "    </clipPath>",
        '    <clipPath id="sideScreenClip">',
        f'      <rect x="{smon_x + 4}" y="{smon_y + 4}" width="{smon_w - 8}" height="{smon_h - 8}"/>',
        "    </clipPath>",
        "  </defs>",
        "  <style>",
        "    .sans{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',Arial,sans-serif}",
        "    .mono{font-family:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,'Courier New',monospace}",
        "    @keyframes blink{0%,48%{opacity:1}50%,98%{opacity:0}100%{opacity:1}}",
        "    .cursor-block{animation:blink 1.15s steps(1,end) infinite}",
        "    .editor-cursor{animation:blink 0.9s steps(1,end) infinite}",
        "    @keyframes twinkle{0%,100%{opacity:0.25}50%{opacity:1}}",
        "    .star-a{animation:twinkle 2.8s ease-in-out infinite}",
        "    .star-b{animation:twinkle 3.6s ease-in-out 0.9s infinite}",
        "    .star-c{animation:twinkle 2.4s ease-in-out 1.5s infinite}",
        "    .star-d{animation:twinkle 4.1s ease-in-out 0.4s infinite}",
        "    @keyframes steamRise{0%{transform:translateY(0px);opacity:0}20%{opacity:0.85}70%{opacity:0.35}100%{transform:translateY(-22px);opacity:0}}",
        "    .s1{animation:steamRise 2.8s ease-out infinite}",
        "    .s2{animation:steamRise 3.2s ease-out 1.0s infinite}",
        "    .s3{animation:steamRise 2.6s ease-out 1.9s infinite}",
        "    @keyframes scrollSide{from{transform:translateY(0px)}to{transform:translateY(-70px)}}",
        "    .scroll-side{animation:scrollSide 10s linear infinite}",
        "    @keyframes codeLine1{0%,90%{opacity:1}94%,98%{opacity:0.22}100%{opacity:1}}",
        "    @keyframes codeLine2{0%,90%{opacity:1}94%,98%{opacity:0.22}100%{opacity:1}}",
        "    @keyframes codeLine3{0%,12%{opacity:0.22}16%,90%{opacity:1}94%,100%{opacity:0.22}}",
        "    @keyframes codeLine4{0%,32%{opacity:0.22}36%,90%{opacity:1}94%,100%{opacity:0.22}}",
        "    @keyframes codeLine5{0%,52%{opacity:0.22}56%,90%{opacity:1}94%,100%{opacity:0.22}}",
        "    .cl-1{animation:codeLine1 6s steps(1,end) infinite}",
        "    .cl-2{animation:codeLine2 6s steps(1,end) infinite}",
        "    .cl-3{animation:codeLine3 6s steps(1,end) infinite}",
        "    .cl-4{animation:codeLine4 6s steps(1,end) infinite}",
        "    .cl-5{animation:codeLine5 6s steps(1,end) infinite}",
        "    @keyframes codePulse{0%,100%{opacity:1}50%{opacity:0.35}}",
        "    .code-pulse-b{animation:codePulse 4.2s ease-in-out 1.1s infinite}",
        "    @keyframes rtrBlink1{0%,45%{opacity:1}50%,95%{opacity:0.18}100%{opacity:1}}",
        "    @keyframes rtrBlink2{0%,25%{opacity:0.18}30%,65%{opacity:1}70%,100%{opacity:0.18}}",
        "    @keyframes rtrBlink3{0%,15%{opacity:1}20%,35%{opacity:0.15}40%,70%{opacity:1}75%,100%{opacity:0.15}}",
        "    .rtr-led-1{animation:rtrBlink1 0.9s steps(1,end) infinite}",
        "    .rtr-led-2{animation:rtrBlink2 1.3s steps(1,end) infinite}",
        "    .rtr-led-3{animation:rtrBlink3 1.7s steps(1,end) infinite}",
        "    .led-slow{animation:blink 2.4s steps(1,end) infinite}",
        "  </style>",
        '  <g clip-path="url(#canvasClip)">',
        f'    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>',
        "    <g>",
    ]
    parts.extend(f"      {line}" for line in build_background_texture())
    parts.append("    </g>")
    parts.append("    <!-- Right side: animated 1-bit pixel coding desk + server rack -->")
    parts.append("    <g>")
    parts.extend(f"      {line}" for line in build_scene())
    parts.append("    </g>")
    parts.append("    <!-- Left Swiss Spec-Sheet Content -->")
    parts.append("    <g>")
    parts.extend(f"      {line}" for line in build_info_block())
    parts.append("    </g>")
    parts.append(f'    <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" fill="none" stroke="{FRAME}" stroke-width="1"/>')
    parts.append("  </g>")
    parts.append("</svg>\n")

    OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    OUT_SVG.write_text("\n".join(parts), encoding="utf-8")
    print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")


if __name__ == "__main__":
    generate()
