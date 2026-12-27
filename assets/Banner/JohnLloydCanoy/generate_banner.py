import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1200
HEIGHT = 420
CELL = 16
COLS = WIDTH // CELL  # 75
ROWS = math.ceil(HEIGHT / CELL)  # 27 (row 26 clipped cleanly at y=420)
LOOP_DURATION = 12.0  # seconds

OUT_SVG = Path(__file__).resolve().parent / "JohnLloydCanoy.svg"

# Deterministic RNG for reproducible layout
rng = random.Random(8122026)

# Palette (monochrome Swiss / 1-bit, dark dominant)
BG = "#181818"
FRAME = "#2B2B2B"
LIGHT = "#E8E8E8"
LIGHT_DITHER = "#D0D0D0"
TEXT_PRIMARY = "#F2F2F2"
TEXT_SECONDARY = "#DCDCDC"
TEXT_KEY = "#7A7A7A"
MINE_NUM = "#828282"

# Spaceship geometry
SHIP_X = 594          # left edge of ship hull
SHIP_NOSE_X = 622     # exact x where laser bolt spawns (SHIP_X + 28)
LASER_SPEED = 920.0   # px/s

# Static right-side cellular hive (anchored to right edge with jagged coastline)
# Battle rows can anchor at any wall_col[r] in 56..61 so the frontier looks organic
wall_col = [
    61, 59, 58, 57, 56, 59, 58, 60, 62,
    60, 56, 58, 61, 59, 57, 58, 57, 56,
    59, 61, 58, 56, 59, 57, 58, 60, 62,
]
assert len(wall_col) == ROWS

grid = [[False for _ in range(COLS)] for _ in range(ROWS)]


def set_block(c, r, val=True):
    if 0 <= c < COLS and 0 <= r < ROWS:
        grid[r][c] = val


def paint_rect(c0, r0, w, h, val=True):
    for r in range(r0, r0 + h):
        for c in range(c0, c0 + w):
            set_block(c, r, val)


# Fill base jagged white wall anchored to right edge
for r in range(ROWS):
    for c in range(wall_col[r], COLS):
        set_block(c, r, True)

# Carve organic dark pockets inside the static hive (keeping wall_col[r] solid on battle rows)
carve_rects = [
    (65, 1, 3, 2),
    (71, 2, 2, 2),
    (63, 5, 3, 2),
    (68, 7, 4, 2),
    (64, 11, 3, 3),
    (71, 13, 3, 2),
    (66, 17, 3, 2),
    (70, 20, 3, 2),
    (63, 22, 3, 2),
    (68, 24, 3, 2),
]
for c0, r0, w, h in carve_rects:
    paint_rect(c0, r0, w, h, False)

# Ensure small organic white protrusions on non-battle rows for rich coastline silhouette
for c, r in [(57, 1), (55, 4), (58, 8), (56, 14), (57, 18), (55, 22), (57, 25)]:
    set_block(c, r, True)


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


# ---------------------------------------------------------------------------
# Deterministic cyclic simulation: expanding white tendrils vs. patrolling ship
# ---------------------------------------------------------------------------
BATTLE_ROWS = [3, 6, 10, 13, 16, 20, 23]

# Each battle row expands up to 4 cells leftward from its own wall_col[r]
for r in BATTLE_ROWS:
    assert grid[r][wall_col[r]]

# Ensure immediate action at t=0.0 with protruding white cells
initial_live = {
    (wall_col[3] - 1, 3), (wall_col[3] - 2, 3),
    (wall_col[10] - 1, 10),
    (wall_col[16] - 1, 16), (wall_col[16] - 2, 16),
    (wall_col[23] - 1, 23),
}

