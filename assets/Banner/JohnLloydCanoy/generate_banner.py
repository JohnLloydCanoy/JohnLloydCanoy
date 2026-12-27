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
LOOP_DURATION = 18.0  # seconds

OUT_SVG = Path(__file__).resolve().parent / "JohnLloydCanoy.svg"

# Deterministic RNG for reproducible organic layout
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

# Spaceship geometry
SHIP_X = 594
SHIP_NOSE_X = 622
LASER_SPEED = 920.0  # px/s

# Pivoting bottom heavy cannon geometry
CANNON_PIVOT_X = 740
CANNON_PIVOT_Y = 404
CANNON_BARREL_LEN = 34.0
CANNON_SHOT_SPEED = 580.0  # px/s

# ---------------------------------------------------------------------------
# Organic, non-uniform white cellular landmass
# ---------------------------------------------------------------------------
# Genuine bays, headlands & cliffs (no flat vertical wall)
wall_col = [
    60, 59, 58, 57, 56, 56, 56, 58, 61,  # rows 0..8   (upper headland + cove at row 8)
    61, 60, 60, 59, 58, 58, 61, 61, 61,  # rows 9..17  (mid cliff + lower inlet)
    61, 60, 59, 60, 60, 60, 62, 64, 65,  # rows 18..26 (lower cape tapering cleanly)
]
assert len(wall_col) == ROWS

grid = [[False for _ in range(COLS)] for _ in range(ROWS)]


def set_block(c, r, val=True):
    if 0 <= c < COLS and 0 <= r < ROWS:
        grid[r][c] = val


# Fill base landmass
for r in range(ROWS):
    for c in range(wall_col[r], COLS):
        set_block(c, r, True)

# Carve asymmetric organic dark fissures, winding fjords & varied pinholes
# (ZERO repeated uniform 3x2 boxes!)
organic_carves = [
    # Upper-right diagonal zigzag crack
    (66, 0), (66, 1), (67, 1), (68, 1), (68, 2), (69, 2), (69, 3), (70, 3), (71, 3), (71, 4),
    # Tiny upper pinhole
    (73, 1),
    # Mid-upper irregular L-bend cavity (kept right of Upper crater cols 57..61)
    (65, 5), (65, 6), (66, 6), (67, 6), (67, 7), (67, 8), (68, 8), (69, 8), (68, 7),
    # Isolated notch near top-right edge
    (72, 7), (73, 7), (73, 8), (74, 8),
    # Winding central diagonal fjord / cavern (varied 1-3 cell width)
    (66, 10), (67, 10), (68, 10), (68, 11), (69, 11), (70, 11),
    (69, 12), (70, 12), (71, 12), (71, 13), (72, 13), (72, 14),
    (66, 14), (67, 14), (67, 15), (68, 15),
    # Lower-mid stepped fissure (kept clear of Middle crater rows 12..15, cols 59..64)
    (70, 17), (71, 17), (71, 18), (72, 18), (73, 18),
    (65, 17), (65, 18), (66, 18),
    # Lower-right branching chasm (kept clear of Lower crater rows 19..22, cols 60..64)
    (68, 20), (68, 21), (69, 21), (70, 21), (69, 22), (70, 22), (71, 22), (71, 23),
    (72, 24), (73, 24), (73, 25),
    # Scattered natural 1-2 cell dark pinholes for varied Minesweeper numbers
    (63, 2), (72, 0), (64, 9), (74, 15), (67, 25), (68, 26), (74, 21), (64, 24),
]
for c, r in organic_carves:
    set_block(c, r, False)

# Small detached 1-2 cell floating white islands near coastline (away from cannon paths & battle rows)
floating_islands = [
    (55, 0), (56, 0), (54, 3), (59, 25), (60, 26),
]
for c, r in floating_islands:
    # Keep strictly clear of cannon shot angles checked below
    set_block(c, r, True)

# ---------------------------------------------------------------------------
# 3 Distinct Irregular Cannon Crater Chunks + Slow BFS Cell-by-Cell Recovery
# ---------------------------------------------------------------------------
# Each crater is a unique jagged asymmetric shape (12-15 cells)
CANNON_TARGETS = [
    {
        "idx": 0,
        "name": "upper",
        "t_hit": 2.40,
        "target_x": 944,
        "target_y": 96,
        "cells": {
            (58, 4), (59, 4), (60, 4),
            (57, 5), (58, 5), (59, 5), (60, 5), (61, 5),
            (57, 6), (58, 6), (59, 6), (60, 6),
            (58, 7), (59, 7),
        },
    },
    {
        "idx": 1,
        "name": "middle",
        "t_hit": 8.40,
        "target_x": 984,
        "target_y": 224,
        "cells": {
            (60, 12), (61, 12), (62, 12), (63, 12),
            (59, 13), (60, 13), (61, 13), (62, 13), (63, 13), (64, 13),
            (59, 14), (60, 14), (61, 14), (62, 14),
            (61, 15), (62, 15),
        },
    },
    {
        "idx": 2,
        "name": "lower",
        "t_hit": 14.40,
        "target_x": 992,
        "target_y": 336,
        "cells": {
            (61, 19), (62, 19), (63, 19),
            (60, 20), (61, 20), (62, 20), (63, 20), (64, 20),
            (60, 21), (61, 21), (62, 21), (63, 21),
            (61, 22), (62, 22),
        },
    },
]

