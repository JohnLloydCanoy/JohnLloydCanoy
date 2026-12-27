import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1200
HEIGHT = 420
CELL = 16
COLS = WIDTH // CELL  # 75
ROWS = HEIGHT // CELL  # 26

OUT_SVG = Path(__file__).resolve().parent / "JohnLloydCanoy.svg"

# Deterministic RNG for reproducible layout
rng = random.Random(8122026)

# Palette (Reference shades, dark dominant)
BG = "#181818"
FRAME = "#2B2B2B"
LIGHT = "#E8E8E8"
LIGHT_DITHER = "#D0D0D0"
TEXT_PRIMARY = "#F2F2F2"
TEXT_SECONDARY = "#DCDCDC"
TEXT_KEY = "#7A7A7A"
TEXT_MUTED = "#626262"
MINE_NUM = "#828282"

# Build cellular terrain grid (True = light #E8E8E8 block)
# Keep strict text safe zone: col < 38 (x < 608)
# Keep footer strip dark: row >= 23 (y >= 368) for clean breathing room above y=382 hairline
grid = [[False for _ in range(COLS)] for _ in range(ROWS)]


def set_block(c, r, val=True):
    if 38 <= c < COLS and 0 <= r < 23:
        grid[r][c] = val


def paint_rect(c0, r0, w, h, val=True):
    for r in range(r0, r0 + h):
        for c in range(c0, c0 + w):
            set_block(c, r, val)


# Hand-crafted organic cellular coastline on right side (~25-28% light coverage)
# sweeping diagonally from top-right down toward lower-right with dark pockets
# 1) Small detached pixel clusters (nod to reference image)
paint_rect(40, 0, 2, 1)
set_block(40, 1)
paint_rect(42, 4, 1, 2)
set_block(43, 5)

# 2) Upper-right jagged ridge
for r in range(0, 6):
    start_c = {0: 57, 1: 58, 2: 60, 3: 61, 4: 60, 5: 62}[r]
    for c in range(start_c, COLS):
        # carve small notches for authentic cellular silhouette
        if (c, r) in {(62, 0), (63, 0), (65, 1), (66, 1), (67, 1), (68, 2), (63, 3), (64, 4), (67, 4), (68, 4), (71, 3), (72, 3), (70, 5)}:
            continue
        set_block(c, r)

# 3) Scattered islands mid-upper-right
set_block(51, 3)
set_block(52, 4)
paint_rect(54, 6, 2, 1)
set_block(55, 7)
paint_rect(58, 7, 1, 2)

# 4) Main diagonal sweeping terrain (mid-right to bottom-right)
row_spans = {
    6: [(64, 74)],
    7: [(63, 74)],
    8: [(61, 74)],
    9: [(60, 74)],
    10: [(59, 63), (65, 74)],
    11: [(58, 61), (64, 74)],
    12: [(56, 59), (62, 74)],
    13: [(57, 58), (60, 74)],
    14: [(61, 74)],
    15: [(55, 56), (62, 74)],
    16: [(52, 54), (58, 60), (63, 74)],
    17: [(50, 52), (56, 58), (61, 74)],
    18: [(48, 51), (59, 74)],
    19: [(46, 50), (54, 56), (58, 74)],
    20: [(45, 48), (52, 55), (59, 74)],
    21: [(44, 47), (51, 74)],
    22: [(47, 74)],
    23: [(49, 74)],
}
for r, spans in row_spans.items():
    for c0, c1 in spans:
        for c in range(c0, c1 + 1):
            set_block(c, r)

# Carve dramatic dark pockets inside the right-side landmass (so dark stays dominant ~75%)
# Specifically carve a clean dark pocket around cursor location (x=832, y=236 -> col=52, row=14)
carve_rects = [
    (66, 6, 4, 2),
    (68, 10, 4, 3),
    (65, 14, 3, 2),
    (70, 16, 3, 2),
    (64, 19, 3, 2),
    (52, 13, 3, 2),
    (50, 15, 2, 2),
    (49, 17, 1, 1),
    (55, 21, 3, 1),
    (60, 22, 2, 1),
    (68, 20, 2, 2),
    (72, 12, 2, 1),
]
for c0, r0, w, h in carve_rects:
    paint_rect(c0, r0, w, h, False)

# Ensure a clean dark pocket around the cursor cell (col=52, row=14) and neighbors
for r in range(13, 16):
    for c in range(50, 55):
        set_block(c, r, False)
