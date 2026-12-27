import math
import random
from collections import deque
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1200
HEIGHT = 420
CELL = 16
COLS = WIDTH // CELL  # 75
ROWS = math.ceil(HEIGHT / CELL)  # 27 (row 26 clipped cleanly at y=420)
LOOP_DURATION = 20.0  # seconds

OUT_SVG = Path(__file__).resolve().parent / "JohnLloydCanoy.svg"

# Deterministic RNG
rng = random.Random(20261227)

# Palette (monochrome Swiss / 1-bit, dark dominant)
BG = "#181818"
FRAME = "#2B2B2B"
LIGHT = "#E8E8E8"
LIGHT_MID = "#DFDFDF"
LIGHT_DITHER = "#CFCFCF"
TEXT_PRIMARY = "#F2F2F2"
TEXT_SECONDARY = "#DCDCDC"
TEXT_KEY = "#7A7A7A"
MINE_NUM = "#828282"

# Unit 1: Spaceship (upper & mid sky)
SHIP_X = 594
SHIP_NOSE_X = 622
LASER_SPEED = 940.0

# Unit 2: Rear Pivoting Heavy Artillery Cannon (fires high arcs over rifleman)
CANNON_PIVOT_X = 674
CANNON_PIVOT_Y = 404
CANNON_BARREL_LEN = 34.0
CANNON_SHOT_SPEED = 620.0

# Unit 3: Frontline 1-Bit Pixel Person with a Gun (bottom frontline)
RIFLE_PIVOT_X = 826
RIFLE_PIVOT_Y = 395
RIFLE_BARREL_LEN = 22.0
BULLET_SPEED = 860.0

# ---------------------------------------------------------------------------
# Sculpt 1-Bit White Tentacle Monster Boss (Core + 5 Articulated Tentacles)
# ---------------------------------------------------------------------------
REMNANT_CELLS = set()

core_spans = {
    3:  [(72, 72)],                # upper crown horn tip
    4:  [(70, 74)],                # horn base / brow crest
    5:  [(70, 74)],
    6:  [(70, 74)],
    7:  [(69, 74)],
    8:  [(68, 74)],                # fierce upper brow
    9:  [(68, 74)],
    10: [(68, 74)],
    11: [(68, 74)],
    12: [(68, 74)],
    13: [(68, 74)],                # main jaw / maw body
    14: [(68, 74)],
    15: [(68, 74)],
    16: [(68, 74)],
    17: [(69, 74)],
    18: [(70, 74)],
    19: [(70, 74)],
    20: [(71, 74)],
    21: [(72, 74)],                # lower spine ridge
    22: [(72, 72)],                # lower tail barb
}
for r, spans in core_spans.items():
    for c0, c1 in spans:
        for c in range(c0, c1 + 1):
            REMNANT_CELLS.add((c, r))
REMNANT_CELLS.discard((71, 4))
REMNANT_CELLS.discard((73, 4))


def paint_tentacle_path(waypoints):
    cells = set()
    for i in range(len(waypoints) - 1):
        c0, r0, th0 = waypoints[i]
        c1, r1, th1 = waypoints[i + 1]
        c, r = c0, r0
        while (c, r) != (c1, r1):
            dc, dr = c1 - c, r1 - r
            th = th0 if abs(c - c0) + abs(r - r0) < (abs(dc) + abs(dr)) else th1
            for dt in range(th):
                rr = r + dt
                if 0 <= c < COLS and 0 <= rr < ROWS:
                    cells.add((c, rr))
            if dc != 0 and abs(dc) >= abs(dr):
                c += 1 if dc > 0 else -1
            elif dr != 0:
                r += 1 if dr > 0 else -1
        for dt in range(th1):
            rr = r1 + dt
            if 0 <= c1 < COLS and 0 <= rr < ROWS:
                cells.add((c1, rr))
    return cells


tentacle_defs = [
    # T0: Upper Crown Tentacle
    [
        (70, 5, 3), (67, 5, 3), (65, 4, 3), (63, 3, 2),
        (61, 2, 2), (59, 1, 2), (57, 1, 2), (55, 2, 1),
        (53, 3, 1), (52, 4, 1), (53, 5, 1),
    ],
    # T1: Upper-Mid Whip Tentacle
    [
        (68, 8, 3), (66, 8, 2), (64, 9, 2), (62, 8, 2),
        (60, 7, 2), (58, 7, 2), (56, 8, 1), (54, 9, 1),
        (52, 8, 1), (50, 7, 1),
    ],
    # T2: Central Main Tentacle
    [
        (68, 12, 3), (66, 12, 3), (64, 13, 3), (62, 13, 2),
        (60, 12, 2), (58, 11, 2), (56, 12, 2), (54, 13, 2),
        (52, 13, 1), (50, 14, 1), (49, 15, 1),
    ],
    # T3: Lower-Mid Grasping Tentacle
    [
        (68, 16, 3), (66, 16, 3), (64, 17, 2), (62, 18, 2),
        (60, 19, 2), (58, 18, 2), (56, 17, 2), (54, 18, 1),
        (52, 19, 1), (52, 20, 1),
    ],
    # T4: Bottom Floor Crawler
    [
        (70, 19, 2), (67, 20, 2), (65, 21, 2), (63, 22, 2),
        (61, 23, 2), (59, 22, 2), (57, 23, 1), (56, 24, 1),
    ],
]

nubs_map = {
    0: [(66, 3), (62, 4), (58, 0)],
    1: [(65, 10), (59, 9), (55, 7)],
    2: [(65, 15), (61, 11), (57, 14), (55, 11)],
    3: [(65, 19), (59, 20), (55, 16)],
    4: [(66, 23), (62, 24), (58, 21)],
}

tentacle_owner = {}  # (c, r) -> tentacle index 0..4
TENTACLE_CELLS = set()
for t_idx, wp in enumerate(tentacle_defs):
    tc = paint_tentacle_path(wp)
    for nc, nr in nubs_map.get(t_idx, []):
        if any((nc + dc, nr + dr) in tc for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1))):
            tc.add((nc, nr))
    for cr in tc:
        if cr not in REMNANT_CELLS and cr not in tentacle_owner:
            tentacle_owner[cr] = t_idx
    TENTACLE_CELLS |= tc

ERODABLE_CELLS = TENTACLE_CELLS - REMNANT_CELLS
ALL_WHITE = REMNANT_CELLS | ERODABLE_CELLS
grid = [[(c, r) in ALL_WHITE for c in range(COLS)] for r in range(ROWS)]

# Strict 4-neighbor BFS from monster core across all 5 tentacles
bfs_dist = {}
q = deque()
for cr in sorted(REMNANT_CELLS):
    bfs_dist[cr] = 0
    q.append(cr)