# Script balanced grow & hit events across t in (0, 12.0)
# Format: (time_sec, kind, row) where kind in {"grow", "hit"}
# - "grow" adds the next leftmost connected cell on `row`
# - "hit" fires at the current leftmost white cell on `row` (always turning it dark)
raw_events = [
    # Wave 1
    (0.45, "hit", 3),    # 3: 2 -> 1
    (0.55, "grow", 6),   # 6: 0 -> 1
    (1.05, "hit", 16),   # 16: 2 -> 1
    (1.18, "grow", 13),  # 13: 0 -> 1
    (1.30, "grow", 6),   # 6: 1 -> 2
    (1.88, "hit", 6),    # 6: 2 -> 1
    (2.02, "grow", 10),  # 10: 1 -> 2
    (2.50, "hit", 10),   # 10: 2 -> 1
    (2.62, "grow", 20),  # 20: 0 -> 1
    (2.74, "grow", 13),  # 13: 1 -> 2
    (3.25, "hit", 13),   # 13: 2 -> 1
    (3.40, "grow", 20),  # 20: 1 -> 2
    (3.92, "hit", 20),   # 20: 2 -> 1
    (4.05, "grow", 23),  # 23: 1 -> 2
    (4.58, "hit", 23),   # 23: 2 -> 1
    # Wave 2 (pushes deeper leftward so expansion feels threatening)
    (4.70, "grow", 3),   # 3: 1 -> 2
    (4.90, "grow", 3),   # 3: 2 -> 3
    (5.38, "hit", 3),    # 3: 3 -> 2
    (5.55, "grow", 10),  # 10: 1 -> 2
    (5.88, "hit", 6),    # 6: 1 -> 0
    (6.02, "grow", 10),  # 10: 2 -> 3
    (6.48, "hit", 10),   # 10: 3 -> 2
    (6.62, "grow", 16),  # 16: 1 -> 2
    (6.78, "grow", 16),  # 16: 2 -> 3
    (7.28, "hit", 16),   # 16: 3 -> 2
    (7.42, "grow", 20),  # 20: 1 -> 2
    (7.88, "hit", 20),   # 20: 2 -> 1
    (8.02, "grow", 13),  # 13: 1 -> 2
    (8.48, "hit", 13),   # 13: 2 -> 1
    (8.62, "grow", 13),  # 13: 1 -> 2
    # Wave 3 (cleanup & return cleanly to initial_live)
    (9.12, "hit", 13),   # 13: 2 -> 1
    (9.28, "grow", 23),  # 23: 1 -> 2
    (9.72, "hit", 23),   # 23: 2 -> 1
    (10.05, "hit", 20),  # 20: 1 -> 0
    (10.48, "hit", 13),  # 13: 1 -> 0
    (10.95, "hit", 10),  # 10: 2 -> 1
]

# Verify strict monotonic ordering and simulate exact cell timelines
raw_events.sort(key=lambda e: e[0])
live = set(initial_live)
cell_events = {}  # (c, r) -> list of (t, state_bool)
shots = []        # list of dicts: {t_fire, t_hit, row, col, target_x}

# Track max expansion reached per row for ghost grid slots
dynamic_slots = set(initial_live)