# Re-add a tiny isolated light speck on lower-left fringe for rhythm
set_block(45, 15)
set_block(46, 16)
set_block(43, 19)

# Calculate light coverage ratio
light_cells = sum(1 for r in range(ROWS) for c in range(COLS) if grid[r][c])
print(f"Light cells: {light_cells} / {COLS*ROWS} ({light_cells/(COLS*ROWS)*100:.1f}%)")


def neighbors_count(c, r):
    cnt = 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nc, nr = c + dc, r + dr
            if 0 <= nc < COLS and 0 <= nr < ROWS and grid[nr][nc]:
                cnt += 1
    return cnt


def min_dist_to_light(c, r, max_d=7):
    best = max_d + 1
    for dr in range(-max_d, max_d + 1):
        nr = r + dr
        if nr < 0 or nr >= ROWS:
            continue
        for dc in range(-max_d, max_d + 1):
            nc = c + dc
            if nc < 0 or nc >= COLS:
                continue
            if grid[nr][nc]:
                d = math.hypot(dc, dr)
                if d < best:
                    best = d
    return best


def is_edge_light_cell(c, r):
    if not grid[r][c]:
        return False
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nc, nr = c + dc, r + dr
        if nc < 0 or nc >= COLS or nr < 0 or nr >= ROWS or not grid[nr][nc]:
            return True
    return False


# Cursor cell coordinates (matches cobalt glow)
CURSOR_COL = 52
CURSOR_ROW = 14
CURSOR_CX = CURSOR_COL * CELL + 8  # 840
CURSOR_CY = CURSOR_ROW * CELL + 8  # 232