while q:
    c, r = q.popleft()
    for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nc, nr = c + dc, r + dr
        if (nc, nr) in ALL_WHITE and (nc, nr) not in bfs_dist:
            bfs_dist[(nc, nr)] = bfs_dist[(c, r)] + 1
            q.append((nc, nr))
disconnected = ALL_WHITE - set(bfs_dist.keys())
assert not disconnected, f"Disconnected tentacle pixels: {sorted(disconnected)}"

# Precompute shoulder pivot, mid-joint pivot & base/tip partition per tentacle
tent_info = []
for k in range(5):
    k_cells = [cr for cr, ow in tentacle_owner.items() if ow == k]
    root_cells = [cr for cr in k_cells if bfs_dist[cr] == 1] or k_cells
    sc = sum(c for c, _ in root_cells) / len(root_cells)
    sr = sum(r for _, r in root_cells) / len(root_cells)
    max_b = max(bfs_dist[cr] for cr in k_cells)
    mid_b = max(2, max_b // 2)
    mid_cells = [cr for cr in k_cells if bfs_dist[cr] == mid_b] or k_cells
    mc = sum(c for c, _ in mid_cells) / len(mid_cells)
    mr = sum(r for _, r in mid_cells) / len(mid_cells)
    base_cells = sorted(cr for cr in k_cells if bfs_dist[cr] <= mid_b)
    tip_cells = sorted(cr for cr in k_cells if bfs_dist[cr] > mid_b)
    tent_info.append({
        "idx": k,
        "sx": round(sc * CELL + 12, 1),  # right/inner side of root cell near core
        "sy": round(sr * CELL + 8, 1),
        "mx": round(mc * CELL + 8, 1),
        "my": round(mr * CELL + 8, 1),
        "base": base_cells,
        "tip": tip_cells,
    })


def is_edge_light_cell(c, r):
    if not grid[r][c]:
        return False
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nc, nr = c + dc, r + dr
        if nc < 0 or nc >= COLS or nr < 0 or nr >= ROWS or not grid[nr][nc]:
            return True
    return False


def neighbors_count(c, r, cell_set):
    cnt = 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            if (c + dc, r + dr) in cell_set:
                cnt += 1
    return cnt


# ---------------------------------------------------------------------------
# Continuous Non-Stop Tug-of-War Simulation (0.0s -> 20.0s)
# ---------------------------------------------------------------------------
alive = set(ALL_WHITE)
cell_events = {cr: [] for cr in ERODABLE_CELLS}  # cr -> list[(t, bool)]
regrow_log = []  # list of timestamps where >=1 cell regrew


def kill_cell(cr, t):
    if cr in alive and cr in ERODABLE_CELLS:
        alive.remove(cr)
        cell_events[cr].append((t, False))
        return True
    return False


def grow_cell(cr, t):
    if cr not in alive and cr in ERODABLE_CELLS:
        alive.add(cr)
        cell_events[cr].append((t, True))
        return True
    return False


# Non-stop firing schedules across FULL 0.0s..20.0s (ZERO pauses!)
cannon_targets_cycle = [
    (968, 68,  42),  # T0 upper
    (984, 212, 44),  # T2 central root
    (1028, 114, 44), # T0/T1 roots
    (1040, 232, 44), # T2/T3 roots
    (992, 138, 42),  # T1/T2 mid
    (1036, 178, 44), # T2/T3 mid (high arc over rifleman)
]
cannon_times = [1.80, 5.10, 8.40, 11.70, 15.00, 18.30]
cannon_plan = []
for idx, (th, (tx, ty, rad_px)) in enumerate(zip(cannon_times, cannon_targets_cycle)):
    dx_p, dy_p = tx - CANNON_PIVOT_X, ty - CANNON_PIVOT_Y
    rad = math.atan2(dy_p, dx_p)
    mx = CANNON_PIVOT_X + CANNON_BARREL_LEN * math.cos(rad)
    my = CANNON_PIVOT_Y + CANNON_BARREL_LEN * math.sin(rad)
    dx, dy = tx - mx, ty - my
    dist = math.hypot(dx, dy)
    tf = th - dist / CANNON_SHOT_SPEED
    for x_chk in (804, 816, 828, 840, 856):
        y_line = CANNON_PIVOT_Y + dy_p * ((x_chk - CANNON_PIVOT_X) / dx_p)
        assert y_line < 372, f"Cannon shot {idx} clips rifleman at x={x_chk}: y={y_line:.1f}"
    cannon_plan.append({
        "idx": idx, "t_fire": tf, "t_hit": th, "tx": tx, "ty": ty,
        "mx": mx, "my": my, "dx": dx, "dy": dy, "angle_deg": math.degrees(rad), "radius": rad_px,
    })

# Spaceship: every ~0.60s across 0.45s -> 19.55s (33 shots!)
ship_times = [round(0.45 + i * 0.595, 2) for i in range(33) if 0.45 + i * 0.595 <= 19.55]
ship_pref_rows = [14, 8, 3, 12, 7, 2, 13, 8, 4, 11, 6, 13, 9, 5, 12, 8]

# Rifleman: every ~0.48s across 0.35s -> 19.55s (41 shots!)
rifle_times = [round(0.35 + i * 0.48, 2) for i in range(41) if 0.35 + i * 0.48 <= 19.55]
rifle_pref_rows = [24, 19, 23, 17, 22, 18, 23, 17, 21, 18, 22, 20, 17, 21, 18, 20]

# Normal slow regrowth ticks (every 0.45s from 0.80s to 14.75s)
slow_regrow_ticks = [round(0.80 + i * 0.45, 2) for i in range(32) if 0.80 + i * 0.45 < 14.95]
# Fast overdrive surge regrowth ticks (every 0.20s from 15.05s to 19.55s)
surge_regrow_ticks = [round(15.05 + i * 0.20, 2) for i in range(25) if 15.05 + i * 0.20 <= 19.60]

# Unified chronological event queue
sim_events = []
for cp in cannon_plan:
    sim_events.append((cp["t_hit"], 0, "cannon", cp))
for i, th in enumerate(ship_times):
    sim_events.append((th, 1, "ship", ship_pref_rows[i % len(ship_pref_rows)]))
for i, th in enumerate(rifle_times):
    sim_events.append((th, 2, "rifle", rifle_pref_rows[i % len(rifle_pref_rows)]))
for t in slow_regrow_ticks:
    sim_events.append((t, 3, "grow_slow", None))
for t in surge_regrow_ticks:
    sim_events.append((t, 4, "grow_surge", None))
sim_events.sort(key=lambda e: (e[0], e[1]))

ship_shots, rifle_shots, cannon_shots = [], [], []
min_tent_alive = len(ERODABLE_CELLS)
min_tent_t = 0.0

for t, _, kind, payload in sim_events:
    if kind == "cannon":
        cp = payload
        tx, ty, rad_px = cp["tx"], cp["ty"], cp["radius"]
        is_surge = t >= 15.0
        for cr in list(alive):
            if cr not in ERODABLE_CELLS:
                continue
            cx, cy = cr[0] * CELL + 8, cr[1] * CELL + 8
            eff_r = rad_px * (0.48 if is_surge else 1.0)
            if math.hypot(cx - tx, cy - ty) <= eff_r + rng.uniform(-4, 5):
                kill_cell(cr, t)
        cannon_shots.append(cp)

    elif kind == "ship":
        pref_r = payload
        is_surge = t >= 15.0
        cand = [(c, r) for (c, r) in alive if (c, r) in ERODABLE_CELLS and 0 <= r <= 15]
        if cand:
            on_row = [(c, r) for (c, r) in cand if r == pref_r]
            tc, tr = min(on_row, key=lambda cr: cr[0]) if on_row else min(cand, key=lambda cr: (abs(cr[1] - pref_r), cr[0]))
            max_bite = 1 if is_surge else 5
            bite = [
                (c, r) for (c, r) in list(alive)
                if (c, r) in ERODABLE_CELLS and abs(r - tr) <= 1 and tc <= c <= tc + (0 if is_surge else 1)
            ]
            for cr in bite[:max_bite]:
                kill_cell(cr, t)
        else:
            # All upper tentacles gone — keep firing straight at monster's upper brow!
            tc, tr = 68, (pref_r if 8 <= pref_r <= 14 else 10)
        tx = tc * CELL
        dist = tx - SHIP_NOSE_X
        t_fire = max(0.02, t - dist / LASER_SPEED)
        ship_shots.append({
            "idx": len(ship_shots), "t_fire": t_fire, "t_hit": t,
            "row": tr, "col": tc, "target_x": tx, "dist": dist,
        })

    elif kind == "rifle":
        pref_r = payload
        is_surge = t >= 15.0
        cand = [(c, r) for (c, r) in alive if (c, r) in ERODABLE_CELLS and 16 <= r <= 26]
        if cand:
            on_row = [(c, r) for (c, r) in cand if r == pref_r]
            tc, tr = min(on_row, key=lambda cr: cr[0]) if on_row else min(cand, key=lambda cr: (abs(cr[1] - pref_r), cr[0]))
            max_bite = 1 if is_surge else 5
            bite = [
                (c, r) for (c, r) in list(alive)
                if (c, r) in ERODABLE_CELLS and abs(r - tr) <= 1 and tc <= c <= tc + (0 if is_surge else 1)
            ]
            for cr in bite[:max_bite]:
                kill_cell(cr, t)
        else:
            # All lower tentacles gone — keep peppering monster's lower jaw/body!
            tc, tr = 69, (pref_r if 16 <= pref_r <= 19 else 17)
        tx, ty = tc * CELL + 8, tr * CELL + 8
        dx_r, dy_r = tx - RIFLE_PIVOT_X, ty - RIFLE_PIVOT_Y
        rad = math.atan2(dy_r, dx_r)
        mx = RIFLE_PIVOT_X + RIFLE_BARREL_LEN * math.cos(rad)
        my = RIFLE_PIVOT_Y + RIFLE_BARREL_LEN * math.sin(rad)
        dx, dy = tx - mx, ty - my
        t_fire = max(0.02, t - math.hypot(dx, dy) / BULLET_SPEED)
        rifle_shots.append({
            "idx": len(rifle_shots), "t_fire": t_fire, "t_hit": t,
            "row": tr, "col": tc, "tx": tx, "ty": ty,
            "mx": mx, "my": my, "dx": dx, "dy": dy, "angle_deg": math.degrees(rad),
        })

    elif kind == "grow_slow":
        # Continuous slow connected regrowth (2 cells per tick — ~3x slower than 3-unit fire!)
        frontier = [
            cr for cr in (ERODABLE_CELLS - alive)
            if any((cr[0] + dc, cr[1] + dr) in alive for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        ]
        if frontier:
            frontier.sort(key=lambda cr: (bfs_dist[cr], rng.random()))
            grew = 0
            for cr in frontier[:2]:
                if grow_cell(cr, t):
                    grew += 1
            if grew:
                regrow_log.append(t)

    elif kind == "grow_surge":
        # Overdrive rage surge: expand all connected dark frontier cells outward rapidly!
        frontier = [
            cr for cr in (ERODABLE_CELLS - alive)
            if any((cr[0] + dc, cr[1] + dr) in alive for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)))
        ]
        grew = 0
        for cr in frontier:
            if grow_cell(cr, t):
                grew += 1
        if grew:
            regrow_log.append(t)

    if 13.0 <= t <= 15.2:
        tent_alive = len(alive & ERODABLE_CELLS)
        if tent_alive < min_tent_alive:
            min_tent_alive = tent_alive
            min_tent_t = t