# Ensure every crater cell lies inside solid white grid and craters are disjoint
ALL_CRATER_CELLS = set()
for ct in CANNON_TARGETS:
    for c, r in ct["cells"]:
        assert grid[r][c], f"Crater {ct['name']} cell ({c},{r}) must lie inside white hive"
        assert (c, r) not in ALL_CRATER_CELLS, f"Overlapping crater cell ({c},{r})"
        ALL_CRATER_CELLS.add((c, r))

# Compute exact cannon aim angle, muzzle point & flight timing for each target
for ct in CANNON_TARGETS:
    dx_p = ct["target_x"] - CANNON_PIVOT_X
    dy_p = ct["target_y"] - CANNON_PIVOT_Y
    rad = math.atan2(dy_p, dx_p)
    ct["angle_deg"] = math.degrees(rad)
    ct["mx"] = CANNON_PIVOT_X + CANNON_BARREL_LEN * math.cos(rad)
    ct["my"] = CANNON_PIVOT_Y + CANNON_BARREL_LEN * math.sin(rad)
    shot_dist = math.hypot(ct["target_x"] - ct["mx"], ct["target_y"] - ct["my"])
    ct["shot_dist"] = shot_dist
    ct["travel_time"] = shot_dist / CANNON_SHOT_SPEED
    ct["t_fire"] = ct["t_hit"] - ct["travel_time"]
    ct["dx"] = ct["target_x"] - ct["mx"]
    ct["dy"] = ct["target_y"] - ct["my"]

# Compute BFS regrowth schedule for each crater:
# Holds completely dark for 3.2s, then slowly recovers cell-by-cell over ~6.2s from rim inward
CRATER_HOLD_DARK = 3.2
CRATER_REGROW_SPAN = 6.2
CRATER_CELL_INFO = {}  # (c, r) -> dict(t_blast, t_regrow_start, t_regrow_end)

for ct in CANNON_TARGETS:
    cells = ct["cells"]
    t_hit = ct["t_hit"]
    # BFS from permanent white rim cells bordering the crater
    dist_bfs = {}
    q = deque()
    for (c, r) in sorted(cells):
        for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nc, nr = c + dc, r + dr
            if 0 <= nc < COLS and 0 <= nr < ROWS and grid[nr][nc] and (nc, nr) not in cells:
                dist_bfs[(c, r)] = 0
                q.append((c, r))
                break
    while q:
        c, r = q.popleft()
        for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nc, nr = c + dc, r + dr
            if (nc, nr) in cells and (nc, nr) not in dist_bfs:
                dist_bfs[(nc, nr)] = dist_bfs[(c, r)] + 1
                q.append((nc, nr))
    assert set(dist_bfs.keys()) == cells, f"Crater {ct['name']} has cells disconnected from white rim"

    # Sort cells by BFS layer + small deterministic jitter so recovery looks organic cell-by-cell
    ordered = sorted(cells, key=lambda cr: (dist_bfs[cr], rng.random()))
    n = len(ordered)
    for rank, (c, r) in enumerate(ordered):
        cx = c * CELL + 8
        cy = r * CELL + 8
        rad_d = math.hypot(cx - ct["target_x"], cy - ct["target_y"])
        t_blast = t_hit + rad_d * 0.0012
        # Staggered cell-by-cell start across CRATER_REGROW_SPAN
        frac = rank / max(1, n - 1)
        t_regrow_start = t_hit + CRATER_HOLD_DARK + frac * CRATER_REGROW_SPAN
        t_regrow_end = t_regrow_start + 0.42
        CRATER_CELL_INFO[(c, r)] = {
            "crater": ct["idx"],
            "t_blast": t_blast,
            "t_regrow_start": t_regrow_start,
            "t_regrow_end": t_regrow_end,
            "bfs": dist_bfs[(c, r)],
        }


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


def min_dist_to_light(c, r, max_d=11):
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
# Deterministic cyclic simulation: spaceship vs. expanding white tendrils
# ---------------------------------------------------------------------------
# 5 lanes strictly disjoint from crater bands (4..7, 12..15, 19..22)
BATTLE_ROWS = [2, 8, 11, 17, 23]
for r in BATTLE_ROWS:
    assert grid[r][wall_col[r]], f"Battle row {r} anchor ({wall_col[r]},{r}) not solid"

initial_live = {
    (wall_col[2] - 1, 2), (wall_col[2] - 2, 2),
    (wall_col[8] - 1, 8),
    (wall_col[11] - 1, 11), (wall_col[11] - 2, 11),
    (wall_col[17] - 1, 17),
    (wall_col[23] - 1, 23),
}