parts = []
parts.append(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="John Lloyd D. Canoy — Profile Banner">
  <defs>
    <radialGradient id="cobaltGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#3B5BDB" stop-opacity="0.62"/>
      <stop offset="48%" stop-color="#233876" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#233876" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="canvasClip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}"/>
    </clipPath>
  </defs>
  <style>
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; }}
    .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, 'Courier New', monospace; }}
    @keyframes blink {{
      0%, 48% {{ opacity: 1; }}
      50%, 98% {{ opacity: 0; }}
      100% {{ opacity: 1; }}
    }}
    @keyframes glowPulse {{
      0%, 100% {{ opacity: 0.92; }}
      50% {{ opacity: 0.65; }}
    }}
    .cursor-block {{ animation: blink 1.15s steps(1, end) infinite; }}
    .cobalt-pulse {{ animation: glowPulse 4.2s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#canvasClip)">
    <!-- Dominant dark charcoal canvas -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>
''')

# Subtle background grid dots on dark field (every 2 cells for airy Swiss precision)
dot_elems = []
for r in range(1, 23, 2):
    y = r * CELL + 8
    for c in range(2, COLS, 2):
        if grid[r][c]:
            continue
        x = c * CELL + 8
        # keep dots very faint behind left typography
        op = "0.22" if c >= 38 else "0.10"
        dot_elems.append(f'<circle cx="{x}" cy="{y}" r="0.9" fill="#3A3A3A" opacity="{op}"/>')
parts.append('    <!-- Subtle grid dots -->\n    <g>\n      ' + "\n      ".join(dot_elems) + '\n    </g>\n')

# Off-white cellular terrain blocks with sparse dither edge squares
light_rects = []
dither_rects = []
for r in range(ROWS):
    for c in range(COLS):
        if not grid[r][c]:
            continue
        x = c * CELL
        y = r * CELL
        if is_edge_light_cell(c, r) and rng.random() < 0.24:
            dither_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT_DITHER}"/>')
            # Add crisp 4x4 internal pixel cutout accent on a few edge cells
            if rng.random() < 0.35:
                dx = x + rng.choice((0, 12))
                dy = y + rng.choice((0, 12))
                dither_rects.append(f'<rect x="{dx}" y="{dy}" width="4" height="4" fill="{BG}" opacity="0.28"/>')
        else:
            light_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT}"/>')

parts.append('    <!-- Cellular terrain blocks -->\n    <g>\n      ' + "\n      ".join(light_rects) + '\n      ' + "\n      ".join(dither_rects) + '\n    </g>\n')

# Cobalt glow halo & tinted cell beneath cursor (signature reference accent)
parts.append(f'''    <!-- Cobalt cursor glow -->
    <g class="cobalt-pulse">
      <circle cx="{CURSOR_CX}" cy="{CURSOR_CY}" r="66" fill="url(#cobaltGlow)"/>
      <rect x="{CURSOR_COL * CELL}" y="{CURSOR_ROW * CELL}" width="{CELL}" height="{CELL}" fill="#1E326B" opacity="0.92"/>
      <rect x="{(CURSOR_COL - 1) * CELL}" y="{CURSOR_ROW * CELL}" width="{CELL}" height="{CELL}" fill="#1B2A54" opacity="0.40"/>
      <rect x="{CURSOR_COL * CELL}" y="{(CURSOR_ROW - 1) * CELL}" width="{CELL}" height="{CELL}" fill="#1B2A54" opacity="0.38"/>
    </g>
''')

# Generative ASCII decay field + Minesweeper 8-neighbor numbers
name_chars = "JOHNLLOYDCANOY"
ascii_near = ["#", "+", "*", "/", "=", "0", "1"]
ascii_mid = [":", "+", "/", "-", ".", "0", "1"]
ascii_far = [".", ":", "-", "·"]

mine_elems = []
ascii_elems = []
for r in range(0, 23):
    for c in range(36, COLS):
        if grid[r][c]:
            continue
        # Keep the cursor cell clear of text/numbers
        if c == CURSOR_COL and r == CURSOR_ROW:
            continue

        x_center = c * CELL + 8
        y_center = r * CELL + 11.2
        cnt = neighbors_count(c, r)

        if cnt > 0 and c >= 38:
            mine_elems.append(
                f'<text x="{x_center}" y="{y_center:.1f}" class="mono" font-size="9" fill="{MINE_NUM}" text-anchor="middle">{cnt}</text>'
            )
            continue

        dist = min_dist_to_light(c, r, max_d=7)
        if 1.4 < dist <= 6.5:
            # Probability fades gracefully with distance
            if dist <= 2.6:
                prob = 0.64
                op = 0.56
                fill = "#707070"
                pool = ascii_near
            elif dist <= 4.3:
                prob = 0.44
                op = 0.36
                fill = "#5A5A5A"
                pool = ascii_mid
            else:
                prob = 0.26
                op = 0.22
                fill = "#444444"
                pool = ascii_far

            # Soften further inside col 36..37 transition band
            if c < 38:
                prob *= 0.45
                op *= 0.65

            if rng.random() < prob:
                if rng.random() < 0.18 and dist <= 4.5:
                    ch = name_chars[(c * 3 + r * 5) % len(name_chars)]
                else:
                    ch = rng.choice(pool)
                ascii_elems.append(
                    f'<text x="{x_center}" y="{y_center:.1f}" class="mono" font-size="9.5" fill="{fill}" opacity="{op:.2f}" text-anchor="middle">{escape(ch)}</text>'
                )

parts.append('    <!-- ASCII decay field -->\n    <g>\n      ' + "\n      ".join(ascii_elems) + '\n    </g>\n')
parts.append('    <!-- Minesweeper neighbor counts -->\n    <g>\n      ' + "\n      ".join(mine_elems) + '\n    </g>\n')

# Add subtle geometric crosshairs in the dark middle-right zone for industrial Swiss polish
cross_coords = [(648, 88), (648, 280), (760, 120), (888, 72)]
cross_elems = []
for cx, cy in cross_coords:
    cross_elems.append(
        f'<path d="M{cx-4} {cy}h8M{cx} {cy-4}v8" stroke="#343434" stroke-width="1"/>'
    )
parts.append('    <!-- Technical crosshairs -->\n    <g>\n      ' + "\n      ".join(cross_elems) + '\n    </g>\n')

# Subtle left vertical hairline separating spec zone slightly? Keep airy Swiss spec-sheet
# Top-left geometric 5x5 pixel heart/mark emblem in #E8E8E8 (nod to reference corner mark)
# 5x5 pixel emblem matrix (each pixel 4x4 -> 20x20 at x=52, y=28)
emblem = [
    "01010",
    "11111",
    "11111",
    "01110",
    "00100",
]
emblem_rects = []
for er, row_str in enumerate(emblem):
    for ec, ch in enumerate(row_str):
        if ch == "1":
            emblem_rects.append(f'<rect x="{52 + ec*4}" y="{28 + er*4}" width="4" height="4" fill="{LIGHT}"/>')

parts.append('    <!-- Left Swiss Spec-Sheet Content -->\n    <g>\n')
parts.append('      ' + "\n      ".join(emblem_rects) + '\n')
parts.append(f'''      <text x="84" y="42" class="mono" font-size="11" fill="#7E7E7E" letter-spacing="1.4">// PROFILE SPEC 01</text>

      <!-- Display Name Headline -->
      <text x="52" y="128" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">John Lloyd</text>
      <text x="52" y="184" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">D. Canoy</text>
      <rect x="266" y="149" width="10" height="35" fill="{LIGHT}" class="cursor-block"/>

      <!-- Sub-header -->
      <text x="52" y="216" class="mono" font-size="11.5" fill="#8E8E8E" letter-spacing="1.2">PHILIPPINES  //  @JohnLloydCanoy</text>

      <!-- Hairline divider -->
      <line x1="52" y1="238" x2="564" y2="238" stroke="#2D2D2D" stroke-width="1"/>
''')

# Contact Spec Rows with crisp 12x12 geometric SVG icons
rows_data = [
    ("LOC", "Philippines",
     '<path d="M6 1.2C3.9 1.2 2.2 2.9 2.2 5c0 2.9 3.8 5.9 3.8 5.9S9.8 7.9 9.8 5c0-2.1-1.7-3.8-3.8-3.8z" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><circle cx="6" cy="4.9" r="1.35" fill="#8C8C8C"/>'),
    ("MAIL", "canoy.john812@gmail.com",
     '<rect x="1.2" y="2.6" width="9.6" height="6.8" rx="1" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><path d="M1.6 3.2L6 6.5l4.4-3.3" fill="none" stroke="#8C8C8C" stroke-width="1.15"/>'),
    ("IN", "in/john-lloyd-canoy-5a92913a2",
     '<rect x="1.3" y="1.3" width="9.4" height="9.4" rx="1.4" fill="none" stroke="#8C8C8C" stroke-width="1.1"/><circle cx="3.8" cy="4.0" r="0.7" fill="#8C8C8C"/><path d="M3.8 5.4v3.1M5.8 8.5V5.4m0 1.2c.3-.8 1-1.2 1.7-1.2.8 0 1.3.5 1.3 1.4v1.7" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linecap="round"/>'),
    ("BSKY", "@john-lloyd-canoy.bsky.social",
     '<path d="M6 6.2C4.6 3.6 2.1 2.2 1.4 3.3c-.4.7.1 2.6.9 3.6.7.8 2.3.7 2.8.4-.9.4-2.2 1.2-1.7 2.4.5 1.1 2 .5 2.6-.9.6 1.4 2.1 2 2.6.9.5-1.2-.8-2-1.7-2.4.5.3 2.1.4 2.8-.4.8-1 1.3-2.9.9-3.6-.7-1.1-3.2.3-4.6 2.9z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>'),
    ("X", "@CanoyJohn_Lloyd",
     '<path d="M2 1.8h2.2l2.1 3 2.5-3H10L6.8 5.6 10.3 10.2H8.1L5.8 7 3.1 10.2H1.8l3.4-4.1z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>'),
]

for idx, (key, val, icon_svg) in enumerate(rows_data):
    y = 264 + idx * 24
    parts.append(f'''      <g transform="translate(52, {y - 10})">{icon_svg}</g>
      <text x="74" y="{y}" class="mono" font-size="11" fill="{TEXT_KEY}" letter-spacing="0.8">{escape(key)}</text>
      <text x="132" y="{y}" class="mono" font-size="12" fill="{TEXT_SECONDARY}" letter-spacing="0.2">{escape(val)}</text>
''')

# Subtle horizontal bottom hairline above footer micro-stamp
parts.append(f'''      <!-- Footer micro-stamp -->
      <line x1="52" y1="382" x2="1148" y2="382" stroke="#242424" stroke-width="1"/>
      <text x="52" y="401" class="mono" font-size="9.5" fill="#4E4E4E" letter-spacing="1.0">ASCII × CELLULAR GRID  //  DARK MODE</text>
      <text x="1148" y="401" class="mono" font-size="9.5" fill="#5A5A5A" letter-spacing="1.0" text-anchor="end">© JOHN LLOYD D. CANOY</text>
    </g>

    <!-- 1px outer frame -->
    <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" fill="none" stroke="{FRAME}" stroke-width="1"/>
  </g>
</svg>
''')

OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
OUT_SVG.write_text("".join(parts), encoding="utf-8")
print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")