# Seamless final wrap: any tentacle cells still dark after t=19.60 recover cleanly by t=19.78
leftover = sorted(ERODABLE_CELLS - alive)
for cr in leftover:
    grow_cell(cr, 19.68 + rng.uniform(0.0, 0.08))
if leftover:
    regrow_log.append(19.70)

# Strict invariants verification
assert alive == ALL_WHITE, f"Wrap mismatch: {len(alive)} vs {len(ALL_WHITE)}"
climax_ratio = min_tent_alive / len(ERODABLE_CELLS)
max_ship_gap = max(ship_times[i + 1] - ship_times[i] for i in range(len(ship_times) - 1))
max_rifle_gap = max(rifle_times[i + 1] - rifle_times[i] for i in range(len(rifle_times) - 1))
max_cannon_gap = max(cannon_times[i + 1] - cannon_times[i] for i in range(len(cannon_times) - 1))
assert max_ship_gap <= 0.80, f"Ship gap too big: {max_ship_gap}"
assert max_rifle_gap <= 0.65, f"Rifle gap too big: {max_rifle_gap}"
assert max_cannon_gap <= 3.50, f"Cannon gap too big: {max_cannon_gap}"
assert climax_ratio <= 0.25, f"Tentacles didn't shrink enough at climax: {climax_ratio:.1%} at t={min_tent_t:.2f}s"
# Verify continuous recovery (at least 1 regrow in every 2.0s window across 1.0..19.5s)
for w0 in [1.0, 3.0, 5.0, 7.0, 9.0, 11.0, 13.0, 15.0, 17.0]:
    assert any(w0 <= rt < w0 + 2.0 for rt in regrow_log), f"Recovery paused in [{w0}, {w0+2.0})s"