prev_t = -1.0
for t, kind, r in raw_events:
    assert 0.0 < t < LOOP_DURATION, f"Event time out of bounds: {t}"
    assert t > prev_t, f"Events must be strictly ordered: {t} <= {prev_t}"
    prev_t = t

    row_cols = sorted(c for (c, rr) in live if rr == r)
    if kind == "grow":
        # Expand strictly leftward from current leftmost white cell (or static wall)
        next_c = (row_cols[0] - 1) if row_cols else (wall_col[r] - 1)
        assert next_c >= 52, f"Row {r} expanded too far left: col={next_c}"
        assert (next_c + 1, r) in live or grid[r][next_c + 1], "Disconnected growth"
        live.add((next_c, r))
        dynamic_slots.add((next_c, r))
        cell_events.setdefault((next_c, r), []).append((t, True))
    elif kind == "hit":
        assert row_cols, f"No white cell to shoot on row {r} at t={t}"
        target_c = row_cols[0]  # ALWAYS leftmost currently white cell
        target_x = target_c * CELL
        dist = target_x - SHIP_NOSE_X
        assert dist > 60, f"Target too close to ship: {dist}px"
        travel_time = dist / LASER_SPEED
        t_fire = t - travel_time
        assert t_fire > 0.0, f"Shot fired before loop start: {t_fire}"
        # Guarantee target cell already exists as white when the ship fires
        prior_evs = cell_events.get((target_c, r), [])
        if prior_evs and prior_evs[-1][1] is True:
            t_appear = prior_evs[-1][0]
            assert t_fire >= t_appear, (
                f"Shot fired at ({target_c},{r}) at t={t_fire:.2f} before cell grew at t={t_appear:.2f}"
            )
        # Verify no earlier shot hits after this fire overlaps improperly
        if shots:
            assert t_fire >= shots[-1]["t_fire"] + 0.28, (
                f"Shots too close: {shots[-1]['t_fire']:.2f} -> {t_fire:.2f}"
            )
        live.remove((target_c, r))
        cell_events.setdefault((target_c, r), []).append((t, False))
        shots.append({
            "idx": len(shots),
            "t_fire": t_fire,
            "t_hit": t,
            "row": r,
            "col": target_c,
            "target_x": target_x,
            "dist": dist,
        })

# Check seamless wrap invariant!
assert live == initial_live, (
    f"Loop wrap mismatch!\n  Initial: {sorted(initial_live)}\n  Final:   {sorted(live)}"
)
print(f"Loop verified: {len(shots)} shots, {len(dynamic_slots)} dynamic slots, state wraps cleanly at {LOOP_DURATION:.1f}s")


def pct(t_sec):
    return f"{(t_sec / LOOP_DURATION) * 100.0:.2f}%"


def ship_ty(row):
    # Ship height is 20px, centered vertically inside 16px row (row*16 + 8)
    # Using local ship vertical center at y=10 -> translateY = row*16 - 2
    return row * CELL - 2