# Script balanced grow & hit events across t in (0, 18.0) returning cleanly to initial_live
raw_events = [
    # Cycle 1 (0..6s)
    (0.55, "hit", 2),    # 2: 2 -> 1
    (0.75, "grow", 8),   # 8: 1 -> 2
    (1.25, "hit", 11),   # 11: 2 -> 1
    (1.45, "grow", 17),  # 17: 1 -> 2
    (1.98, "hit", 8),    # 8: 2 -> 1
    (2.20, "grow", 23),  # 23: 1 -> 2
    (2.75, "hit", 17),   # 17: 2 -> 1
    (3.05, "grow", 2),   # 2: 1 -> 2
    (3.52, "hit", 23),   # 23: 2 -> 1
    (3.85, "grow", 11),  # 11: 1 -> 2
    (4.38, "hit", 2),    # 2: 2 -> 1
    (4.75, "grow", 2),   # 2: 1 -> 2
    (5.28, "hit", 11),   # 11: 2 -> 1
    # Cycle 2 (6..12s)
    (5.95, "grow", 17),  # 17: 1 -> 2
    (6.48, "hit", 2),    # 2: 2 -> 1
    (6.85, "grow", 8),   # 8: 1 -> 2
    (7.35, "hit", 17),   # 17: 2 -> 1
    (7.72, "grow", 11),  # 11: 1 -> 2
    (8.22, "hit", 8),    # 8: 2 -> 1
    (8.62, "grow", 23),  # 23: 1 -> 2
    (9.18, "hit", 11),   # 11: 2 -> 1
    (9.60, "grow", 11),  # 11: 1 -> 2
    (10.12, "hit", 23),  # 23: 2 -> 1
    (10.55, "grow", 2),  # 2: 1 -> 2
    (11.12, "hit", 11),  # 11: 2 -> 1
    # Cycle 3 (12..18s — returns cleanly to initial_live)
    (11.65, "grow", 2),  # 2: 2 -> 3
    (12.22, "hit", 2),   # 2: 3 -> 2
    (12.75, "grow", 8),  # 8: 1 -> 2
    (13.30, "hit", 8),   # 8: 2 -> 1
    (13.95, "grow", 11), # 11: 1 -> 2
    (14.60, "grow", 17), # 17: 1 -> 2
    (15.25, "hit", 17),  # 17: 2 -> 1
    (15.85, "grow", 23), # 23: 1 -> 2
    (16.55, "hit", 23),  # 23: 2 -> 1
]

raw_events.sort(key=lambda e: e[0])
live = set(initial_live)
cell_events = {}
shots = []
dynamic_slots = set(initial_live)