# Quantize multi-transition cell timelines into shared CSS classes for compact SVG
cell_class_map = {}
class_timings = {}  # tuple[(t_q, state)] -> cls_name
for cr in sorted(ERODABLE_CELLS):
    raw = cell_events[cr]
    # Remove redundant consecutive same-state events & quantize to 0.12s
    clean = []
    cur_state = True  # all cells start WHITE at t=0.0
    for t_ev, st in raw:
        tq = round(max(0.08, min(19.76, t_ev)) / 0.12) * 0.12
        tq = round(tq, 2)
        if st == cur_state:
            continue
        if clean and tq <= clean[-1][0] + 0.10:
            # Drop ultra-rapid flicker inside single quantization bin
            clean.pop()
            cur_state = not cur_state
            continue
        clean.append((tq, st))
        cur_state = st
    # Ensure cell ends WHITE at loop wrap
    if not cur_state:
        clean.append((19.78, True))
    key = tuple(clean)
    if key not in class_timings:
        class_timings[key] = f"tc-{len(class_timings)}"
    cell_class_map[cr] = class_timings[key]

print(
    f"Non-stop boss verified ({LOOP_DURATION:.1f}s): {len(ERODABLE_CELLS)} tentacle cells, "
    f"climax={min_tent_alive} ({climax_ratio:.1%} at t={min_tent_t:.2f}s), "
    f"{len(ship_shots)} ship / {len(rifle_shots)} rifle / {len(cannon_shots)} cannon shots, "
    f"regrow ticks={len(regrow_log)}, anim classes={len(class_timings)}, leftover wrapped={len(leftover)}"
)


def pct(t_sec, dur=LOOP_DURATION):
    return f"{(t_sec / dur) * 100.0:.2f}%"


def ship_ty(row):
    return row * CELL - 2