def build_css_keyframes():
    css = []

    # 1. Ship patrol movement
    ship_kf = []
    start_row = shots[0]["row"]
    ship_kf.append((0.0, ship_ty(start_row)))

    prev_row = start_row
    prev_release_t = 0.0
    for s in shots:
        target_y = ship_ty(s["row"])
        t_fire = s["t_fire"]
        t_arrive = max(prev_release_t, t_fire - 0.04)
        move_dur = min(0.32, max(0.16, abs(s["row"] - prev_row) * 0.032 + 0.14))
        t_depart = max(prev_release_t, t_arrive - move_dur)

        if s["row"] != prev_row:
            if t_depart > ship_kf[-1][0] + 0.01:
                ship_kf.append((t_depart, ship_ty(prev_row)))
            if t_arrive > ship_kf[-1][0] + 0.01:
                ship_kf.append((t_arrive, target_y))
        # Hold steady through shot release
        t_hold = min(LOOP_DURATION - 0.05, t_fire + 0.06)
        if t_hold > ship_kf[-1][0] + 0.01:
            ship_kf.append((t_hold, target_y))
        prev_row = s["row"]
        prev_release_t = t_hold

    # Return smoothly to start_row before 100%
    ret_dur = min(0.45, max(0.24, abs(shots[-1]["row"] - start_row) * 0.03 + 0.16))
    t_ret_start = max(ship_kf[-1][0] + 0.02, LOOP_DURATION - ret_dur - 0.08)
    if t_ret_start < LOOP_DURATION - 0.05:
        ship_kf.append((t_ret_start, ship_ty(shots[-1]["row"])))
    ship_kf.append((LOOP_DURATION, ship_ty(start_row)))

    css.append("@keyframes shipMove {")
    for t_s, ty in ship_kf:
        css.append(f"  {pct(t_s)} {{ transform: translateY({ty}px); }}")
    css.append("}")

    # 2. Subtle rapid thruster flicker
    css.append("""@keyframes thrust {
  0%, 100% { opacity: 0.9; transform: scaleX(1); }
  50% { opacity: 0.35; transform: scaleX(0.55); }
}""")

    # 3. Dynamic white frontier cells (grow flash + crisp destroy snap to dark)
    for (c, r) in sorted(dynamic_slots):
        cls = f"dc-{c}-{r}"
        init_on = (c, r) in initial_live
        evs = cell_events.get((c, r), [])
        kf = [(0.0, 1.0 if init_on else 0.0)]
        cur = init_on
        for t_ev, state_on in evs:
            if state_on == cur:
                continue
            if state_on:
                # Growing: pop in gently over 0.16s (dim flash -> bright white)
                t0 = max(kf[-1][0] + 0.005, t_ev - 0.02)
                t1 = min(LOOP_DURATION - 0.02, t_ev + 0.06)
                t2 = min(LOOP_DURATION - 0.01, t_ev + 0.16)
                kf.append((t0, 0.0))
                kf.append((t1, 0.45))
                kf.append((t2, 1.0))
            else:
                # Destroyed by laser: hold white until impact, then snap dark
                t0 = max(kf[-1][0] + 0.005, t_ev - 0.01)
                t1 = min(LOOP_DURATION - 0.01, t_ev + 0.05)
                kf.append((t0, 1.0))
                kf.append((t1, 0.0))
            cur = state_on
        kf.append((LOOP_DURATION, 1.0 if init_on else 0.0))

        css.append(f"@keyframes {cls} {{")
        for t_s, op in kf:
            css.append(f"  {pct(t_s)} {{ opacity: {op:.2f}; }}")
        css.append("}")
        css.append(f".{cls} {{ animation: {cls} {LOOP_DURATION:.1f}s linear infinite; }}")

    # 4. Laser bolts (linear horizontal flight from SHIP_NOSE_X to target_x)
    for s in shots:
        idx = s["idx"]
        t_fire = s["t_fire"]
        t_hit = s["t_hit"]
        dx = s["dist"]
        t_pre = max(0.0, t_fire - 0.005)
        t_post = min(LOOP_DURATION, t_hit + 0.005)
        css.append(f"@keyframes shot-{idx} {{")
        css.append(f"  0%, {pct(t_pre)} {{ opacity: 0; transform: translateX(0px); }}")
        css.append(f"  {pct(t_fire)} {{ opacity: 1; transform: translateX(0px); }}")
        css.append(f"  {pct(t_hit)} {{ opacity: 1; transform: translateX({dx}px); }}")
        css.append(f"  {pct(t_post)}, 100% {{ opacity: 0; transform: translateX({dx}px); }}")
        css.append("}")
        css.append(f".shot-{idx} {{ animation: shot-{idx} {LOOP_DURATION:.1f}s linear infinite; }}")

    # 5. Pixel impact sparks (0.26s monochrome burst on hit)
    for s in shots:
        idx = s["idx"]
        t_hit = s["t_hit"]
        t_pre = max(0.0, t_hit - 0.005)
        t_mid = min(LOOP_DURATION - 0.02, t_hit + 0.09)
        t_end = min(LOOP_DURATION, t_hit + 0.26)
        css.append(f"@keyframes spark-{idx} {{")
        css.append(f"  0%, {pct(t_pre)} {{ opacity: 0; }}")
        css.append(f"  {pct(t_hit)} {{ opacity: 1; }}")
        css.append(f"  {pct(t_mid)} {{ opacity: 0.72; }}")
        css.append(f"  {pct(t_end)}, 100% {{ opacity: 0; }}")
        css.append("}")
        css.append(f".spark-{idx} {{ animation: spark-{idx} {LOOP_DURATION:.1f}s linear infinite; }}")

    return "\n    ".join(css)