prev_t = -1.0
for t, kind, r in raw_events:
    assert 0.0 < t < LOOP_DURATION, f"Event time out of bounds: {t}"
    assert t > prev_t, f"Events must be strictly ordered: {t} <= {prev_t}"
    prev_t = t

    row_cols = sorted(c for (c, rr) in live if rr == r)
    if kind == "grow":
        next_c = (row_cols[0] - 1) if row_cols else (wall_col[r] - 1)
        assert next_c >= 54, f"Row {r} expanded too far left: col={next_c}"
        assert (next_c + 1, r) in live or grid[r][next_c + 1], "Disconnected growth"
        live.add((next_c, r))
        dynamic_slots.add((next_c, r))
        cell_events.setdefault((next_c, r), []).append((t, True))
    elif kind == "hit":
        assert row_cols, f"No white cell to shoot on row {r} at t={t}"
        target_c = row_cols[0]
        target_x = target_c * CELL
        dist = target_x - SHIP_NOSE_X
        assert dist > 60, f"Target too close to ship: {dist}px"
        travel_time = dist / LASER_SPEED
        t_fire = t - travel_time
        assert t_fire > 0.0, f"Shot fired before loop start: {t_fire}"
        prior_evs = cell_events.get((target_c, r), [])
        if prior_evs and prior_evs[-1][1] is True:
            t_appear = prior_evs[-1][0]
            assert t_fire >= t_appear, (
                f"Shot fired at ({target_c},{r}) at t={t_fire:.2f} before cell grew at t={t_appear:.2f}"
            )
        if shots:
            assert t_fire >= shots[-1]["t_fire"] + 0.30, (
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

assert live == initial_live, (
    f"Loop wrap mismatch!\n  Initial: {sorted(initial_live)}\n  Final:   {sorted(live)}"
)

# ---------------------------------------------------------------------------
# Strict clearance check for ALL 3 cannon trajectories
# ---------------------------------------------------------------------------
for ct in CANNON_TARGETS:
    steps = int(ct["shot_dist"] // 4)
    for step in range(4, steps):
        frac = (step * 4) / ct["shot_dist"]
        px = ct["mx"] + ct["dx"] * frac
        py = ct["my"] + ct["dy"] * frac
        c_chk = int(px // CELL)
        r_chk = int(py // CELL)
        # Stop checking once the projectile enters its own target crater cells
        if (c_chk, r_chk) in ct["cells"]:
            break
        for dc in (-1, 0, 1):
            for dr in (-1, 0, 1):
                nc, nr = c_chk + dc, r_chk + dr
                if not (0 <= nc < COLS and 0 <= nr < ROWS):
                    continue
                if (nc, nr) in ct["cells"]:
                    continue
                cx0, cx1 = nc * CELL, (nc + 1) * CELL
                cy0, cy1 = nr * CELL, (nr + 1) * CELL
                if cx0 - 3 <= px <= cx1 + 3 and cy0 - 3 <= py <= cy1 + 3:
                    assert not grid[nr][nc], (
                        f"Cannon shot {ct['name']} clips static block ({nc},{nr}) near ({px:.1f},{py:.1f})"
                    )
                    assert (nc, nr) not in dynamic_slots, (
                        f"Cannon shot {ct['name']} clips dynamic tendril ({nc},{nr}) near ({px:.1f},{py:.1f})"
                    )

# ---------------------------------------------------------------------------
# Ambient living edge cells (slowly shift along fissures/coastline)
# ---------------------------------------------------------------------------
ambient_candidates = []
for r in range(ROWS):
    for c in range(62, COLS):
        if grid[r][c] and (c, r) not in ALL_CRATER_CELLS and is_edge_light_cell(c, r):
            ambient_candidates.append((c, r))
rng.shuffle(ambient_candidates)
AMBIENT_CELLS = ambient_candidates[:20]

print(
    f"Loop verified: {len(shots)} ship shots, {len(dynamic_slots)} dynamic slots, "
    f"{len(ALL_CRATER_CELLS)} crater cells across 3 targets, {len(AMBIENT_CELLS)} ambient living cells, "
    f"all 3 cannon paths clear, wraps at {LOOP_DURATION:.1f}s"
)


def pct(t_sec, dur=LOOP_DURATION):
    return f"{((t_sec % dur) / dur) * 100.0:.2f}%"


def ship_ty(row):
    return row * CELL - 2


def cyclic_cell_keyframes(t_blast, t_regrow_start, t_regrow_end, dur=LOOP_DURATION):
    """Build exact 0%..100% opacity keyframes for a cell that snaps dark at t_blast,
    stays dark until t_regrow_start, fades in to t_regrow_end, wrapping seamlessly across 0/dur."""
    # Sample keyframes as (t_mod, opacity) sorted by t_mod
    pts = [
        (t_blast % dur, 1.0),
        ((t_blast + 0.06) % dur, 0.0),
        (t_regrow_start % dur, 0.0),
        ((t_regrow_start + 0.16) % dur, 0.42),
        (t_regrow_end % dur, 1.0),
    ]

    def eval_opacity(t_query):
        # Evaluate distance forward modulo dur from each event point
        t_q = t_query % dur
        # Check intervals relative to unwrapped timeline [0, dur)
        def in_arc(a, b, x):
            a %= dur
            b %= dur
            if a <= b:
                return a <= x < b
            return x >= a or x < b

        if in_arc(t_blast, t_blast + 0.06, t_q):
            return 0.5
        if in_arc(t_blast + 0.06, t_regrow_start, t_q):
            return 0.0
        if in_arc(t_regrow_start, t_regrow_end, t_q):
            # Linear fade fraction inside [t_regrow_start, t_regrow_end)
            elapsed = (t_q - (t_regrow_start % dur)) % dur
            span = (t_regrow_end - t_regrow_start)
            return min(1.0, max(0.0, elapsed / span))
        return 1.0

    op0 = eval_opacity(0.0)
    # Deduplicate/sort cleanly in (0, dur)
    sorted_pts = sorted(pts, key=lambda p: p[0])
    out = [(0.0, op0)]
    for t_m, op in sorted_pts:
        if 0.02 < t_m < dur - 0.02:
            if t_m > out[-1][0] + 0.01:
                out.append((t_m, op))
    out.append((dur, op0))
    return out


def build_css_keyframes():
    css = []

    # 1. Ship patrol movement (18.0s loop)
    ship_kf = []
    start_row = shots[0]["row"]
    ship_kf.append((0.0, ship_ty(start_row)))

    prev_row = start_row
    prev_release_t = 0.0
    for s in shots:
        target_y = ship_ty(s["row"])
        t_fire = s["t_fire"]
        t_arrive = max(prev_release_t, t_fire - 0.04)
        move_dur = min(0.36, max(0.18, abs(s["row"] - prev_row) * 0.032 + 0.14))
        t_depart = max(prev_release_t, t_arrive - move_dur)

        if s["row"] != prev_row:
            if t_depart > ship_kf[-1][0] + 0.01:
                ship_kf.append((t_depart, ship_ty(prev_row)))
            if t_arrive > ship_kf[-1][0] + 0.01:
                ship_kf.append((t_arrive, target_y))
        t_hold = min(LOOP_DURATION - 0.05, t_fire + 0.06)
        if t_hold > ship_kf[-1][0] + 0.01:
            ship_kf.append((t_hold, target_y))
        prev_row = s["row"]
        prev_release_t = t_hold

    ret_dur = min(0.55, max(0.28, abs(shots[-1]["row"] - start_row) * 0.03 + 0.18))
    t_ret_start = max(ship_kf[-1][0] + 0.02, LOOP_DURATION - ret_dur - 0.10)
    if t_ret_start < LOOP_DURATION - 0.05:
        ship_kf.append((t_ret_start, ship_ty(shots[-1]["row"])))
    ship_kf.append((LOOP_DURATION, ship_ty(start_row)))

    css.append("@keyframes shipMove {")
    for t_s, ty in ship_kf:
        css.append(f"  {(t_s / LOOP_DURATION) * 100.0:.2f}% {{ transform: translateY({ty}px); }}")
    css.append("}")

    # 2. Subtle thruster flicker
    css.append("""@keyframes thrust {
  0%, 100% { opacity: 0.9; transform: scaleX(1); }
  50% { opacity: 0.35; transform: scaleX(0.55); }
}""")

    # 3. Dynamic white frontier cells (18.0s loop)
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
                t0 = max(kf[-1][0] + 0.005, t_ev - 0.02)
                t1 = min(LOOP_DURATION - 0.02, t_ev + 0.08)
                t2 = min(LOOP_DURATION - 0.01, t_ev + 0.22)
                kf.append((t0, 0.0))
                kf.append((t1, 0.45))
                kf.append((t2, 1.0))
            else:
                t0 = max(kf[-1][0] + 0.005, t_ev - 0.01)
                t1 = min(LOOP_DURATION - 0.01, t_ev + 0.05)
                kf.append((t0, 1.0))
                kf.append((t1, 0.0))
            cur = state_on
        kf.append((LOOP_DURATION, 1.0 if init_on else 0.0))

        css.append(f"@keyframes {cls} {{")
        for t_s, op in kf:
            css.append(f"  {(t_s / LOOP_DURATION) * 100.0:.2f}% {{ opacity: {op:.2f}; }}")
        css.append("}")
        css.append(f".{cls} {{ animation: {cls} {LOOP_DURATION:.1f}s linear infinite; }}")

    # 4. Spaceship laser bolts & impact sparks (18.0s loop)
    for s in shots:
        idx = s["idx"]
        t_fire = s["t_fire"]
        t_hit = s["t_hit"]
        dx = s["dist"]
        t_pre = max(0.0, t_fire - 0.005)
        t_post = min(LOOP_DURATION, t_hit + 0.005)
        css.append(f"@keyframes shot-{idx} {{")
        css.append(f"  0%, {(t_pre / LOOP_DURATION)*100:.2f}% {{ opacity: 0; transform: translateX(0px); }}")
        css.append(f"  {(t_fire / LOOP_DURATION)*100:.2f}% {{ opacity: 1; transform: translateX(0px); }}")
        css.append(f"  {(t_hit / LOOP_DURATION)*100:.2f}% {{ opacity: 1; transform: translateX({dx}px); }}")
        css.append(f"  {(t_post / LOOP_DURATION)*100:.2f}%, 100% {{ opacity: 0; transform: translateX({dx}px); }}")
        css.append("}")
        css.append(f".shot-{idx} {{ animation: shot-{idx} {LOOP_DURATION:.1f}s linear infinite; }}")

        t_sp_pre = max(0.0, t_hit - 0.005)
        t_sp_mid = min(LOOP_DURATION - 0.02, t_hit + 0.09)
        t_sp_end = min(LOOP_DURATION, t_hit + 0.26)
        css.append(f"@keyframes spark-{idx} {{")
        css.append(f"  0%, {(t_sp_pre / LOOP_DURATION)*100:.2f}% {{ opacity: 0; }}")
        css.append(f"  {(t_hit / LOOP_DURATION)*100:.2f}% {{ opacity: 1; }}")
        css.append(f"  {(t_sp_mid / LOOP_DURATION)*100:.2f}% {{ opacity: 0.72; }}")
        css.append(f"  {(t_sp_end / LOOP_DURATION)*100:.2f}%, 100% {{ opacity: 0; }}")
        css.append("}")
        css.append(f".spark-{idx} {{ animation: spark-{idx} {LOOP_DURATION:.1f}s linear infinite; }}")

    # 5. Pivoting Cannon Barrel Aiming (18.0s loop between 3 targets)
    a0, a1, a2 = [ct["angle_deg"] for ct in CANNON_TARGETS]
    f0, f1, f2 = [ct["t_fire"] for ct in CANNON_TARGETS]
    aim_kf = [
        (0.0, a0),
        (f0 + 0.35, a0),
        (f0 + 1.25, a1),
        (f1 + 0.35, a1),
        (f1 + 1.25, a2),
        (f2 + 0.35, a2),
        (f2 + 1.25, a0),
        (LOOP_DURATION, a0),
    ]
    css.append("@keyframes cannonAim {")
    for t_s, deg in aim_kf:
        css.append(f"  {(t_s / LOOP_DURATION)*100:.2f}% {{ transform: rotate({deg:.2f}deg); }}")
    css.append("}")
    css.append(
        f".cannon-aim {{ transform-origin: 0px 0px; animation: cannonAim {LOOP_DURATION:.1f}s ease-in-out infinite; }}"
    )

    # 6. Cannon Barrel Recoil at each of the 3 shots (18.0s loop)
    css.append("@keyframes cannonRecoil {")
    recoil_pts = [(0.0, 0)]
    for ct in CANNON_TARGETS:
        tf = ct["t_fire"]
        recoil_pts.extend([
            (tf - 0.01, 0),
            (tf + 0.03, -5),
            (tf + 0.34, 0),
        ])
    recoil_pts.append((LOOP_DURATION, 0))
    for t_s, rx in recoil_pts:
        css.append(f"  {(t_s / LOOP_DURATION)*100:.2f}% {{ transform: translateX({rx}px); }}")
    css.append("}")
    css.append(f".cannon-recoil {{ animation: cannonRecoil {LOOP_DURATION:.1f}s ease-out infinite; }}")

    # 7. Muzzle Charge Telegraph before each shot (18.0s loop)
    css.append("@keyframes cannonCharge {")
    ch_pts = [(0.0, 0.0)]
    for ct in CANNON_TARGETS:
        tf = ct["t_fire"]
        ch_pts.extend([
            (tf - 0.62, 0.0),
            (tf - 0.48, 0.55),
            (tf - 0.34, 0.25),
            (tf - 0.20, 0.85),
            (tf - 0.09, 0.45),
            (tf - 0.01, 1.0),
            (tf + 0.04, 0.0),
        ])
    ch_pts.append((LOOP_DURATION, 0.0))
    for t_s, op in ch_pts:
        css.append(f"  {(t_s / LOOP_DURATION)*100:.2f}% {{ opacity: {op:.2f}; }}")
    css.append("}")
    css.append(f".cannon-charge {{ animation: cannonCharge {LOOP_DURATION:.1f}s linear infinite; }}")

    # 8. 3 Separate Cannon Projectiles & Impact Shockwaves (18.0s loop)
    for ct in CANNON_TARGETS:
        k = ct["idx"]
        tf = ct["t_fire"]
        th = ct["t_hit"]
        dx = ct["dx"]
        dy = ct["dy"]
        tx = ct["target_x"]
        ty = ct["target_y"]
        css.append(f"@keyframes cshot-{k} {{")
        css.append(f"  0%, {((tf - 0.006)/LOOP_DURATION)*100:.2f}% {{ opacity: 0; transform: translate(0px, 0px); }}")
        css.append(f"  {(tf/LOOP_DURATION)*100:.2f}% {{ opacity: 1; transform: translate(0px, 0px); }}")
        css.append(f"  {(th/LOOP_DURATION)*100:.2f}% {{ opacity: 1; transform: translate({dx:.1f}px, {dy:.1f}px); }}")
        css.append(f"  {((th + 0.006)/LOOP_DURATION)*100:.2f}%, 100% {{ opacity: 0; transform: translate({dx:.1f}px, {dy:.1f}px); }}")
        css.append("}")
        css.append(f".cshot-{k} {{ animation: cshot-{k} {LOOP_DURATION:.1f}s linear infinite; }}")

        css.append(f"@keyframes cblast-{k} {{")
        css.append(f"  0%, {((th - 0.006)/LOOP_DURATION)*100:.2f}% {{ opacity: 0; }}")
        css.append(f"  {(th/LOOP_DURATION)*100:.2f}% {{ opacity: 1; }}")
        css.append(f"  {((th + 0.20)/LOOP_DURATION)*100:.2f}% {{ opacity: 0.72; }}")
        css.append(f"  {((th + 0.50)/LOOP_DURATION)*100:.2f}%, 100% {{ opacity: 0; }}")
        css.append("}")
        css.append(f".cblast-{k} {{ animation: cblast-{k} {LOOP_DURATION:.1f}s linear infinite; }}")

        css.append(f"@keyframes cring-{k} {{")
        css.append(f"  0%, {((th - 0.006)/LOOP_DURATION)*100:.2f}% {{ opacity: 0; transform: scale(0.75); }}")
        css.append(f"  {((th + 0.01)/LOOP_DURATION)*100:.2f}% {{ opacity: 0.95; transform: scale(0.84); }}")
        css.append(f"  {((th + 0.22)/LOOP_DURATION)*100:.2f}% {{ opacity: 0.55; transform: scale(1.06); }}")
        css.append(f"  {((th + 0.50)/LOOP_DURATION)*100:.2f}%, 100% {{ opacity: 0; transform: scale(1.18); }}")
        css.append("}")
        css.append(
            f".cring-{k} {{ transform-origin: {tx}px {ty}px; animation: cring-{k} {LOOP_DURATION:.1f}s ease-out infinite; }}"
        )

    # 9. Slow Cell-by-Cell Regrowth for All 3 Crater Chunks (exact modulo-18s wrapping)
    for (c, r), info in sorted(CRATER_CELL_INFO.items()):
        cls = f"cc-{c}-{r}"
        kfs = cyclic_cell_keyframes(info["t_blast"], info["t_regrow_start"], info["t_regrow_end"])
        css.append(f"@keyframes {cls} {{")
        for t_s, op in kfs:
            css.append(f"  {(t_s / LOOP_DURATION)*100:.2f}% {{ opacity: {op:.2f}; }}")
        css.append("}")
        css.append(f".{cls} {{ animation: {cls} {LOOP_DURATION:.1f}s linear infinite; }}")

    # 10. Ambient living edge cells (subtle breathing across fissure/coastline edges)
    css.append("""@keyframes liveSoftA {
  0%, 38% { opacity: 1; }
  45%, 68% { opacity: 0.14; }
  78%, 100% { opacity: 1; }
}
@keyframes liveSoftB {
  0%, 24% { opacity: 0.18; }
  36%, 80% { opacity: 1; }
  90%, 100% { opacity: 0.18; }
}
@keyframes liveSoftC {
  0%, 55% { opacity: 1; }
  62%, 78% { opacity: 0.42; }
  88%, 100% { opacity: 1; }
}""")

    return "\n    ".join(css)


# ---------------------------------------------------------------------------
# Assemble SVG
# ---------------------------------------------------------------------------
dynamic_css = build_css_keyframes()
ambient_set = set(AMBIENT_CELLS)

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

# Dim ghost outlines underneath dynamic frontier cells and all 3 cannon craters
ghost_elems = []
for (c, r) in sorted(dynamic_slots | ALL_CRATER_CELLS):
    x = c * CELL
    y = r * CELL
    ghost_elems.append(f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{CELL - 1}" height="{CELL - 1}" fill="none" stroke="#232323" stroke-width="1"/>')
parts.append('    <!-- Dynamic frontier & crater ghost slots -->\n    <g>\n      ' + "\n      ".join(ghost_elems) + '\n    </g>\n')

# Subtle horizontal battle-lane guides on active spaceship rows
lane_elems = []
for r in BATTLE_ROWS:
    ly = r * CELL + 8
    lane_elems.append(
        f'<line x1="{SHIP_NOSE_X + 6}" y1="{ly}" x2="{wall_col[r] * CELL}" y2="{ly}" stroke="#222222" stroke-width="1" stroke-dasharray="2 10"/>'
    )
parts.append('    <!-- Subtle battle-lane guides -->\n    <g>\n      ' + "\n      ".join(lane_elems) + '\n    </g>\n')

# Static organic white landmass (varied #E8E8E8 / #DFDFDF / #CFCFCF clustering + ambient living cells)
static_rects = []
ambient_rects = []
for r in range(ROWS):
    for c in range(COLS):
        if not grid[r][c] or (c, r) in ALL_CRATER_CELLS:
            continue
        x = c * CELL
        y = r * CELL
        edge = is_edge_light_cell(c, r)
        # Subtle tonal clustering so the white mass reads organic instead of flat
        rv = rng.random()
        if edge and rv < 0.28:
            fill = LIGHT_DITHER
        elif rv < 0.20:
            fill = LIGHT_MID
        else:
            fill = LIGHT

        if (c, r) in ambient_set:
            idx = AMBIENT_CELLS.index((c, r))
            anim_name = ("liveSoftA", "liveSoftB", "liveSoftC")[idx % 3]
            dur = (6.0, 9.0, 18.0)[idx % 3]
            delay = -round((idx * 1.1) % dur, 2)
            ambient_rects.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{fill}" '
                f'style="animation: {anim_name} {dur:.1f}s ease-in-out {delay:.2f}s infinite;"/>'
            )
        else:
            static_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{fill}"/>')
            if edge and rng.random() < 0.16:
                dx = x + rng.choice((0, 12))
                dy = y + rng.choice((0, 12))
                static_rects.append(f'<rect x="{dx}" y="{dy}" width="4" height="4" fill="{BG}" opacity="0.28"/>')

parts.append('    <!-- Organic cellular landmass -->\n    <g>\n      ' + "\n      ".join(static_rects) + '\n    </g>\n')
parts.append('    <!-- Ambient living edge cells -->\n    <g>\n      ' + "\n      ".join(ambient_rects) + '\n    </g>\n')

# Animated 3-target cannon crater cells (slow cell-by-cell recovery)
crater_rects = []
for (c, r) in sorted(ALL_CRATER_CELLS):
    x = c * CELL
    y = r * CELL
    crater_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT}" class="cc-{c}-{r}"/>')
parts.append('    <!-- Animated cannon crater chunks -->\n    <g>\n      ' + "\n      ".join(crater_rects) + '\n    </g>\n')

# Dynamic expanding/blasted white frontier cells
dyn_rects = []
for (c, r) in sorted(dynamic_slots):
    x = c * CELL
    y = r * CELL
    dyn_rects.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{LIGHT}" class="dc-{c}-{r}"/>')
parts.append('    <!-- Dynamic expanding frontier cells -->\n    <g>\n      ' + "\n      ".join(dyn_rects) + '\n    </g>\n')

# Minesweeper neighbor counts inside organic fissures & coastline + atmospheric ASCII decay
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
        if (c, r) in dynamic_slots or (c, r) in ALL_CRATER_CELLS:
            continue

        x_center = c * CELL + 8
        y_center = r * CELL + 11.2
        cnt = neighbors_count(c, r)

        if cnt > 0 and c >= 51:
            if r in battle_row_set and c < wall_col[r] - 1:
                continue
            mine_elems.append(
                f'<text x="{x_center}" y="{y_center:.1f}" class="mono" font-size="9" fill="{MINE_NUM}" text-anchor="middle">{cnt}</text>'
            )
            continue

        if r in battle_row_set and c < 55:
            continue
        dist = min_dist_to_light(c, r, max_d=11)
        if 1.4 < dist <= 10.5 and 41 <= c <= 56:
            if dist <= 3.0:
                prob, op, fill, pool = 0.48, 0.42, "#6E6E6E", ascii_near
            elif dist <= 6.0:
                prob, op, fill, pool = 0.30, 0.28, "#565656", ascii_mid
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

# Technical Swiss crosshairs
cross_elems = [
    f'<path d="M{cx-4} {cy}h8M{cx} {cy-4}v8" stroke="#303030" stroke-width="1"/>'
    for cx, cy in [(548, 64), (548, 356), (648, 28), (648, 392)]
]
parts.append('    <!-- Technical crosshairs -->\n    <g>\n      ' + "\n      ".join(cross_elems) + '\n    </g>\n')

# Spaceship laser bolts & pixel impact sparks
shot_elems = []
spark_elems = []
for s in shots:
    idx = s["idx"]
    ly = s["row"] * CELL + 6.5
    shot_elems.append(
        f'<g class="shot-{idx}">'
        f'<rect x="{SHIP_NOSE_X - 6}" y="{ly:.1f}" width="6" height="3" fill="#8C8C8C"/>'
        f'<rect x="{SHIP_NOSE_X}" y="{ly:.1f}" width="18" height="3" fill="{TEXT_PRIMARY}"/>'
        f'</g>'
    )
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
parts.append('    <!-- Spaceship laser bolts -->\n    <g>\n      ' + "\n      ".join(shot_elems) + '\n    </g>\n')
parts.append('    <!-- Spaceship impact sparks -->\n    <g>\n      ' + "\n      ".join(spark_elems) + '\n    </g>\n')

# 3 Heavy Cannon Projectiles (each oriented along its exact firing angle)
cshot_elems = []
cblast_elems = []
for ct in CANNON_TARGETS:
    k = ct["idx"]
    mx, my = ct["mx"], ct["my"]
    ang = ct["angle_deg"]
    tx, ty = ct["target_x"], ct["target_y"]
    cshot_elems.append(
        f'<g class="cshot-{k}">'
        f'<g transform="translate({mx:.1f}, {my:.1f}) rotate({ang:.2f})">'
        f'<rect x="-26" y="-2.5" width="7" height="5" fill="#666666"/>'
        f'<rect x="-17" y="-3.5" width="9" height="7" fill="#A0A0A0"/>'
        f'<rect x="-6" y="-5" width="12" height="10" fill="{TEXT_PRIMARY}"/>'
        f'</g>'
        f'</g>'
    )
    cblast_elems.append(
        f'<g class="cring-{k}">'
        f'<rect x="{tx - 32}" y="{ty - 32}" width="64" height="64" fill="none" stroke="{TEXT_PRIMARY}" stroke-width="2"/>'
        f'</g>'
        f'<g class="cblast-{k}">'
        f'<rect x="{tx - 22}" y="{ty - 22}" width="44" height="44" fill="none" stroke="{LIGHT}" stroke-width="1.5"/>'
        f'<rect x="{tx - 44}" y="{ty - 14}" width="4" height="4" fill="{TEXT_PRIMARY}"/>'
        f'<rect x="{tx - 46}" y="{ty + 14}" width="4" height="4" fill="#B8B8B8"/>'
        f'<rect x="{tx - 24}" y="{ty - 40}" width="4" height="4" fill="#DCDCDC"/>'
        f'<rect x="{tx + 18}" y="{ty - 38}" width="4" height="4" fill="#A8A8A8"/>'
        f'<rect x="{tx + 36}" y="{ty - 12}" width="4" height="4" fill="{TEXT_PRIMARY}"/>'
        f'<rect x="{tx + 38}" y="{ty + 16}" width="4" height="4" fill="#B8B8B8"/>'
        f'<rect x="{tx - 18}" y="{ty + 36}" width="4" height="4" fill="#A8A8A8"/>'
        f'<rect x="{tx + 14}" y="{ty + 34}" width="4" height="4" fill="#DCDCDC"/>'
        f'</g>'
    )
parts.append('    <!-- Heavy cannon projectiles -->\n    <g>\n      ' + "\n      ".join(cshot_elems) + '\n    </g>\n')
parts.append('    <!-- Crater shockwaves & debris -->\n    <g>\n      ' + "\n      ".join(cblast_elems) + '\n    </g>\n')

# Pivoting Bottom 1-Bit Pixel Heavy Cannon
parts.append(f'''    <!-- Pivoting bottom heavy cannon -->
    <g>
      <g transform="translate({CANNON_PIVOT_X}, {CANNON_PIVOT_Y})">
        <g class="cannon-aim">
          <g class="cannon-recoil">
            <!-- Barrel body (34x12px pointing +X in local frame) -->
            <rect x="-4" y="-6" width="38" height="12" fill="{TEXT_PRIMARY}"/>
            <rect x="6" y="-8" width="12" height="2" fill="#BDBDBD"/>
            <rect x="6" y="6" width="12" height="2" fill="#BDBDBD"/>
            <rect x="28" y="-7" width="6" height="14" fill="{LIGHT}"/>
            <rect x="22" y="-2" width="4" height="4" fill="{BG}"/>
            <rect x="31" y="-4" width="3" height="8" fill="{BG}"/>
            <!-- Muzzle charge telegraph -->
            <g class="cannon-charge" transform="translate({CANNON_BARREL_LEN:.0f}, 0)">
              <rect x="-4" y="-4" width="8" height="8" fill="{TEXT_PRIMARY}"/>
              <rect x="-9" y="-1" width="18" height="2" fill="#A8A8A8"/>
              <rect x="-1" y="-9" width="2" height="18" fill="#A8A8A8"/>
            </g>
          </g>
        </g>
      </g>
      <!-- Heavy armored turret base flush at y=419 -->
      <rect x="718" y="407" width="44" height="12" fill="#B8B8B8"/>
      <rect x="724" y="400" width="32" height="7" fill="#DCDCDC"/>
      <rect x="734" y="398" width="12" height="6" fill="{TEXT_PRIMARY}"/>
      <rect x="738" y="402" width="4" height="4" fill="{BG}"/>
      <rect x="724" y="411" width="8" height="4" fill="{BG}"/>
      <rect x="736" y="411" width="8" height="4" fill="{BG}"/>
      <rect x="748" y="411" width="8" height="4" fill="{BG}"/>
    </g>
''')

# Patrolling 1-bit pixel spaceship pointing right
parts.append(f'''    <!-- Patrolling 1-bit pixel spaceship -->
    <g transform="translate({SHIP_X}, 0)">
      <g class="ship">
        <g class="thruster">
          <rect x="-6" y="8" width="6" height="4" fill="#C8C8C8"/>
          <rect x="-11" y="9" width="5" height="2" fill="#6E6E6E"/>
        </g>
        <rect x="0" y="0" width="8" height="4" fill="#B8B8B8"/>
        <rect x="0" y="16" width="8" height="4" fill="#B8B8B8"/>
        <rect x="0" y="4" width="16" height="4" fill="{TEXT_PRIMARY}"/>
        <rect x="0" y="8" width="24" height="4" fill="{TEXT_PRIMARY}"/>
        <rect x="0" y="12" width="16" height="4" fill="{TEXT_PRIMARY}"/>
        <rect x="24" y="8" width="4" height="4" fill="{LIGHT}"/>
        <rect x="10" y="8" width="6" height="4" fill="{BG}"/>
        <rect x="14" y="8" width="2" height="4" fill="#7A7A7A"/>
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