def build_css_keyframes():
    css = []

    # 1. Shared multi-transition tentacle cell animations (compact 1-line rules)
    for ev_tuple, cls in class_timings.items():
        stops = ["0%{opacity:1}"]
        for t_ev, st in ev_tuple:
            if not st:
                stops.append(f"{pct(max(0.01, t_ev-0.01))}{{opacity:1}}")
                stops.append(f"{pct(min(19.98, t_ev+0.05))}{{opacity:0}}")
            else:
                stops.append(f"{pct(t_ev)}{{opacity:0}}")
                stops.append(f"{pct(min(19.96, t_ev+0.10))}{{opacity:0.48}}")
                stops.append(f"{pct(min(19.98, t_ev+0.20))}{{opacity:1}}")
        stops.append("100%{opacity:1}")
        css.append(f"@keyframes {cls}{{{' '.join(stops)}}}.{cls}{{animation:{cls} {LOOP_DURATION:.1f}s linear infinite}}")

    # 2. Articulated Tentacle Swaying & Whipping (4.0s & 5.0s exact divisors of 20.0s!)
    sway_cfg = [
        # (dur, base_amp_deg, tip_amp_deg, delay_base, delay_tip)
        (4.0,  2.1,  2.9,  0.0, -0.7),
        (5.0, -1.8, -2.6, -1.2, -2.0),
        (4.0,  1.6,  2.4, -2.0, -2.6),
        (5.0,  2.0, -2.8, -0.6, -1.4),
        (4.0, -1.5, -2.2, -1.5, -2.2),
    ]
    for k, (dur, b_amp, t_amp, bd, td) in enumerate(sway_cfg):
        ti = tent_info[k]
        css.append(
            f"@keyframes tb-{k}{{0%,100%{{transform:rotate({-b_amp:.1f}deg)}}50%{{transform:rotate({b_amp:.1f}deg)}}}}"
            f".tent-base-{k}{{transform-origin:{ti['sx']}px {ti['sy']}px;animation:tb-{k} {dur:.1f}s ease-in-out {bd:.1f}s infinite}}"
        )
        css.append(
            f"@keyframes tt-{k}{{0%,100%{{transform:rotate({-t_amp:.1f}deg)}}50%{{transform:rotate({t_amp:.1f}deg)}}}}"
            f".tent-tip-{k}{{transform-origin:{ti['mx']}px {ti['my']}px;animation:tt-{k} {dur:.1f}s ease-in-out {td:.1f}s infinite}}"
        )

    # 3. Monster eye rage telegraph & ominous core breathing
    css.append(
        f"@keyframes eyeRage{{0%,{pct(13.8)}{{opacity:0.85}}{pct(14.3)}{{opacity:1}}"
        f"{pct(14.55)}{{opacity:0.30}}{pct(14.8)}{{opacity:1}}{pct(15.05)}{{opacity:0.35}}"
        f"{pct(15.4)},100%{{opacity:0.85}}}}.monster-pupil{{animation:eyeRage {LOOP_DURATION:.1f}s linear infinite}}"
    )
    css.append("@keyframes coreBreath{0%,100%{transform:translateX(0px)}50%{transform:translateX(-2px)}}.monster-face{animation:coreBreath 4.0s ease-in-out infinite}")

    # 4. Spaceship continuous patrol
    ship_kf = [(0.0, ship_ty(ship_shots[0]["row"]))]
    prev_r, prev_t = ship_shots[0]["row"], 0.0
    for s in ship_shots:
        ty = ship_ty(s["row"])
        t_arr = max(prev_t, s["t_fire"] - 0.03)
        t_dep = max(prev_t, t_arr - min(0.24, max(0.12, abs(s["row"] - prev_r) * 0.024 + 0.10)))
        if s["row"] != prev_r:
            if t_dep > ship_kf[-1][0] + 0.01:
                ship_kf.append((t_dep, ship_ty(prev_r)))
            if t_arr > ship_kf[-1][0] + 0.01:
                ship_kf.append((t_arr, ty))
        t_hold = min(LOOP_DURATION - 0.08, s["t_fire"] + 0.04)
        if t_hold > ship_kf[-1][0] + 0.01:
            ship_kf.append((t_hold, ty))
        prev_r, prev_t = s["row"], t_hold
    ship_kf.append((LOOP_DURATION, ship_ty(ship_shots[0]["row"])))
    css.append("@keyframes shipMove{" + " ".join(f"{pct(t)}{{transform:translateY({y}px)}}" for t, y in ship_kf) + "}")
    css.append("@keyframes thrust{0%,100%{opacity:0.9;transform:scaleX(1)}50%{opacity:0.35;transform:scaleX(0.55)}}")

    # 5. Spaceship lasers & sparks
    for s in ship_shots:
        i, tf, th, dx = s["idx"], s["t_fire"], s["t_hit"], s["dist"]
        css.append(
            f"@keyframes ss-{i}{{0%,{pct(max(0,tf-0.01))}{{opacity:0;transform:translateX(0px)}}"
            f"{pct(tf)}{{opacity:1;transform:translateX(0px)}}{pct(th)}{{opacity:1;transform:translateX({dx}px)}}"
            f"{pct(min(19.99,th+0.01))},100%{{opacity:0;transform:translateX({dx}px)}}}}"
            f".ss-{i}{{animation:ss-{i} {LOOP_DURATION:.1f}s linear infinite}}"
        )
        css.append(
            f"@keyframes sp-{i}{{0%,{pct(max(0,th-0.01))}{{opacity:0}}{pct(th)}{{opacity:1}}"
            f"{pct(min(19.99,th+0.18))},100%{{opacity:0}}}}"
            f".sp-{i}{{animation:sp-{i} {LOOP_DURATION:.1f}s linear infinite}}"
        )

    # 6. Rear Heavy Cannon aiming, recoil, charge, shots & shockwaves (6 continuous blasts)
    aim_kf = [(0.0, cannon_shots[0]["angle_deg"])]
    for idx, cp in enumerate(cannon_shots):
        ang, tf = cp["angle_deg"], cp["t_fire"]
        if idx > 0:
            prev_cp = cannon_shots[idx - 1]
            aim_kf.append((prev_cp["t_hit"] + 0.30, prev_cp["angle_deg"]))
            aim_kf.append((min(tf - 0.50, prev_cp["t_hit"] + 1.25), ang))
        aim_kf.append((tf + 0.25, ang))
    aim_kf.append((LOOP_DURATION, cannon_shots[0]["angle_deg"]))
    css.append("@keyframes cannonAim{" + " ".join(f"{pct(t)}{{transform:rotate({a:.1f}deg)}}" for t, a in aim_kf) + "}.cannon-aim{transform-origin:0px 0px;animation:cannonAim 20.0s ease-in-out infinite}")

    rec_kf, ch_kf = [(0.0, 0)], [(0.0, 0.0)]
    for cp in cannon_shots:
        tf = cp["t_fire"]
        rec_kf.extend([(tf - 0.01, 0), (tf + 0.04, -5), (tf + 0.32, 0)])
        ch_kf.extend([(tf - 0.55, 0.0), (tf - 0.42, 0.55), (tf - 0.28, 0.25), (tf - 0.14, 0.90), (tf - 0.01, 1.0), (tf + 0.04, 0.0)])
    rec_kf.append((LOOP_DURATION, 0))
    ch_kf.append((LOOP_DURATION, 0.0))
    css.append("@keyframes cannonRecoil{" + " ".join(f"{pct(t)}{{transform:translateX({x}px)}}" for t, x in rec_kf) + "}.cannon-recoil{animation:cannonRecoil 20.0s ease-out infinite}")
    css.append("@keyframes cannonCharge{" + " ".join(f"{pct(t)}{{opacity:{op:.2f}}}" for t, op in ch_kf) + "}.cannon-charge{animation:cannonCharge 20.0s linear infinite}")

    for cp in cannon_shots:
        k, tf, th, dx, dy = cp["idx"], cp["t_fire"], cp["t_hit"], cp["dx"], cp["dy"]
        tx, ty = cp["tx"], cp["ty"]
        css.append(
            f"@keyframes cs-{k}{{0%,{pct(tf-0.01)}{{opacity:0;transform:translate(0px,0px)}}"
            f"{pct(tf)}{{opacity:1;transform:translate(0px,0px)}}{pct(th)}{{opacity:1;transform:translate({dx:.0f}px,{dy:.0f}px)}}"
            f"{pct(th+0.01)},100%{{opacity:0;transform:translate({dx:.0f}px,{dy:.0f}px)}}}}"
            f".cs-{k}{{animation:cs-{k} 20.0s linear infinite}}"
        )
        css.append(
            f"@keyframes cb-{k}{{0%,{pct(th-0.01)}{{opacity:0}}{pct(th)}{{opacity:1}}"
            f"{pct(th+0.20)}{{opacity:0.7}}{pct(th+0.48)},100%{{opacity:0}}}}"
            f".cb-{k}{{animation:cb-{k} 20.0s linear infinite}}"
        )
        css.append(
            f"@keyframes cr-{k}{{0%,{pct(th-0.01)}{{opacity:0;transform:scale(0.7)}}"
            f"{pct(th+0.01)}{{opacity:0.95;transform:scale(0.85)}}{pct(th+0.48)},100%{{opacity:0;transform:scale(1.22)}}}}"
            f".cr-{k}{{transform-origin:{tx}px {ty}px;animation:cr-{k} 20.0s ease-out infinite}}"
        )

    # 7. Frontline Rifleman continuous rapid aiming, recoil, muzzle flash, tracers & sparks
    raim_kf = [(0.0, rifle_shots[0]["angle_deg"])]
    rrec_kf, rmuz_kf = [(0.0, 0)], [(0.0, 0.0)]
    prev_t = 0.0
    for rs in rifle_shots:
        ang, tf, th = rs["angle_deg"], rs["t_fire"], rs["t_hit"]
        t_arr = max(prev_t, tf - 0.03)
        t_dep = max(prev_t, t_arr - 0.14)
        if t_dep > raim_kf[-1][0] + 0.01:
            raim_kf.append((t_dep, raim_kf[-1][1]))
        if t_arr > raim_kf[-1][0] + 0.01:
            raim_kf.append((t_arr, ang))
        raim_kf.append((min(19.95, th + 0.03), ang))
        prev_t = min(19.95, th + 0.03)
        rrec_kf.extend([(max(0.01, tf - 0.01), 0), (tf + 0.02, -3), (min(19.98, tf + 0.12), 0)])
        rmuz_kf.extend([(max(0.01, tf - 0.01), 0.0), (tf, 1.0), (min(19.98, tf + 0.08), 0.0)])

        i, dx, dy = rs["idx"], rs["dx"], rs["dy"]
        css.append(
            f"@keyframes rs-{i}{{0%,{pct(max(0,tf-0.01))}{{opacity:0;transform:translate(0px,0px)}}"
            f"{pct(tf)}{{opacity:1;transform:translate(0px,0px)}}{pct(th)}{{opacity:1;transform:translate({dx:.0f}px,{dy:.0f}px)}}"
            f"{pct(min(19.99,th+0.01))},100%{{opacity:0;transform:translate({dx:.0f}px,{dy:.0f}px)}}}}"
            f".rs-{i}{{animation:rs-{i} 20.0s linear infinite}}"
        )
        css.append(
            f"@keyframes rp-{i}{{0%,{pct(max(0,th-0.01))}{{opacity:0}}{pct(th)}{{opacity:1}}"
            f"{pct(min(19.99,th+0.16))},100%{{opacity:0}}}}"
            f".rp-{i}{{animation:rp-{i} 20.0s linear infinite}}"
        )
    raim_kf.append((LOOP_DURATION, rifle_shots[0]["angle_deg"]))
    rrec_kf.append((LOOP_DURATION, 0))
    rmuz_kf.append((LOOP_DURATION, 0.0))
    css.append("@keyframes rifleAim{" + " ".join(f"{pct(t)}{{transform:rotate({a:.1f}deg)}}" for t, a in raim_kf) + "}.rifle-aim{transform-origin:0px 0px;animation:rifleAim 20.0s ease-out infinite}")
    css.append("@keyframes rifleRecoil{" + " ".join(f"{pct(t)}{{transform:translateX({x}px)}}" for t, x in rrec_kf) + "}.rifle-recoil{animation:rifleRecoil 20.0s ease-out infinite}")
    css.append("@keyframes rifleMuzzle{" + " ".join(f"{pct(t)}{{opacity:{op:.2f}}}" for t, op in rmuz_kf) + "}.rifle-muzzle{animation:rifleMuzzle 20.0s linear infinite}")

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
    .sans{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Helvetica Neue',Arial,sans-serif}}
    .mono{{font-family:'SFMono-Regular',Consolas,'Liberation Mono',Menlo,'Courier New',monospace}}
    @keyframes blink{{0%,48%{{opacity:1}}50%,98%{{opacity:0}}100%{{opacity:1}}}}
    .cursor-block{{animation:blink 1.15s steps(1,end) infinite}}
    .ship{{animation:shipMove {LOOP_DURATION:.1f}s ease-in-out infinite}}
    .thruster{{transform-origin:0px 10px;animation:thrust 0.18s steps(2,end) infinite}}
    {dynamic_css}
  </style>

  <g clip-path="url(#canvasClip)">
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="{BG}"/>
''')

# Subtle background grid dots
dot_elems = []
for r in range(1, ROWS, 2):
    y = r * CELL + 8
    for c in range(2, COLS, 2):
        op = "0.24" if c >= 37 else "0.10"
        dot_elems.append(f'<circle cx="{c * CELL + 8}" cy="{y}" r="0.9" fill="#3A3A3A" opacity="{op}"/>')
parts.append('    <g>\n      ' + "\n      ".join(dot_elems) + '\n    </g>\n')

# Permanent Monster Core body blocks
core_rects = []
for (c, r) in sorted(REMNANT_CELLS):
    rv = rng.random()
    fill = LIGHT_DITHER if (is_edge_light_cell(c, r) and rv < 0.20) else (LIGHT_MID if rv < 0.18 else LIGHT)
    core_rects.append(f'<rect x="{c * CELL}" y="{r * CELL}" width="{CELL}" height="{CELL}" fill="{fill}"/>')
parts.append('    <!-- Monster head & body core -->\n    <g>\n      ' + "\n      ".join(core_rects) + '\n    </g>\n')

# 1-Bit Pixel Monster Face
parts.append(f'''    <!-- Monster menacing 1-bit pixel face -->
    <g class="monster-face">
      <rect x="1102" y="148" width="28" height="20" fill="{BG}"/>
      <rect x="1102" y="144" width="12" height="6" fill="{LIGHT}"/>
      <rect x="1120" y="144" width="12" height="6" fill="{BG}"/>
      <rect x="1106" y="156" width="8" height="8" fill="{TEXT_PRIMARY}" class="monster-pupil"/>
      <rect x="1146" y="136" width="22" height="16" fill="{BG}"/>
      <rect x="1148" y="142" width="6" height="6" fill="{TEXT_PRIMARY}" class="monster-pupil"/>
      <rect x="1132" y="122" width="12" height="10" fill="{BG}"/>
      <rect x="1134" y="125" width="4" height="4" fill="{TEXT_PRIMARY}" class="monster-pupil"/>
      <rect x="1100" y="210" width="84" height="30" fill="{BG}"/>
      <rect x="1098" y="214" width="6" height="22" fill="{BG}"/>
      <rect x="1104" y="210" width="6" height="10" fill="{LIGHT}"/>
      <rect x="1116" y="210" width="8" height="14" fill="{TEXT_PRIMARY}"/>
      <rect x="1130" y="210" width="6" height="9" fill="{LIGHT}"/>
      <rect x="1142" y="210" width="8" height="13" fill="{TEXT_PRIMARY}"/>
      <rect x="1156" y="210" width="6" height="10" fill="{LIGHT}"/>
      <rect x="1168" y="210" width="8" height="12" fill="{TEXT_PRIMARY}"/>
      <rect x="1110" y="230" width="6" height="10" fill="{LIGHT}"/>
      <rect x="1123" y="227" width="7" height="13" fill="{TEXT_PRIMARY}"/>
      <rect x="1136" y="231" width="6" height="9" fill="{LIGHT}"/>
      <rect x="1149" y="228" width="7" height="12" fill="{TEXT_PRIMARY}"/>
      <rect x="1162" y="230" width="6" height="10" fill="{LIGHT}"/>
    </g>
''')

# Five Articulated Moving Tentacles (nested base -> mid-joint tip, 0.4px bleed prevents rotation seams)
parts.append('    <!-- Five articulated moving & regrowing tentacles -->\n')
for ti in tent_info:
    k = ti["idx"]
    parts.append(f'    <g class="tent-base-{k}">\n')
    for (c, r) in ti["base"]:
        rv = rng.random()
        fill = LIGHT_DITHER if (is_edge_light_cell(c, r) and rv < 0.28) else (LIGHT_MID if rv < 0.22 else LIGHT)
        parts.append(f'      <rect x="{c*CELL-0.2:.1f}" y="{r*CELL-0.2:.1f}" width="16.4" height="16.4" fill="{fill}" class="{cell_class_map[(c, r)]}"/>\n')
    parts.append(f'      <g class="tent-tip-{k}">\n')
    for (c, r) in ti["tip"]:
        rv = rng.random()
        fill = LIGHT_DITHER if (is_edge_light_cell(c, r) and rv < 0.28) else (LIGHT_MID if rv < 0.22 else LIGHT)
        parts.append(f'        <rect x="{c*CELL-0.2:.1f}" y="{r*CELL-0.2:.1f}" width="16.4" height="16.4" fill="{fill}" class="{cell_class_map[(c, r)]}"/>\n')
    parts.append('      </g>\n    </g>\n')

# Sparse Minesweeper neighbor counts strictly bordering monster core
mine_elems = []
for r in range(ROWS):
    for c in range(66, COLS):
        if (c, r) in ALL_WHITE:
            continue
        cnt = neighbors_count(c, r, REMNANT_CELLS)
        if cnt > 0:
            mine_elems.append(f'<text x="{c*CELL+8}" y="{r*CELL+11.2:.1f}" class="mono" font-size="9" fill="{MINE_NUM}" text-anchor="middle">{cnt}</text>')
parts.append('    <g>\n      ' + "\n      ".join(mine_elems) + '\n    </g>\n')

# Atmospheric ASCII glyphs
ascii_elems = []
ascii_pool = ["#", "+", "*", "/", "=", ":", "-", ".", "0", "1", "J", "L", "D", "C"]
for r in range(1, ROWS - 1):
    for c in range(41, 51):
        if rng.random() < 0.13:
            ch = rng.choice(ascii_pool)
            ascii_elems.append(f'<text x="{c*CELL+8}" y="{r*CELL+11.2:.1f}" class="mono" font-size="9.5" fill="#525252" opacity="{rng.uniform(0.14,0.32):.2f}" text-anchor="middle">{escape(ch)}</text>')
parts.append('    <g>\n      ' + "\n      ".join(ascii_elems) + '\n    </g>\n')

# Technical Swiss crosshairs
cross_elems = [f'<path d="M{cx-4} {cy}h8M{cx} {cy-4}v8" stroke="#303030" stroke-width="1"/>' for cx, cy in [(548, 64), (548, 356), (648, 28), (748, 28)]]
parts.append('    <g>\n      ' + "\n      ".join(cross_elems) + '\n    </g>\n')

# Spaceship lasers & sparks
sshot_elems, sspark_elems = [], []
for s in ship_shots:
    i, ly = s["idx"], s["row"] * CELL + 6.5
    sshot_elems.append(f'<g class="ss-{i}"><rect x="{SHIP_NOSE_X-6}" y="{ly:.1f}" width="6" height="3" fill="#8C8C8C"/><rect x="{SHIP_NOSE_X}" y="{ly:.1f}" width="18" height="3" fill="{TEXT_PRIMARY}"/></g>')
    tx, ty = s["target_x"], s["row"] * CELL
    sspark_elems.append(f'<g class="sp-{i}"><rect x="{tx+0.5}" y="{ty+0.5}" width="15" height="15" fill="none" stroke="{TEXT_PRIMARY}" stroke-width="1.2"/><rect x="{tx-4}" y="{ty+3}" width="3" height="3" fill="#EAEAEA"/><rect x="{tx+6}" y="{ty-3}" width="3" height="3" fill="#9E9E9E"/></g>')
parts.append('    <g>\n      ' + "\n      ".join(sshot_elems) + '\n    </g>\n')
parts.append('    <g>\n      ' + "\n      ".join(sspark_elems) + '\n    </g>\n')

# Rifleman tracers & sparks
rshot_elems, rspark_elems = [], []
for rs in rifle_shots:
    i = rs["idx"]
    rshot_elems.append(f'<g class="rs-{i}"><rect x="{rs["mx"]:.1f}" y="{rs["my"]-1:.1f}" width="8" height="2" fill="{TEXT_PRIMARY}" transform="rotate({rs["angle_deg"]:.1f} {rs["mx"]:.1f} {rs["my"]:.1f})"/></g>')
    tx, ty = rs["tx"], rs["ty"]
    rspark_elems.append(f'<g class="rp-{i}"><rect x="{tx-5:.0f}" y="{ty-5:.0f}" width="10" height="10" fill="none" stroke="{LIGHT}" stroke-width="1.2"/><rect x="{tx-8:.0f}" y="{ty-1:.0f}" width="3" height="2" fill="{TEXT_PRIMARY}"/></g>')
parts.append('    <g>\n      ' + "\n      ".join(rshot_elems) + '\n    </g>\n')
parts.append('    <g>\n      ' + "\n      ".join(rspark_elems) + '\n    </g>\n')

# Heavy cannon projectiles & shockwaves
cshot_elems, cblast_elems = [], []
for cp in cannon_shots:
    k, mx, my, ang = cp["idx"], cp["mx"], cp["my"], cp["angle_deg"]
    tx, ty = cp["tx"], cp["ty"]
    cshot_elems.append(f'<g class="cs-{k}"><g transform="translate({mx:.1f},{my:.1f}) rotate({ang:.1f})"><rect x="-26" y="-2.5" width="7" height="5" fill="#666666"/><rect x="-17" y="-3.5" width="9" height="7" fill="#A0A0A0"/><rect x="-6" y="-5" width="12" height="10" fill="{TEXT_PRIMARY}"/></g></g>')
    cblast_elems.append(
        f'<g class="cr-{k}"><rect x="{tx-44}" y="{ty-44}" width="88" height="88" fill="none" stroke="{TEXT_PRIMARY}" stroke-width="2"/></g>'
        f'<g class="cb-{k}"><rect x="{tx-30}" y="{ty-30}" width="60" height="60" fill="none" stroke="{LIGHT}" stroke-width="1.5"/>'
        f'<rect x="{tx-52}" y="{ty-16}" width="4" height="4" fill="{TEXT_PRIMARY}"/><rect x="{tx-54}" y="{ty+18}" width="4" height="4" fill="#B8B8B8"/>'
        f'<rect x="{tx-28}" y="{ty-48}" width="4" height="4" fill="#DCDCDC"/><rect x="{tx+22}" y="{ty-46}" width="4" height="4" fill="#A8A8A8"/>'
        f'<rect x="{tx+46}" y="{ty-14}" width="4" height="4" fill="{TEXT_PRIMARY}"/><rect x="{tx+48}" y="{ty+20}" width="4" height="4" fill="#B8B8B8"/></g>'
    )
parts.append('    <g>\n      ' + "\n      ".join(cshot_elems) + '\n    </g>\n')
parts.append('    <g>\n      ' + "\n      ".join(cblast_elems) + '\n    </g>\n')

# Unit 2: Rear Pivoting Heavy Artillery Cannon
parts.append(f'''    <!-- Unit 2: Rear pivoting heavy cannon -->
    <g>
      <g transform="translate({CANNON_PIVOT_X},{CANNON_PIVOT_Y})">
        <g class="cannon-aim"><g class="cannon-recoil">
          <rect x="-4" y="-6" width="38" height="12" fill="{TEXT_PRIMARY}"/>
          <rect x="6" y="-8" width="12" height="2" fill="#BDBDBD"/><rect x="6" y="6" width="12" height="2" fill="#BDBDBD"/>
          <rect x="28" y="-7" width="6" height="14" fill="{LIGHT}"/>
          <rect x="22" y="-2" width="4" height="4" fill="{BG}"/><rect x="31" y="-4" width="3" height="8" fill="{BG}"/>
          <g class="cannon-charge" transform="translate({CANNON_BARREL_LEN:.0f},0)">
            <rect x="-4" y="-4" width="8" height="8" fill="{TEXT_PRIMARY}"/>
            <rect x="-9" y="-1" width="18" height="2" fill="#A8A8A8"/><rect x="-1" y="-9" width="2" height="18" fill="#A8A8A8"/>
          </g>
        </g></g>
      </g>
      <rect x="652" y="407" width="44" height="12" fill="#B8B8B8"/>
      <rect x="658" y="400" width="32" height="7" fill="#DCDCDC"/>
      <rect x="668" y="398" width="12" height="6" fill="{TEXT_PRIMARY}"/>
      <rect x="672" y="402" width="4" height="4" fill="{BG}"/>
      <rect x="658" y="411" width="8" height="4" fill="{BG}"/><rect x="670" y="411" width="8" height="4" fill="{BG}"/><rect x="682" y="411" width="8" height="4" fill="{BG}"/>
    </g>
''')

# Unit 3: Frontline 1-Bit Pixel Person with a Gun
parts.append(f'''    <!-- Unit 3: 1-bit pixel person with a gun -->
    <g>
      <rect x="818" y="381" width="9" height="8" fill="{TEXT_PRIMARY}"/><rect x="823" y="383" width="4" height="2" fill="{BG}"/>
      <rect x="813" y="391" width="4" height="10" fill="#8C8C8C"/>
      <rect x="817" y="390" width="10" height="15" fill="{LIGHT}"/><rect x="817" y="401" width="10" height="2" fill="#7A7A7A"/>
      <rect x="816" y="405" width="4" height="11" fill="#D4D4D4"/><rect x="815" y="416" width="6" height="3" fill="{TEXT_PRIMARY}"/>
      <rect x="824" y="405" width="4" height="11" fill="#D4D4D4"/><rect x="824" y="416" width="6" height="3" fill="{TEXT_PRIMARY}"/>
      <g transform="translate({RIFLE_PIVOT_X},{RIFLE_PIVOT_Y})">
        <g class="rifle-aim"><g class="rifle-recoil">
          <rect x="-4" y="0" width="10" height="3" fill="#DCDCDC"/>
          <rect x="-5" y="-2" width="5" height="4" fill="#9E9E9E"/>
          <rect x="0" y="-3" width="12" height="4" fill="{TEXT_PRIMARY}"/>
          <rect x="5" y="1" width="3" height="4" fill="#8A8A8A"/>
          <rect x="12" y="-2" width="10" height="2" fill="{TEXT_PRIMARY}"/>
          <g class="rifle-muzzle" transform="translate({RIFLE_BARREL_LEN:.0f},-1)">
            <rect x="0" y="-1" width="8" height="2" fill="{TEXT_PRIMARY}"/>
            <rect x="2" y="-4" width="2" height="8" fill="#DCDCDC"/><rect x="5" y="-2" width="2" height="4" fill="#A0A0A0"/>
          </g>
        </g></g>
      </g>
    </g>
''')

# Unit 1: Patrolling 1-bit pixel spaceship
parts.append(f'''    <!-- Unit 1: Patrolling 1-bit pixel spaceship -->
    <g transform="translate({SHIP_X},0)">
      <g class="ship">
        <g class="thruster"><rect x="-6" y="8" width="6" height="4" fill="#C8C8C8"/><rect x="-11" y="9" width="5" height="2" fill="#6E6E6E"/></g>
        <rect x="0" y="0" width="8" height="4" fill="#B8B8B8"/><rect x="0" y="16" width="8" height="4" fill="#B8B8B8"/>
        <rect x="0" y="4" width="16" height="4" fill="{TEXT_PRIMARY}"/><rect x="0" y="8" width="24" height="4" fill="{TEXT_PRIMARY}"/><rect x="0" y="12" width="16" height="4" fill="{TEXT_PRIMARY}"/>
        <rect x="24" y="8" width="4" height="4" fill="{LIGHT}"/>
        <rect x="10" y="8" width="6" height="4" fill="{BG}"/><rect x="14" y="8" width="2" height="4" fill="#7A7A7A"/>
      </g>
    </g>
''')

# Left Swiss Spec-Sheet Content
parts.append(f'''    <!-- Left Swiss Spec-Sheet Content -->
    <g>
      <text x="52" y="112" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">John Lloyd</text>
      <text x="52" y="168" class="sans" font-size="52" font-weight="600" letter-spacing="-1.6" fill="{TEXT_PRIMARY}">D. Canoy</text>
      <rect x="266" y="133" width="10" height="35" fill="{LIGHT}" class="cursor-block"/>
      <text x="52" y="200" class="mono" font-size="11.5" fill="#8E8E8E" letter-spacing="1.2">PHILIPPINES  //  @JohnLloydCanoy</text>
      <line x1="52" y1="222" x2="490" y2="222" stroke="#2D2D2D" stroke-width="1"/>
''')

rows_data = [
    ("LOC", "Philippines", '<path d="M6 1.2C3.9 1.2 2.2 2.9 2.2 5c0 2.9 3.8 5.9 3.8 5.9S9.8 7.9 9.8 5c0-2.1-1.7-3.8-3.8-3.8z" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><circle cx="6" cy="4.9" r="1.35" fill="#8C8C8C"/>'),
    ("MAIL", "canoy.john812@gmail.com", '<rect x="1.2" y="2.6" width="9.6" height="6.8" rx="1" fill="none" stroke="#8C8C8C" stroke-width="1.15"/><path d="M1.6 3.2L6 6.5l4.4-3.3" fill="none" stroke="#8C8C8C" stroke-width="1.15"/>'),
    ("IN", "in/john-lloyd-canoy-5a92913a2", '<rect x="1.3" y="1.3" width="9.4" height="9.4" rx="1.4" fill="none" stroke="#8C8C8C" stroke-width="1.1"/><circle cx="3.8" cy="4.0" r="0.7" fill="#8C8C8C"/><path d="M3.8 5.4v3.1M5.8 8.5V5.4m0 1.2c.3-.8 1-1.2 1.7-1.2.8 0 1.3.5 1.3 1.4v1.7" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linecap="round"/>'),
    ("BSKY", "@john-lloyd-canoy.bsky.social", '<path d="M6 6.2C4.6 3.6 2.1 2.2 1.4 3.3c-.4.7.1 2.6.9 3.6.7.8 2.3.7 2.8.4-.9.4-2.2 1.2-1.7 2.4.5 1.1 2 .5 2.6-.9.6 1.4 2.1 2 2.6.9.5-1.2-.8-2-1.7-2.4.5.3 2.1.4 2.8-.4.8-1 1.3-2.9.9-3.6-.7-1.1-3.2.3-4.6 2.9z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>'),
    ("X", "@CanoyJohn_Lloyd", '<path d="M2 1.8h2.2l2.1 3 2.5-3H10L6.8 5.6 10.3 10.2H8.1L5.8 7 3.1 10.2H1.8l3.4-4.1z" fill="none" stroke="#8C8C8C" stroke-width="1.05" stroke-linejoin="round"/>'),
]
for idx, (key, val, icon_svg) in enumerate(rows_data):
    y = 248 + idx * 24
    parts.append(f'      <g transform="translate(52,{y-10})">{icon_svg}</g><text x="74" y="{y}" class="mono" font-size="11" fill="{TEXT_KEY}" letter-spacing="0.8">{escape(key)}</text><text x="132" y="{y}" class="mono" font-size="12" fill="{TEXT_SECONDARY}" letter-spacing="0.2">{escape(val)}</text>\n')

parts.append(f'''    </g>
    <rect x="0.5" y="0.5" width="{WIDTH-1}" height="{HEIGHT-1}" fill="none" stroke="{FRAME}" stroke-width="1"/>
  </g>
</svg>
''')

OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
OUT_SVG.write_text("".join(parts), encoding="utf-8")
print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size} bytes)")