# ---------------------------------------------------------------------------
# Assemble SVG
# ---------------------------------------------------------------------------
dynamic_css = build_css_keyframes()

parts = []
parts.append(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="John Lloyd D. Canoy — Profile Banner">
  <defs>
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
    .cursor-block {{ animation: blink 1.15s steps(1, end) infinite; }}
    .ship {{ animation: shipMove {LOOP_DURATION:.1f}s ease-in-out infinite; }}
    .thruster {{ transform-origin: 0px 10px; animation: thrust 0.18s steps(2, end) infinite; }}
    {dynamic_css}
  </style>

  <g clip-path="url(#canvasClip)">
    <!-- Dominant dark charcoal canvas -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>
''')

# Subtle background grid dots across dark field
dot_elems = []
for r in range(1, ROWS, 2):
    y = r * CELL + 8
    for c in range(2, COLS, 2):
        if grid[r][c]:
            continue
        x = c * CELL + 8
        op = "0.24" if c >= 37 else "0.10"
        dot_elems.append(f'<circle cx="{x}" cy="{y}" r="0.9" fill="#3A3A3A" opacity="{op}"/>')
parts.append('    <!-- Subtle grid dots -->\n    <g>\n      ' + "\n      ".join(dot_elems) + '\n    </g>\n')

# Dim ghost outlines underneath dynamic frontier cells so grid structure reads when dark
ghost_elems = []
for (c, r) in sorted(dynamic_slots):
    x = c * CELL
    y = r * CELL
    ghost_elems.append(f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{CELL - 1}" height="{CELL - 1}" fill="none" stroke="#242424" stroke-width="1"/>')
parts.append('    <!-- Dynamic frontier ghost slots -->\n    <g>\n      ' + "\n      ".join(ghost_elems) + '\n    </g>\n')

# Subtle horizontal battle-lane guides on active rows (very faint industrial radar lines)
lane_elems = []
for r in BATTLE_ROWS:
    ly = r * CELL + 8
    lane_elems.append(
        f'<line x1="{SHIP_NOSE_X + 6}" y1="{ly}" x2="{wall_col[r] * CELL}" y2="{ly}" stroke="#222222" stroke-width="1" stroke-dasharray="2 10"/>'
    )
parts.append('    <!-- Subtle battle-lane guides -->\n    <g>\n      ' + "\n      ".join(lane_elems) + '\n    </g>\n')

# Static right-side cellular hive blocks with sparse dither edge accents
light_rects = []
dither_rects = []
for r in range(ROWS):
    for c in range(COLS):
        if not grid[r][c]:
            continue
        x = c * CELL
        y = r * CELL
        if is_edge_light_cell(c, r) and rng.random() < 0.22:
            dither_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT_DITHER}"/>')
            if rng.random() < 0.35:
                dx = x + rng.choice((0, 12))
                dy = y + rng.choice((0, 12))
                dither_rects.append(f'<rect x="{dx}" y="{dy}" width="4" height="4" fill="{BG}" opacity="0.28"/>')
        else:
            light_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT}"/>')

parts.append('    <!-- Static cellular hive -->\n    <g>\n      ' + "\n      ".join(light_rects) + '\n      ' + "\n      ".join(dither_rects) + '\n    </g>\n')

# Dynamic expanding/blasted white frontier cells
dyn_rects = []
for (c, r) in sorted(dynamic_slots):
    x = c * CELL
    y = r * CELL
    cls = f"dc-{c}-{r}"
    dyn_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT}" class="{cls}"/>')
parts.append('    <!-- Dynamic expanding frontier cells -->\n    <g>\n      ' + "\n      ".join(dyn_rects) + '\n    </g>\n')

# Minesweeper neighbor counts inside static hive pockets & non-battle coastline
# + atmospheric ASCII decay debris in the dark battle corridor (away from ship & left text)
name_chars = "JOHNLLOYDCANOY"
ascii_near = ["#", "+", "*", "/", "=", "0", "1"]
ascii_mid = [":", "+", "/", "-", ".", "0", "1"]
ascii_far = [".", ":", "-", "·"]

mine_elems = []
ascii_elems = []
battle_row_set = set(BATTLE_ROWS)

for r in range(ROWS):
    for c in range(41, COLS):
        if grid[r][c]:
            continue
        # Don't draw static Minesweeper numbers inside dynamic frontier slots
        if (c, r) in dynamic_slots:
            continue

        x_center = c * CELL + 8
        y_center = r * CELL + 11.2
        cnt = neighbors_count(c, r)

        if cnt > 0 and c >= 50:
            # Avoid cluttering active battle lanes directly left of expanding tendrils
            if r in battle_row_set and c < 57:
                continue
            mine_elems.append(
                f'<text x="{x_center}" y="{y_center:.1f}" class="mono" font-size="9" fill="{MINE_NUM}" text-anchor="middle">{cnt}</text>'
            )
            continue

        # Subtle atmospheric ASCII decay field between ship corridor and static hive
        if r in battle_row_set and c < 53:
            continue
        dist = min_dist_to_light(c, r, max_d=11)
        if 1.4 < dist <= 10.5 and 41 <= c <= 55:
            if dist <= 3.0:
                prob, op, fill, pool = 0.50, 0.44, "#6E6E6E", ascii_near
            elif dist <= 6.0:
                prob, op, fill, pool = 0.32, 0.28, "#565656", ascii_mid
            else:
                prob, op, fill, pool = 0.16, 0.18, "#404040", ascii_far

            if rng.random() < prob:
                if rng.random() < 0.18 and dist <= 6.0:
                    ch = name_chars[(c * 3 + r * 5) % len(name_chars)]
                else:
                    ch = rng.choice(pool)
                ascii_elems.append(
                    f'<text x="{x_center}" y="{y_center:.1f}" class="mono" font-size="9.5" fill="{fill}" opacity="{op:.2f}" text-anchor="middle">{escape(ch)}</text>'
                )

parts.append('    <!-- Atmospheric ASCII decay field -->\n    <g>\n      ' + "\n      ".join(ascii_elems) + '\n    </g>\n')
parts.append('    <!-- Minesweeper neighbor counts -->\n    <g>\n      ' + "\n      ".join(mine_elems) + '\n    </g>\n')

# Technical Swiss crosshairs in the open battle margin
cross_elems = [
    f'<path d="M{cx-4} {cy}h8M{cx} {cy-4}v8" stroke="#303030" stroke-width="1"/>'
    for cx, cy in [(548, 64), (548, 356), (648, 28), (648, 392)]
]
parts.append('    <!-- Technical crosshairs -->\n    <g>\n      ' + "\n      ".join(cross_elems) + '\n    </g>\n')

# Laser bolts (one element per scripted shot)
shot_elems = []
for s in shots:
    idx = s["idx"]
    ly = s["row"] * CELL + 6.5
    shot_elems.append(
        f'<g class="shot-{idx}">'
        f'<rect x="{SHIP_NOSE_X - 6}" y="{ly:.1f}" width="6" height="3" fill="#8C8C8C"/>'
        f'<rect x="{SHIP_NOSE_X}" y="{ly:.1f}" width="18" height="3" fill="{TEXT_PRIMARY}"/>'
        f'</g>'
    )
parts.append('    <!-- Laser bolts -->\n    <g>\n      ' + "\n      ".join(shot_elems) + '\n    </g>\n')

# Monochrome pixel impact sparks (one per shot, positioned at exact target cell)
spark_elems = []
for s in shots:
    idx = s["idx"]
    tx = s["target_x"]
    ty = s["row"] * CELL
    spark_elems.append(
        f'<g class="spark-{idx}">'
        f'<rect x="{tx + 0.5}" y="{ty + 0.5}" width="{CELL - 1}" height="{CELL - 1}" fill="none" stroke="{TEXT_PRIMARY}" stroke-width="1.2"/>'
        f'<rect x="{tx - 4}" y="{ty + 2}" width="3" height="3" fill="#EAEAEA"/>'
        f'<rect x="{tx - 6}" y="{ty + 11}" width="3" height="3" fill="#9E9E9E"/>'
        f'<rect x="{tx + 4}" y="{ty - 4}" width="3" height="3" fill="#8A8A8A"/>'
        f'<rect x="{tx + 5}" y="{ty + 17}" width="3" height="3" fill="#CFCFCF"/>'
        f'</g>'
    )
parts.append('    <!-- Impact sparks -->\n    <g>\n      ' + "\n      ".join(spark_elems) + '\n    </g>\n')

# Patrolling 1-bit pixel spaceship pointing right (28px wide x 20px tall on 4px grid)
parts.append(f'''    <!-- Patrolling 1-bit pixel spaceship -->
    <g transform="translate({SHIP_X}, 0)">
      <g class="ship">
        <!-- Flickering pixel thruster -->
        <g class="thruster">
          <rect x="-6" y="8" width="6" height="4" fill="#C8C8C8"/>
          <rect x="-11" y="9" width="5" height="2" fill="#6E6E6E"/>
        </g>
        <!-- Outer wing fins -->
        <rect x="0" y="0" width="8" height="4" fill="#B8B8B8"/>
        <rect x="0" y="16" width="8" height="4" fill="#B8B8B8"/>
        <!-- Main fuselage -->
        <rect x="0" y="4" width="16" height="4" fill="{TEXT_PRIMARY}"/>
        <rect x="0" y="8" width="24" height="4" fill="{TEXT_PRIMARY}"/>
        <rect x="0" y="12" width="16" height="4" fill="{TEXT_PRIMARY}"/>
        <!-- Nose cannon -->
        <rect x="24" y="8" width="4" height="4" fill="{LIGHT}"/>
        <!-- Cockpit slit -->
        <rect x="10" y="8" width="6" height="4" fill="{BG}"/>
        <rect x="14" y="8" width="2" height="4" fill="#7A7A7A"/>
      </g>
    </g>
''')

# Left Swiss Spec-Sheet Content (clean & unobstructed)
parts.append(f'''    <!-- Left Swiss Spec-Sheet Content -->
    <g>
      <!-- Display Name Headline -->
      <text x="52" y="112" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">John Lloyd</text>
      <text x="52" y="168" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">D. Canoy</text>
      <rect x="266" y="133" width="10" height="35" fill="{LIGHT}" class="cursor-block"/>

      <!-- Sub-header -->
      <text x="52" y="200" class="mono" font-size="11.5" fill="#8E8E8E" letter-spacing="1.2">PHILIPPINES  //  @JohnLloydCanoy</text>

      <!-- Hairline divider -->
      <line x1="52" y1="222" x2="490" y2="222" stroke="#2D2D2D" stroke-width="1"/>
''')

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
    y = 248 + idx * 24
    parts.append(f'''      <g transform="translate(52, {y - 10})">{icon_svg}</g>
      <text x="74" y="{y}" class="mono" font-size="11" fill="{TEXT_KEY}" letter-spacing="0.8">{escape(key)}</text>
      <text x="132" y="{y}" class="mono" font-size="12" fill="{TEXT_SECONDARY}" letter-spacing="0.2">{escape(val)}</text>
''')

parts.append(f'''    </g>

    <!-- 1px outer frame -->
    <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" fill="none" stroke="{FRAME}" stroke-width="1"/>
  </g>
</svg>
''')

OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
OUT_SVG.write_text("".join(parts), encoding="utf-8")
light_static = sum(1 for r in range(ROWS) for c in range(COLS) if grid[r][c])
print(f"Static light cells: {light_static} / {COLS*ROWS} ({light_static/(COLS*ROWS)*100:.1f}%)")
print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")
