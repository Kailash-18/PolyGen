"""
Extended Parametric & Compositional Multi-Part 3D Shape Library.
Ensures any arbitrary user prompt produces a recognizable, watertight Y-up 3D mesh
even without an external LLM API key configured.
"""

import math
import re
from typing import Callable, Optional
import numpy as np
import trimesh


def _set_colors(mesh: trimesh.Trimesh, rgba: list[int]) -> trimesh.Trimesh:
    mesh.visual.vertex_colors = np.tile(np.array(rgba, dtype=np.uint8), (len(mesh.vertices), 1))
    return mesh


def _cyl_y(radius: float, height: float, sections: int = 28) -> trimesh.Trimesh:
    c = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    return c


def _cyl_x(radius: float, height: float, sections: int = 24) -> trimesh.Trimesh:
    c = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    return c


def _cyl_z(radius: float, height: float, sections: int = 24) -> trimesh.Trimesh:
    return trimesh.creation.cylinder(radius=radius, height=height, sections=sections)


def _cone_y(radius: float, height: float, sections: int = 24) -> trimesh.Trimesh:
    c = trimesh.creation.cone(radius=radius, height=height, sections=sections)
    c.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    return c


def _torus_y(major_radius: float, minor_radius: float, major_sections: int = 32) -> trimesh.Trimesh:
    t = trimesh.creation.torus(
        major_radius=major_radius,
        minor_radius=minor_radius,
        major_sections=major_sections,
        minor_sections=14,
    )
    t.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    return t


def extract_subject_prompt(raw_prompt: str) -> str:
    """Strips UI style suffix `(Style)` and `[Negative: ...]` so negative words never trigger shapes."""
    clean = re.sub(r"\[Negative:[^\]]*\]", "", raw_prompt or "", flags=re.IGNORECASE)
    clean = re.sub(
        r"\((?:Realistic PBR|Sci-Fi Cyber|Stylized Fantasy|Antique Bronze|Low Poly CAD)\)",
        "",
        clean,
        flags=re.IGNORECASE,
    )
    return " ".join(clean.split()).strip() or raw_prompt.strip()


def _extract_color(p: str, default: list[int]) -> list[int]:
    if any(w in p for w in ["gold", "golden", "brass", "yellow", "amber"]):
        return [226, 182, 52, 255]
    if any(w in p for w in ["silver", "chrome", "platinum", "titanium", "steel", "white"]):
        return [215, 222, 232, 255]
    if any(w in p for w in ["black", "obsidian", "dark", "stealth", "ebony"]):
        return [32, 35, 42, 255]
    if any(w in p for w in ["red", "crimson", "ruby", "scarlet", "cherry"]):
        return [210, 38, 48, 255]
    if any(w in p for w in ["blue", "azure", "sapphire", "cobalt", "cyan", "navy"]):
        return [38, 118, 225, 255]
    if any(w in p for w in ["green", "emerald", "jade", "forest", "lime"]):
        return [42, 168, 72, 255]
    if any(w in p for w in ["purple", "violet", "amethyst", "lavender"]):
        return [148, 56, 215, 255]
    if any(w in p for w in ["orange", "tangerine", "terracotta", "copper"]):
        return [222, 110, 42, 255]
    if any(w in p for w in ["pink", "rose", "magenta"]):
        return [225, 85, 155, 255]
    if any(w in p for w in ["wood", "wooden", "oak", "brown", "mahogany", "leather"]):
        return [134, 82, 46, 255]
    return default


def _match(text: str, words: list[str]) -> bool:
    pat = r"\b(?:" + "|".join(re.escape(w) for w in words) + r")s?\b"
    return bool(re.search(pat, text, re.IGNORECASE))


def _create_wristwatch(p: str) -> trimesh.Trimesh:
    parts = []
    is_clock = _match(p, ["clock", "alarm clock", "wall clock"])
    case_col = _extract_color(p, [205, 212, 222, 255])
    strap_col = [56, 38, 26, 255] if "leather" in p else [38, 42, 50, 255]

    bezel = trimesh.creation.torus(major_radius=0.46, minor_radius=0.055, major_sections=36, minor_sections=16)
    bezel.apply_translation([0, 0.9, 0.08])
    _set_colors(bezel, case_col)
    parts.append(bezel)

    case_back = _cyl_z(radius=0.46, height=0.14, sections=36)
    case_back.apply_translation([0, 0.9, 0.0])
    _set_colors(case_back, case_col)
    parts.append(case_back)

    dial = _cyl_z(radius=0.40, height=0.04, sections=36)
    dial.apply_translation([0, 0.9, 0.075])
    _set_colors(dial, [238, 240, 245, 255])
    parts.append(dial)

    hour_hand = trimesh.creation.box(extents=[0.04, 0.24, 0.02])
    hour_hand.apply_transform(trimesh.transformations.rotation_matrix(0.5, [0, 0, 1]))
    hour_hand.apply_translation([0.05, 0.98, 0.10])
    _set_colors(hour_hand, [24, 28, 36, 255])
    parts.append(hour_hand)

    min_hand = trimesh.creation.box(extents=[0.028, 0.32, 0.02])
    min_hand.apply_transform(trimesh.transformations.rotation_matrix(-0.9, [0, 0, 1]))
    min_hand.apply_translation([-0.10, 0.96, 0.105])
    _set_colors(min_hand, [200, 48, 48, 255])
    parts.append(min_hand)

    crown = _cyl_x(radius=0.055, height=0.10, sections=16)
    crown.apply_translation([0.52, 0.9, 0.02])
    _set_colors(crown, case_col)
    parts.append(crown)

    if is_clock:
        for sx in [-0.28, 0.28]:
            bell = trimesh.creation.icosphere(subdivisions=2, radius=0.15)
            bell.apply_translation([sx, 1.42, 0.0])
            _set_colors(bell, [220, 180, 50, 255])
            parts.append(bell)
            leg = _cyl_y(radius=0.04, height=0.22, sections=12)
            leg.apply_translation([sx, 0.26, 0.0])
            _set_colors(leg, case_col)
            parts.append(leg)
    else:
        for sy, seg_tilt in [(1.58, -0.18), (0.22, 0.18)]:
            strap = trimesh.creation.box(extents=[0.36, 0.64, 0.07])
            strap.apply_transform(trimesh.transformations.rotation_matrix(seg_tilt, [1, 0, 0]))
            strap.apply_translation([0, sy, -0.04])
            _set_colors(strap, strap_col)
            parts.append(strap)
            lug = trimesh.creation.box(extents=[0.42, 0.14, 0.11])
            lug.apply_translation([0, 0.9 + (0.46 if sy > 1 else -0.46), 0.0])
            _set_colors(lug, case_col)
            parts.append(lug)

    return trimesh.util.concatenate(parts)


def _create_house(p: str) -> trimesh.Trimesh:
    parts = []
    wall_col = _extract_color(p, [228, 218, 200, 255])
    roof_col = [155, 58, 46, 255] if "wood" not in p else [95, 58, 36, 255]

    base = trimesh.creation.box(extents=[1.8, 0.10, 1.45])
    base.apply_translation([0, 0.05, 0])
    _set_colors(base, [110, 114, 120, 255])
    parts.append(base)

    walls = trimesh.creation.box(extents=[1.6, 0.95, 1.25])
    walls.apply_translation([0, 0.57, 0])
    _set_colors(walls, wall_col)
    parts.append(walls)

    for side, ang in [(-0.46, 0.58), (0.46, -0.58)]:
        roof_slab = trimesh.creation.box(extents=[1.12, 0.09, 1.48])
        roof_slab.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
        roof_slab.apply_translation([side, 1.28, 0])
        _set_colors(roof_slab, roof_col)
        parts.append(roof_slab)

    ridge = trimesh.creation.box(extents=[0.16, 0.16, 1.48])
    ridge.apply_translation([0, 1.54, 0])
    _set_colors(ridge, roof_col)
    parts.append(ridge)

    chimney = trimesh.creation.box(extents=[0.22, 0.58, 0.22])
    chimney.apply_translation([0.48, 1.56, -0.32])
    _set_colors(chimney, [135, 62, 52, 255])
    parts.append(chimney)

    door = trimesh.creation.box(extents=[0.34, 0.58, 0.06])
    door.apply_translation([0, 0.39, 0.63])
    _set_colors(door, [98, 56, 30, 255])
    parts.append(door)

    for wx in [-0.48, 0.48]:
        win = trimesh.creation.box(extents=[0.28, 0.28, 0.05])
        win.apply_translation([wx, 0.66, 0.63])
        _set_colors(win, [135, 200, 245, 255])
        parts.append(win)

    return trimesh.util.concatenate(parts)


def _create_apple_fruit(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [208, 36, 42, 255])
    if "orange" in p:
        col = [235, 128, 28, 255]
    elif "lemon" in p:
        col = [240, 215, 45, 255]
    elif "green" in p:
        col = [110, 195, 48, 255]

    for ang in np.linspace(0, 2 * math.pi, 6, endpoint=False):
        lobe = trimesh.creation.icosphere(subdivisions=3, radius=0.58)
        lobe.apply_scale([0.92, 0.96, 0.92])
        lobe.apply_translation([0.14 * math.cos(ang), 0.62, 0.14 * math.sin(ang)])
        _set_colors(lobe, col)
        parts.append(lobe)

    stem = _cyl_y(radius=0.04, height=0.34, sections=12)
    stem.apply_transform(trimesh.transformations.rotation_matrix(0.22, [0, 0, 1]))
    stem.apply_translation([0.03, 1.24, 0])
    _set_colors(stem, [92, 58, 30, 255])
    parts.append(stem)

    leaf = trimesh.creation.icosphere(subdivisions=2, radius=0.22)
    leaf.apply_scale([1.4, 0.2, 0.7])
    leaf.apply_transform(trimesh.transformations.rotation_matrix(0.35, [0, 0, 1]))
    leaf.apply_translation([0.26, 1.26, 0.06])
    _set_colors(leaf, [52, 158, 62, 255])
    parts.append(leaf)
    return trimesh.util.concatenate(parts)


def _create_cactus(p: str) -> trimesh.Trimesh:
    parts = []
    pot_col = [182, 92, 54, 255]
    green = [46, 148, 68, 255]

    pot = _cyl_y(radius=0.45, height=0.46, sections=28)
    pot.apply_translation([0, 0.23, 0])
    _set_colors(pot, pot_col)
    parts.append(pot)

    rim = _torus_y(major_radius=0.46, minor_radius=0.055)
    rim.apply_translation([0, 0.45, 0])
    _set_colors(rim, pot_col)
    parts.append(rim)

    soil = _cyl_y(radius=0.42, height=0.05, sections=24)
    soil.apply_translation([0, 0.44, 0])
    _set_colors(soil, [72, 50, 34, 255])
    parts.append(soil)

    trunk = trimesh.creation.capsule(radius=0.22, height=0.95, count=[16, 16])
    trunk.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    trunk.apply_translation([0, 0.98, 0])
    _set_colors(trunk, green)
    parts.append(trunk)

    for sx, h_off, arm_h in [(-0.34, 0.92, 0.44), (0.34, 1.06, 0.36)]:
        elbow = _cyl_x(radius=0.11, height=0.32, sections=16)
        elbow.apply_translation([sx * 0.55, h_off, 0])
        _set_colors(elbow, green)
        parts.append(elbow)

        arm = trimesh.creation.capsule(radius=0.11, height=arm_h, count=[12, 12])
        arm.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
        arm.apply_translation([sx, h_off + arm_h * 0.5, 0])
        _set_colors(arm, green)
        parts.append(arm)

    return trimesh.util.concatenate(parts)


def _create_quadruped(p: str) -> trimesh.Trimesh:
    parts = []
    is_robot = "robot" in p or "cyber" in p or "mech" in p
    body_col = _extract_color(p, [175, 185, 200, 255] if is_robot else [168, 114, 62, 255])
    accent_col = [0, 220, 255, 255] if is_robot else [38, 36, 34, 255]

    torso = trimesh.creation.box(extents=[0.46, 0.40, 1.05]) if is_robot else trimesh.creation.icosphere(subdivisions=3, radius=0.45)
    if not is_robot:
        torso.apply_scale([0.55, 0.52, 1.28])
    torso.apply_translation([0, 0.68, 0])
    _set_colors(torso, body_col)
    parts.append(torso)

    neck = _cyl_y(radius=0.14, height=0.34, sections=18)
    neck.apply_transform(trimesh.transformations.rotation_matrix(0.45, [1, 0, 0]))
    neck.apply_translation([0, 0.88, 0.50])
    _set_colors(neck, body_col)
    parts.append(neck)

    head = trimesh.creation.box(extents=[0.32, 0.28, 0.36]) if is_robot else trimesh.creation.icosphere(subdivisions=3, radius=0.22)
    head.apply_translation([0, 1.05, 0.65])
    _set_colors(head, body_col)
    parts.append(head)

    snout = trimesh.creation.box(extents=[0.18, 0.14, 0.24])
    snout.apply_translation([0, 0.99, 0.86])
    _set_colors(snout, body_col)
    parts.append(snout)

    nose = trimesh.creation.icosphere(subdivisions=2, radius=0.05)
    nose.apply_translation([0, 1.03, 0.98])
    _set_colors(nose, accent_col)
    parts.append(nose)

    for sx in [-0.11, 0.11]:
        ear = _cone_y(radius=0.06, height=0.18, sections=12)
        ear.apply_translation([sx, 1.24, 0.58])
        _set_colors(ear, accent_col if is_robot else body_col)
        parts.append(ear)
        eye = trimesh.creation.icosphere(subdivisions=1, radius=0.038)
        eye.apply_translation([sx * 0.8, 1.09, 0.82])
        _set_colors(eye, accent_col)
        parts.append(eye)

    for lx in [-0.18, 0.18]:
        for lz in [-0.36, 0.36]:
            leg = _cyl_y(radius=0.065, height=0.56, sections=16)
            leg.apply_translation([lx, 0.28, lz])
            _set_colors(leg, body_col)
            parts.append(leg)
            paw = trimesh.creation.box(extents=[0.14, 0.08, 0.18])
            paw.apply_translation([lx, 0.04, lz + 0.04])
            _set_colors(paw, accent_col if is_robot else body_col)
            parts.append(paw)

    tail = _cyl_y(radius=0.04, height=0.40, sections=12)
    tail.apply_transform(trimesh.transformations.rotation_matrix(-0.85, [1, 0, 0]))
    tail.apply_translation([0, 0.84, -0.62])
    _set_colors(tail, accent_col if is_robot else body_col)
    parts.append(tail)

    return trimesh.util.concatenate(parts)


def _create_dragon(p: str) -> trimesh.Trimesh:
    parts = []
    scale_col = _extract_color(p, [155, 34, 42, 255])
    wing_col = [215, 118, 48, 255]
    horn_col = [225, 198, 145, 255]

    body = trimesh.creation.icosphere(subdivisions=3, radius=0.45)
    body.apply_scale([0.75, 0.72, 1.45])
    body.apply_translation([0, 0.65, 0])
    _set_colors(body, scale_col)
    parts.append(body)

    neck = _cyl_y(radius=0.17, height=0.65, sections=18)
    neck.apply_transform(trimesh.transformations.rotation_matrix(0.55, [1, 0, 0]))
    neck.apply_translation([0, 1.05, 0.62])
    _set_colors(neck, scale_col)
    parts.append(neck)

    head = trimesh.creation.box(extents=[0.28, 0.24, 0.52])
    head.apply_translation([0, 1.32, 0.92])
    _set_colors(head, scale_col)
    parts.append(head)

    for sx in [-0.11, 0.11]:
        horn = _cone_y(radius=0.045, height=0.34, sections=12)
        horn.apply_transform(trimesh.transformations.rotation_matrix(-0.65, [1, 0, 0]))
        horn.apply_translation([sx, 1.48, 0.68])
        _set_colors(horn, horn_col)
        parts.append(horn)

        wing = trimesh.creation.box(extents=[1.25, 0.04, 0.72])
        wing.apply_transform(trimesh.transformations.rotation_matrix(0.32 if sx > 0 else -0.32, [0, 0, 1]))
        wing.apply_translation([sx * 7.2, 1.02, -0.05])
        _set_colors(wing, wing_col)
        parts.append(wing)

        for lz in [-0.36, 0.36]:
            leg = _cyl_y(radius=0.08, height=0.52, sections=14)
            leg.apply_translation([sx * 2.4, 0.26, lz])
            _set_colors(leg, scale_col)
            parts.append(leg)

    tail = _cone_y(radius=0.18, height=1.25, sections=16)
    tail.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    tail.apply_translation([0, 0.54, -1.15])
    _set_colors(tail, scale_col)
    parts.append(tail)
    return trimesh.util.concatenate(parts)


def _create_bird_penguin(p: str) -> trimesh.Trimesh:
    parts = []
    body_col = _extract_color(p, [34, 40, 52, 255] if "penguin" in p else [88, 128, 178, 255])

    body = trimesh.creation.icosphere(subdivisions=3, radius=0.45)
    body.apply_scale([0.78, 1.15, 0.75])
    body.apply_translation([0, 0.64, 0])
    _set_colors(body, body_col)
    parts.append(body)

    belly = trimesh.creation.icosphere(subdivisions=3, radius=0.38)
    belly.apply_scale([0.68, 0.96, 0.45])
    belly.apply_translation([0, 0.58, 0.19])
    _set_colors(belly, [240, 242, 246, 255])
    parts.append(belly)

    head = trimesh.creation.icosphere(subdivisions=3, radius=0.28)
    head.apply_translation([0, 1.24, 0.06])
    _set_colors(head, body_col)
    parts.append(head)

    beak = _cone_y(radius=0.075, height=0.26, sections=16)
    beak.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    beak.apply_translation([0, 1.22, 0.36])
    _set_colors(beak, [240, 165, 32, 255])
    parts.append(beak)

    wing_spread = 0.25 if "penguin" in p else 0.75
    for sx in [-1, 1]:
        wing = trimesh.creation.box(extents=[wing_spread * 2, 0.06, 0.32])
        wing.apply_transform(trimesh.transformations.rotation_matrix(sx * -0.45, [0, 0, 1]))
        wing.apply_translation([sx * (0.38 + wing_spread * 0.4), 0.74, -0.04])
        _set_colors(wing, body_col)
        parts.append(wing)

        foot = trimesh.creation.box(extents=[0.16, 0.05, 0.24])
        foot.apply_translation([sx * 0.18, 0.025, 0.10])
        _set_colors(foot, [235, 145, 35, 255])
        parts.append(foot)

    return trimesh.util.concatenate(parts)


def _create_fish(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [45, 145, 215, 255])

    body = trimesh.creation.icosphere(subdivisions=3, radius=0.50)
    body.apply_scale([0.45, 0.65, 1.45])
    body.apply_translation([0, 0.72, 0.05])
    _set_colors(body, col)
    parts.append(body)

    dorsal = _cone_y(radius=0.16, height=0.45, sections=12)
    dorsal.apply_transform(trimesh.transformations.rotation_matrix(-0.35, [1, 0, 0]))
    dorsal.apply_translation([0, 1.12, -0.05])
    _set_colors(dorsal, col)
    parts.append(dorsal)

    tail = _cone_y(radius=0.34, height=0.48, sections=8)
    tail.apply_scale([0.22, 1.0, 1.0])
    tail.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    tail.apply_translation([0, 0.72, -0.82])
    _set_colors(tail, col)
    parts.append(tail)

    for sx in [-1, 1]:
        fin = trimesh.creation.box(extents=[0.36, 0.03, 0.18])
        fin.apply_transform(trimesh.transformations.rotation_matrix(sx * 0.35, [0, 1, 0]))
        fin.apply_translation([sx * 0.32, 0.62, 0.18])
        _set_colors(fin, col)
        parts.append(fin)

    return trimesh.util.concatenate(parts)


def _create_butterfly(p: str) -> trimesh.Trimesh:
    parts = []
    wing_col = _extract_color(p, [235, 130, 35, 255])

    body = trimesh.creation.capsule(radius=0.065, height=0.72, count=[12, 12])
    body.apply_translation([0, 0.75, 0])
    _set_colors(body, [28, 30, 36, 255])
    parts.append(body)

    for sx in [-1, 1]:
        upper = trimesh.creation.icosphere(subdivisions=3, radius=0.42)
        upper.apply_scale([1.25, 0.06, 0.85])
        upper.apply_transform(trimesh.transformations.rotation_matrix(sx * -0.35, [0, 0, 1]))
        upper.apply_translation([sx * 0.56, 0.86, 0.18])
        _set_colors(upper, wing_col)
        parts.append(upper)

        lower = trimesh.creation.icosphere(subdivisions=3, radius=0.32)
        lower.apply_scale([1.05, 0.06, 0.75])
        lower.apply_transform(trimesh.transformations.rotation_matrix(sx * -0.25, [0, 0, 1]))
        lower.apply_translation([sx * 0.44, 0.80, -0.22])
        _set_colors(lower, wing_col)
        parts.append(lower)

    return trimesh.util.concatenate(parts)


def _create_flower(p: str) -> trimesh.Trimesh:
    parts = []
    petal_col = _extract_color(p, [225, 58, 108, 255])
    if "sunflower" in p:
        petal_col = [245, 200, 35, 255]

    pot = _cyl_y(radius=0.34, height=0.40, sections=24)
    pot.apply_translation([0, 0.20, 0])
    _set_colors(pot, [175, 92, 56, 255])
    parts.append(pot)

    stem = _cyl_y(radius=0.04, height=0.88, sections=16)
    stem.apply_translation([0, 0.82, 0])
    _set_colors(stem, [46, 148, 64, 255])
    parts.append(stem)

    center = trimesh.creation.icosphere(subdivisions=3, radius=0.18)
    center.apply_scale([1.0, 0.45, 1.0])
    center.apply_translation([0, 1.28, 0])
    _set_colors(center, [242, 185, 42, 255] if "sunflower" not in p else [65, 42, 24, 255])
    parts.append(center)

    for ang in np.linspace(0, 2 * math.pi, 10, endpoint=False):
        petal = trimesh.creation.icosphere(subdivisions=2, radius=0.22)
        petal.apply_scale([1.4, 0.22, 0.72])
        petal.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 1, 0]))
        petal.apply_translation([0.32 * math.cos(ang), 1.27, 0.32 * math.sin(ang)])
        _set_colors(petal, petal_col)
        parts.append(petal)

    return trimesh.util.concatenate(parts)


def _create_snowman(p: str) -> trimesh.Trimesh:
    parts = []
    snow = [242, 246, 252, 255]
    for r, y in [(0.48, 0.45), (0.34, 1.06), (0.24, 1.52)]:
        ball = trimesh.creation.icosphere(subdivisions=3, radius=r)
        ball.apply_translation([0, y, 0])
        _set_colors(ball, snow)
        parts.append(ball)

    scarf = _torus_y(major_radius=0.25, minor_radius=0.05)
    scarf.apply_translation([0, 1.32, 0])
    _set_colors(scarf, _extract_color(p, [215, 38, 46, 255]))
    parts.append(scarf)

    nose = _cone_y(radius=0.045, height=0.24, sections=14)
    nose.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    nose.apply_translation([0, 1.52, 0.30])
    _set_colors(nose, [240, 122, 28, 255])
    parts.append(nose)

    brim = _cyl_y(radius=0.30, height=0.04, sections=24)
    brim.apply_translation([0, 1.72, 0])
    _set_colors(brim, [24, 26, 32, 255])
    parts.append(brim)
    crown = _cyl_y(radius=0.19, height=0.32, sections=24)
    crown.apply_translation([0, 1.88, 0])
    _set_colors(crown, [24, 26, 32, 255])
    parts.append(crown)
    return trimesh.util.concatenate(parts)


def _create_train(p: str) -> trimesh.Trimesh:
    parts = []
    body_col = _extract_color(p, [34, 38, 46, 255])
    accent_col = [215, 48, 42, 255]

    chassis = trimesh.creation.box(extents=[0.72, 0.14, 2.2])
    chassis.apply_translation([0, 0.32, 0])
    _set_colors(chassis, [24, 26, 30, 255])
    parts.append(chassis)

    boiler = _cyl_z(radius=0.32, height=1.35, sections=28)
    boiler.apply_translation([0, 0.68, 0.28])
    _set_colors(boiler, body_col)
    parts.append(boiler)

    cab = trimesh.creation.box(extents=[0.70, 0.85, 0.72])
    cab.apply_translation([0, 0.80, -0.72])
    _set_colors(cab, accent_col)
    parts.append(cab)

    stack = _cyl_y(radius=0.10, height=0.40, sections=18)
    stack.apply_translation([0, 1.12, 0.72])
    _set_colors(stack, [220, 175, 50, 255])
    parts.append(stack)

    for sx in [-0.36, 0.36]:
        for sz in [-0.68, 0.0, 0.68]:
            wheel = _cyl_x(radius=0.20, height=0.08, sections=20)
            wheel.apply_translation([sx, 0.20, sz])
            _set_colors(wheel, accent_col)
            parts.append(wheel)

    return trimesh.util.concatenate(parts)


def _create_submarine(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [42, 52, 64, 255])

    hull = trimesh.creation.icosphere(subdivisions=3, radius=0.45)
    hull.apply_scale([0.85, 0.85, 2.85])
    hull.apply_translation([0, 0.62, 0])
    _set_colors(hull, col)
    parts.append(hull)

    sail = trimesh.creation.box(extents=[0.24, 0.48, 0.68])
    sail.apply_translation([0, 1.06, 0.12])
    _set_colors(sail, col)
    parts.append(sail)

    periscope = _cyl_y(radius=0.03, height=0.35, sections=12)
    periscope.apply_translation([0, 1.44, 0.20])
    _set_colors(periscope, [205, 212, 224, 255])
    parts.append(periscope)

    prop = trimesh.creation.box(extents=[0.46, 0.08, 0.04])
    prop.apply_translation([0, 0.62, -1.32])
    _set_colors(prop, [225, 182, 54, 255])
    parts.append(prop)
    return trimesh.util.concatenate(parts)


def _create_satellite(p: str) -> trimesh.Trimesh:
    parts = []
    bus = _cyl_y(radius=0.38, height=0.72, sections=6)
    bus.apply_translation([0, 0.9, 0])
    _set_colors(bus, [228, 182, 48, 255])
    parts.append(bus)

    dish = trimesh.creation.cone(radius=0.36, height=0.18, sections=24)
    dish.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    dish.apply_translation([0, 0.9, 0.52])
    _set_colors(dish, [225, 230, 238, 255])
    parts.append(dish)

    for sx in [-1.05, 1.05]:
        panel = trimesh.creation.box(extents=[1.25, 0.04, 0.56])
        panel.apply_translation([sx, 0.9, 0])
        _set_colors(panel, [24, 72, 168, 255])
        parts.append(panel)

    return trimesh.util.concatenate(parts)


def _create_coffee_maker(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [34, 38, 46, 255])

    base = trimesh.creation.box(extents=[0.95, 0.14, 1.05])
    base.apply_translation([0, 0.07, 0])
    _set_colors(base, col)
    parts.append(base)

    tower = trimesh.creation.box(extents=[0.85, 1.25, 0.45])
    tower.apply_translation([0, 0.72, -0.28])
    _set_colors(tower, col)
    parts.append(tower)

    brew_head = trimesh.creation.box(extents=[0.78, 0.24, 0.62])
    brew_head.apply_translation([0, 1.24, 0.20])
    _set_colors(brew_head, [185, 192, 202, 255])
    parts.append(brew_head)

    carafe = _cyl_y(radius=0.28, height=0.58, sections=24)
    carafe.apply_translation([0, 0.43, 0.24])
    _set_colors(carafe, [65, 42, 28, 255])
    parts.append(carafe)
    return trimesh.util.concatenate(parts)


def _create_windmill(p: str) -> trimesh.Trimesh:
    parts = []
    tower = trimesh.creation.cone(radius=0.52, height=1.65, sections=16)
    tower.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    tower.apply_translation([0, 0.82, 0])
    _set_colors(tower, [222, 214, 202, 255])
    parts.append(tower)

    cap = _cone_y(radius=0.40, height=0.42, sections=16)
    cap.apply_translation([0, 1.72, 0])
    _set_colors(cap, [155, 58, 46, 255])
    parts.append(cap)

    hub = _cyl_z(radius=0.09, height=0.28, sections=16)
    hub.apply_translation([0, 1.48, 0.36])
    _set_colors(hub, [92, 58, 32, 255])
    parts.append(hub)

    for k in range(4):
        ang = k * (math.pi / 2) + 0.35
        blade = trimesh.creation.box(extents=[0.16, 0.92, 0.03])
        blade.apply_translation([0, 0.46, 0])
        blade.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1]))
        blade.apply_translation([0, 1.48, 0.46])
        _set_colors(blade, [242, 236, 224, 255])
        parts.append(blade)

    return trimesh.util.concatenate(parts)


def _create_bridge(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [165, 170, 178, 255])

    deck = trimesh.creation.box(extents=[2.6, 0.14, 0.72])
    deck.apply_translation([0, 0.56, 0])
    _set_colors(deck, [95, 100, 110, 255])
    parts.append(deck)

    for sx in [-0.75, 0.75]:
        for sz in [-0.28, 0.28]:
            tower = trimesh.creation.box(extents=[0.14, 1.45, 0.14])
            tower.apply_translation([sx, 0.725, sz])
            _set_colors(tower, col)
            parts.append(tower)
        pier = trimesh.creation.box(extents=[0.28, 0.56, 0.68])
        pier.apply_translation([sx, 0.28, 0])
        _set_colors(pier, col)
        parts.append(pier)

    return trimesh.util.concatenate(parts)


def _create_shoe(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [38, 118, 225, 255])

    sole = trimesh.creation.box(extents=[0.52, 0.14, 1.35])
    sole.apply_translation([0, 0.07, 0])
    _set_colors(sole, [240, 242, 246, 255])
    parts.append(sole)

    heel = trimesh.creation.box(extents=[0.48, 0.42, 0.62])
    heel.apply_translation([0, 0.34, -0.34])
    _set_colors(heel, col)
    parts.append(heel)

    toe = trimesh.creation.icosphere(subdivisions=3, radius=0.28)
    toe.apply_scale([0.92, 0.55, 1.45])
    toe.apply_translation([0, 0.22, 0.26])
    _set_colors(toe, col)
    parts.append(toe)
    return trimesh.util.concatenate(parts)


def _create_glasses(p: str) -> trimesh.Trimesh:
    parts = []
    frame_col = _extract_color(p, [28, 30, 36, 255])

    for sx in [-0.38, 0.38]:
        rim = trimesh.creation.torus(major_radius=0.26, minor_radius=0.035, major_sections=28, minor_sections=12)
        rim.apply_translation([sx, 0.45, 0.45])
        _set_colors(rim, frame_col)
        parts.append(rim)

        lens = _cyl_z(radius=0.24, height=0.02, sections=24)
        lens.apply_translation([sx, 0.45, 0.45])
        _set_colors(lens, [45, 95, 155, 220])
        parts.append(lens)

        arm = trimesh.creation.box(extents=[0.04, 0.05, 0.95])
        arm.apply_translation([sx * 1.65, 0.48, -0.02])
        _set_colors(arm, frame_col)
        parts.append(arm)

    bridge = trimesh.creation.box(extents=[0.24, 0.04, 0.04])
    bridge.apply_translation([0, 0.48, 0.45])
    _set_colors(bridge, frame_col)
    parts.append(bridge)
    return trimesh.util.concatenate(parts)


def _create_book(p: str) -> trimesh.Trimesh:
    parts = []
    cover_col = _extract_color(p, [132, 42, 48, 255])

    bottom_cov = trimesh.creation.box(extents=[1.1, 0.05, 1.5])
    bottom_cov.apply_translation([0, 0.025, 0])
    _set_colors(bottom_cov, cover_col)
    parts.append(bottom_cov)

    pages = trimesh.creation.box(extents=[1.02, 0.22, 1.42])
    pages.apply_translation([0.02, 0.16, 0])
    _set_colors(pages, [242, 236, 220, 255])
    parts.append(pages)

    top_cov = trimesh.creation.box(extents=[1.1, 0.05, 1.5])
    top_cov.apply_translation([0, 0.295, 0])
    _set_colors(top_cov, cover_col)
    parts.append(top_cov)

    spine = trimesh.creation.box(extents=[0.06, 0.32, 1.5])
    spine.apply_translation([-0.54, 0.16, 0])
    _set_colors(spine, [215, 175, 52, 255])
    parts.append(spine)
    return trimesh.util.concatenate(parts)


def _create_hat(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [48, 62, 138, 255])
    is_wizard = "wizard" in p or "witch" in p or "magic" in p

    brim = _cyl_y(radius=0.68, height=0.04, sections=36)
    brim.apply_translation([0, 0.12, 0])
    _set_colors(brim, col)
    parts.append(brim)

    if is_wizard:
        cone = _cone_y(radius=0.38, height=1.15, sections=28)
        cone.apply_transform(trimesh.transformations.rotation_matrix(-0.15, [0, 0, 1]))
        cone.apply_translation([0.05, 0.68, 0])
        _set_colors(cone, col)
        parts.append(cone)
    else:
        dome = trimesh.creation.icosphere(subdivisions=3, radius=0.42)
        dome.apply_translation([0, 0.24, 0])
        _set_colors(dome, col)
        parts.append(dome)

    band = _torus_y(major_radius=0.40, minor_radius=0.035)
    band.apply_translation([0, 0.16, 0])
    _set_colors(band, [225, 182, 52, 255])
    parts.append(band)
    return trimesh.util.concatenate(parts)


def _create_umbrella(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [205, 38, 52, 255])

    shaft = _cyl_y(radius=0.028, height=1.45, sections=16)
    shaft.apply_translation([0, 0.85, 0])
    _set_colors(shaft, [40, 42, 48, 255])
    parts.append(shaft)

    handle = _cyl_y(radius=0.05, height=0.22, sections=16)
    handle.apply_translation([0, 0.11, 0])
    _set_colors(handle, [120, 74, 40, 255])
    parts.append(handle)

    canopy = _cone_y(radius=0.95, height=0.45, sections=8)
    canopy.apply_translation([0, 1.48, 0])
    _set_colors(canopy, col)
    parts.append(canopy)
    return trimesh.util.concatenate(parts)


def _create_lantern(p: str) -> trimesh.Trimesh:
    parts = []
    frame_col = _extract_color(p, [38, 42, 50, 255])

    base = _cyl_y(radius=0.38, height=0.14, sections=8)
    base.apply_translation([0, 0.07, 0])
    _set_colors(base, frame_col)
    parts.append(base)

    core = _cyl_y(radius=0.24, height=0.72, sections=24)
    core.apply_translation([0, 0.50, 0])
    _set_colors(core, [255, 198, 72, 255])
    parts.append(core)

    for ang in np.linspace(0, 2 * math.pi, 4, endpoint=False):
        post = _cyl_y(radius=0.032, height=0.78, sections=10)
        post.apply_translation([0.30 * math.cos(ang), 0.52, 0.30 * math.sin(ang)])
        _set_colors(post, frame_col)
        parts.append(post)

    cap = _cone_y(radius=0.44, height=0.34, sections=8)
    cap.apply_translation([0, 1.06, 0])
    _set_colors(cap, frame_col)
    parts.append(cap)

    ring = trimesh.creation.torus(major_radius=0.12, minor_radius=0.025, major_sections=20, minor_sections=10)
    ring.apply_translation([0, 1.32, 0])
    _set_colors(ring, [215, 175, 55, 255])
    parts.append(ring)
    return trimesh.util.concatenate(parts)


def _create_microphone_speaker(p: str) -> trimesh.Trimesh:
    parts = []
    if _match(p, ["speaker", "subwoofer", "boombox"]):
        cab = trimesh.creation.box(extents=[0.90, 1.45, 0.72])
        cab.apply_translation([0, 0.725, 0])
        _set_colors(cab, _extract_color(p, [34, 36, 42, 255]))
        parts.append(cab)
        for r, y in [(0.28, 0.48), (0.16, 1.12)]:
            cone = _cyl_z(radius=r, height=0.06, sections=28)
            cone.apply_translation([0, y, 0.36])
            _set_colors(cone, [18, 20, 24, 255])
            parts.append(cone)
            ring = trimesh.creation.torus(major_radius=r, minor_radius=0.025, major_sections=28, minor_sections=10)
            ring.apply_translation([0, y, 0.38])
            _set_colors(ring, [190, 196, 208, 255])
            parts.append(ring)
    else:
        base = _cyl_y(radius=0.34, height=0.06, sections=28)
        base.apply_translation([0, 0.03, 0])
        _set_colors(base, [28, 30, 36, 255])
        parts.append(base)
        shaft = _cyl_y(radius=0.035, height=0.95, sections=16)
        shaft.apply_translation([0, 0.52, 0])
        _set_colors(shaft, [48, 52, 60, 255])
        parts.append(shaft)
        body = _cyl_y(radius=0.10, height=0.45, sections=20)
        body.apply_translation([0, 1.12, 0])
        _set_colors(body, _extract_color(p, [38, 42, 52, 255]))
        parts.append(body)
        head = trimesh.creation.icosphere(subdivisions=3, radius=0.18)
        head.apply_translation([0, 1.44, 0])
        _set_colors(head, [195, 202, 214, 255])
        parts.append(head)
    return trimesh.util.concatenate(parts)


def _create_key_or_lock(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [222, 178, 52, 255])
    if _match(p, ["lock", "padlock"]):
        body = trimesh.creation.box(extents=[0.88, 0.85, 0.34])
        body.apply_translation([0, 0.425, 0])
        _set_colors(body, col)
        parts.append(body)
        shackle = trimesh.creation.torus(major_radius=0.28, minor_radius=0.06, major_sections=28, minor_sections=12)
        shackle.apply_translation([0, 0.92, 0])
        _set_colors(shackle, [205, 212, 222, 255])
        parts.append(shackle)
    else:
        bow = trimesh.creation.torus(major_radius=0.28, minor_radius=0.06, major_sections=28, minor_sections=12)
        bow.apply_translation([0, 0.32, 0])
        _set_colors(bow, col)
        parts.append(bow)
        shaft = _cyl_y(radius=0.055, height=1.15, sections=16)
        shaft.apply_translation([0, 1.12, 0])
        _set_colors(shaft, col)
        parts.append(shaft)
        for ty, tw in [(1.42, 0.24), (1.58, 0.18)]:
            tooth = trimesh.creation.box(extents=[tw, 0.08, 0.05])
            tooth.apply_translation([tw * 0.5 + 0.03, ty, 0])
            _set_colors(tooth, col)
            parts.append(tooth)
    return trimesh.util.concatenate(parts)


def _create_cake_donut_pizza(p: str) -> trimesh.Trimesh:
    parts = []
    if _match(p, ["donut", "doughnut", "bagel"]):
        dough = _torus_y(major_radius=0.52, minor_radius=0.22, major_sections=36)
        dough.apply_translation([0, 0.24, 0])
        _set_colors(dough, [208, 152, 88, 255])
        parts.append(dough)
        icing = _torus_y(major_radius=0.52, minor_radius=0.21, major_sections=36)
        icing.apply_translation([0, 0.27, 0])
        _set_colors(icing, _extract_color(p, [235, 92, 152, 255]))
        parts.append(icing)
    else:
        plate = _cyl_y(radius=0.78, height=0.06, sections=32)
        plate.apply_translation([0, 0.03, 0])
        _set_colors(plate, [238, 240, 246, 255])
        parts.append(plate)
        tier1 = _cyl_y(radius=0.62, height=0.45, sections=32)
        tier1.apply_translation([0, 0.28, 0])
        _set_colors(tier1, _extract_color(p, [242, 195, 205, 255]))
        parts.append(tier1)
        tier2 = _cyl_y(radius=0.42, height=0.38, sections=28)
        tier2.apply_translation([0, 0.68, 0])
        _set_colors(tier2, [245, 236, 222, 255])
        parts.append(tier2)
        candle = _cyl_y(radius=0.03, height=0.25, sections=12)
        candle.apply_translation([0, 0.99, 0])
        _set_colors(candle, [245, 205, 52, 255])
        parts.append(candle)
    return trimesh.util.concatenate(parts)


def _create_compass_anchor_chess(p: str) -> trimesh.Trimesh:
    parts = []
    col = _extract_color(p, [220, 178, 52, 255])
    if _match(p, ["anchor"]):
        shank = _cyl_y(radius=0.065, height=1.45, sections=18)
        shank.apply_translation([0, 0.80, 0])
        _set_colors(shank, [110, 118, 128, 255])
        parts.append(shank)
        stock = _cyl_x(radius=0.045, height=0.82, sections=16)
        stock.apply_translation([0, 1.32, 0])
        _set_colors(stock, [110, 118, 128, 255])
        parts.append(stock)
        fluke = trimesh.creation.box(extents=[1.05, 0.14, 0.14])
        fluke.apply_translation([0, 0.16, 0])
        _set_colors(fluke, [110, 118, 128, 255])
        parts.append(fluke)
        ring = trimesh.creation.torus(major_radius=0.14, minor_radius=0.03, major_sections=20, minor_sections=10)
        ring.apply_translation([0, 1.60, 0])
        _set_colors(ring, col)
        parts.append(ring)
    elif _match(p, ["chess", "pawn", "queen", "knight", "bishop", "rook"]):
        c = [235, 230, 218, 255] if "white" in p else [38, 40, 48, 255]
        base = _cyl_y(radius=0.40, height=0.14, sections=28)
        base.apply_translation([0, 0.07, 0])
        _set_colors(base, c)
        parts.append(base)
        shaft = _cone_y(radius=0.28, height=0.95, sections=24)
        shaft.apply_translation([0, 0.60, 0])
        _set_colors(shaft, c)
        parts.append(shaft)
        collar = _torus_y(major_radius=0.22, minor_radius=0.04)
        collar.apply_translation([0, 1.02, 0])
        _set_colors(collar, c)
        parts.append(collar)
        finial = trimesh.creation.icosphere(subdivisions=3, radius=0.20)
        finial.apply_translation([0, 1.24, 0])
        _set_colors(finial, c)
        parts.append(finial)
    else:
        ring = trimesh.creation.torus(major_radius=0.52, minor_radius=0.07, major_sections=36, minor_sections=14)
        ring.apply_translation([0, 0.65, 0])
        _set_colors(ring, col)
        parts.append(ring)
        dial = _cyl_z(radius=0.46, height=0.08, sections=32)
        dial.apply_translation([0, 0.65, 0])
        _set_colors(dial, [238, 234, 224, 255])
        parts.append(dial)
        needle = _cone_y(radius=0.07, height=0.68, sections=10)
        needle.apply_translation([0, 0.68, 0.06])
        _set_colors(needle, [215, 42, 42, 255])
        parts.append(needle)
    return trimesh.util.concatenate(parts)


def _rot_x(mesh: trimesh.Trimesh, angle: float) -> trimesh.Trimesh:
    mesh.apply_transform(trimesh.transformations.rotation_matrix(angle, [1, 0, 0]))
    return mesh


def _rot_y(mesh: trimesh.Trimesh, angle: float) -> trimesh.Trimesh:
    mesh.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 1, 0]))
    return mesh


def _rot_z(mesh: trimesh.Trimesh, angle: float) -> trimesh.Trimesh:
    mesh.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 0, 1]))
    return mesh


def _create_fan(p: str) -> trimesh.Trimesh:
    """Multi-part 3D fan: pedestal/table oscillating fan, ceiling fan, or square exhaust fan."""
    parts = []
    primary = _extract_color(p, [190, 210, 228, 255])
    chassis = [46, 52, 62, 255] if "white" not in p else [232, 236, 242, 255]
    chrome = [188, 198, 212, 255]
    accent = [235, 165, 45, 255] if "gold" in p or "brass" in p else [65, 165, 240, 255]

    if any(w in p for w in ["ceiling", "hanging", "overhead"]):
        # Ceiling canopy + downrod + motor drum + 5 pitched wood/matte blades + light globe
        canopy = _cone_y(0.14, 0.11, 24)
        _rot_x(canopy, math.pi)
        canopy.apply_translation([0, 1.56, 0])
        _set_colors(canopy, chrome)
        parts.append(canopy)

        rod = _cyl_y(0.036, 0.36, 18)
        rod.apply_translation([0, 1.36, 0])
        _set_colors(rod, chrome)
        parts.append(rod)

        motor = _cyl_y(0.22, 0.14, 28)
        motor.apply_translation([0, 1.16, 0])
        _set_colors(motor, chassis)
        parts.append(motor)

        trim = _torus_y(0.22, 0.025, 28)
        trim.apply_translation([0, 1.12, 0])
        _set_colors(trim, accent)
        parts.append(trim)

        blade_col = _extract_color(p, [145, 92, 52, 255])
        for i in range(5):
            angle = 2 * math.pi * i / 5
            arm = trimesh.creation.box(extents=[0.18, 0.03, 0.065])
            arm.apply_translation([0.24, 1.17, 0])
            _set_colors(arm, chrome)
            _rot_y(arm, angle)
            parts.append(arm)

            blade = trimesh.creation.box(extents=[0.74, 0.026, 0.175])
            _rot_x(blade, 0.22)
            blade.apply_translation([0.62, 1.17, 0])
            _set_colors(blade, blade_col)
            _rot_y(blade, angle)
            parts.append(blade)

        light_bowl = trimesh.creation.icosphere(subdivisions=3, radius=0.15)
        light_bowl.apply_scale([1.0, 0.65, 1.0])
        light_bowl.apply_translation([0, 1.04, 0])
        _set_colors(light_bowl, [252, 244, 212, 255])
        parts.append(light_bowl)
        return trimesh.util.concatenate(parts)

    if any(w in p for w in ["exhaust", "box fan", "square"]):
        # Square outer housing shroud + circular ring + 5 pitched rotor blades + rear louver ribs
        for x, y, w, h in [
            (-0.52, 0.64, 0.09, 1.12),
            (0.52, 0.64, 0.09, 1.12),
            (0.0, 1.16, 1.12, 0.09),
            (0.0, 0.12, 1.12, 0.09),
        ]:
            frame = trimesh.creation.box(extents=[w, h, 0.24])
            frame.apply_translation([x, y, 0])
            _set_colors(frame, chassis)
            parts.append(frame)

        for fx in [-0.36, 0.36]:
            foot = trimesh.creation.box(extents=[0.16, 0.05, 0.38])
            foot.apply_translation([fx, 0.04, 0])
            _set_colors(foot, chassis)
            parts.append(foot)

        shroud = _torus_y(0.45, 0.04, 32)
        _rot_x(shroud, math.pi / 2)
        shroud.apply_translation([0, 0.64, 0.08])
        _set_colors(shroud, chrome)
        parts.append(shroud)

        hub = _cyl_z(0.11, 0.14, 24)
        hub.apply_translation([0, 0.64, 0])
        _set_colors(hub, chassis)
        parts.append(hub)

        for i in range(5):
            angle = 2 * math.pi * i / 5
            blade = trimesh.creation.box(extents=[0.18, 0.32, 0.026])
            _rot_y(blade, 0.42)
            blade.apply_translation([0, 0.22, 0])
            _rot_z(blade, angle)
            blade.apply_translation([0, 0.64, 0.02])
            _set_colors(blade, primary)
            parts.append(blade)

        return trimesh.util.concatenate(parts)

    # Default: Pedestal / Standing / Table / Desk Fan
    is_desk = any(w in p for w in ["table", "desk", "mini", "small", "portable"])
    base_r = 0.34 if is_desk else 0.42
    stand_h = 0.30 if is_desk else 0.84
    cage_r = 0.46 if is_desk else 0.54
    hub_y = 0.08 + stand_h + cage_r * 0.72

    # Weighted circular stepped base
    base_disc = _cyl_y(base_r, 0.055, 32)
    base_disc.apply_translation([0, 0.028, 0])
    _set_colors(base_disc, chassis)
    parts.append(base_disc)

    base_hub = _cyl_y(base_r * 0.54, 0.048, 28)
    base_hub.apply_translation([0, 0.072, -0.05])
    _set_colors(base_hub, chassis)
    parts.append(base_hub)

    base_trim = _torus_y(base_r * 0.96, 0.024, 32)
    base_trim.apply_translation([0, 0.046, 0])
    _set_colors(base_trim, chrome)
    parts.append(base_trim)

    # Front base speed control panel + buttons
    panel = trimesh.creation.box(extents=[0.16, 0.036, 0.12])
    panel.apply_translation([0, 0.068, base_r * 0.52])
    _set_colors(panel, [62, 70, 84, 255])
    parts.append(panel)
    for idx, bx in enumerate([-0.045, 0.0, 0.045]):
        btn = _cyl_y(0.018, 0.028, 12)
        btn.apply_translation([bx, 0.092, base_r * 0.52])
        _set_colors(btn, accent if idx == 2 else chrome)
        parts.append(btn)

    # Vertical telescoping chrome column anchored to rear of base and motor yoke
    col_z = -0.10
    lower_h = stand_h * 0.55
    lower_col = _cyl_y(0.052, lower_h, 22)
    lower_col.apply_translation([0, 0.08 + lower_h / 2, col_z])
    _set_colors(lower_col, chassis)
    parts.append(lower_col)

    upper_h = (hub_y - 0.12) - 0.08
    upper_col = _cyl_y(0.038, upper_h, 22)
    upper_col.apply_translation([0, 0.08 + upper_h / 2, col_z])
    _set_colors(upper_col, chrome)
    parts.append(upper_col)

    collar = _cyl_y(0.064, 0.065, 22)
    collar.apply_translation([0, 0.08 + lower_h, col_z])
    _set_colors(collar, accent)
    parts.append(collar)

    yoke = trimesh.creation.box(extents=[0.11, 0.12, 0.11])
    yoke.apply_translation([0, hub_y - 0.13, col_z])
    _set_colors(yoke, chassis)
    parts.append(yoke)

    # Rear cylindrical motor nacelle + rounded cap + oscillation pin
    motor = _cyl_z(0.135, 0.30, 26)
    motor.apply_translation([0, hub_y, -0.15])
    _set_colors(motor, chassis)
    parts.append(motor)

    motor_cap = trimesh.creation.icosphere(subdivisions=2, radius=0.132)
    motor_cap.apply_scale([1.0, 1.0, 0.65])
    motor_cap.apply_translation([0, hub_y, -0.30])
    _set_colors(motor_cap, chassis)
    parts.append(motor_cap)

    osc_pin = _cyl_y(0.026, 0.065, 14)
    osc_pin.apply_translation([0, hub_y + 0.15, -0.22])
    _set_colors(osc_pin, chrome)
    parts.append(osc_pin)

    # Rotor hub + nose spinner + 5 clearly pitched airfoil blades
    rotor_z = 0.06
    rotor_hub = _cyl_z(0.092, 0.11, 24)
    rotor_hub.apply_translation([0, hub_y, rotor_z])
    _set_colors(rotor_hub, chassis)
    parts.append(rotor_hub)

    spinner = trimesh.creation.icosphere(subdivisions=2, radius=0.088)
    spinner.apply_scale([1.0, 1.0, 0.7])
    spinner.apply_translation([0, hub_y, rotor_z + 0.055])
    _set_colors(spinner, chrome)
    parts.append(spinner)

    blade_span = cage_r * 0.72
    blade_w = cage_r * 0.40
    for i in range(5):
        angle = 2 * math.pi * i / 5
        arm = trimesh.creation.box(extents=[0.065, blade_span * 0.35, 0.026])
        arm.apply_translation([0, blade_span * 0.25, 0])
        _rot_y(arm, 0.38)
        _rot_z(arm, angle)
        arm.apply_translation([0, hub_y, rotor_z])
        _set_colors(arm, chrome)
        parts.append(arm)

        paddle = trimesh.creation.box(extents=[blade_w, blade_span * 0.65, 0.025])
        paddle.apply_translation([0, blade_span * 0.56, 0])
        _rot_y(paddle, 0.44)
        _rot_z(paddle, angle)
        paddle.apply_translation([0, hub_y, rotor_z])
        _set_colors(paddle, primary)
        parts.append(paddle)

        tip = _cyl_z(blade_w * 0.48, 0.025, 16)
        tip.apply_translation([0, blade_span * 0.88, 0])
        _rot_y(tip, 0.44)
        _rot_z(tip, angle)
        tip.apply_translation([0, hub_y, rotor_z])
        _set_colors(tip, primary)
        parts.append(tip)

    # Outer protective circular wire cage guard (2 thick hoops + center medallion + 8 radial ribs)
    front_ring = _torus_y(cage_r, 0.026, 36)
    _rot_x(front_ring, math.pi / 2)
    front_ring.apply_translation([0, hub_y, rotor_z + 0.08])
    _set_colors(front_ring, chrome)
    parts.append(front_ring)

    rear_ring = _torus_y(cage_r, 0.024, 36)
    _rot_x(rear_ring, math.pi / 2)
    rear_ring.apply_translation([0, hub_y, rotor_z - 0.08])
    _set_colors(rear_ring, chassis)
    parts.append(rear_ring)

    badge = _cyl_z(cage_r * 0.21, 0.032, 24)
    badge.apply_translation([0, hub_y, rotor_z + 0.12])
    _set_colors(badge, accent)
    parts.append(badge)

    for i in range(8):
        angle = 2 * math.pi * i / 8
        rib_len = cage_r * 0.86
        front_rib = trimesh.creation.box(extents=[0.024, rib_len, 0.024])
        front_rib.apply_translation([0, cage_r * 0.56, 0.105])
        _rot_z(front_rib, angle)
        front_rib.apply_translation([0, hub_y, rotor_z])
        _set_colors(front_rib, chrome)
        parts.append(front_rib)

        if i % 2 == 0:
            rear_rib = trimesh.creation.box(extents=[0.024, rib_len * 0.85, 0.024])
            rear_rib.apply_translation([0, cage_r * 0.55, -0.09])
            _rot_z(rear_rib, angle)
            rear_rib.apply_translation([0, hub_y, rotor_z])
            _set_colors(rear_rib, chassis)
            parts.append(rear_rib)

    return trimesh.util.concatenate(parts)


def _create_tv_monitor(p: str) -> trimesh.Trimesh:
    """Widescreen monitor or smart TV with sculpted bezel, screen recess, rear housing, and stand."""
    parts = []
    frame_col = [30, 34, 42, 255] if "white" not in p else [230, 234, 240, 255]
    stand_col = [155, 165, 178, 255]
    is_tv = any(w in p for w in ["tv", "television", "flatscreen"])
    w = 1.65 if is_tv else 1.28
    h = 0.92 if is_tv else 0.74
    base_y = 0.16 if is_tv else 0.28

    panel = trimesh.creation.box(extents=[w, h, 0.055])
    panel.apply_translation([0, base_y + h / 2, 0])
    _set_colors(panel, frame_col)
    parts.append(panel)

    screen = trimesh.creation.box(extents=[w - 0.07, h - 0.08, 0.026])
    screen.apply_translation([0, base_y + h / 2 + 0.01, 0.025])
    _set_colors(screen, [18, 26, 44, 255])
    parts.append(screen)

    led_bar = trimesh.creation.box(extents=[0.16, 0.025, 0.028])
    led_bar.apply_translation([0, base_y + 0.025, 0.028])
    _set_colors(led_bar, [55, 195, 255, 255])
    parts.append(led_bar)

    rear_hub = trimesh.creation.box(extents=[w * 0.45, h * 0.45, 0.065])
    rear_hub.apply_translation([0, base_y + h / 2 - 0.04, -0.045])
    _set_colors(rear_hub, frame_col)
    parts.append(rear_hub)

    if is_tv:
        for sx in [-w * 0.34, w * 0.34]:
            leg = trimesh.creation.box(extents=[0.045, 0.18, 0.32])
            leg.apply_translation([sx, 0.09, 0.0])
            _set_colors(leg, stand_col)
            parts.append(leg)
    else:
        neck = trimesh.creation.box(extents=[0.11, base_y + h * 0.32, 0.075])
        neck.apply_translation([0, (base_y + h * 0.32) / 2 + 0.02, -0.09])
        _set_colors(neck, stand_col)
        parts.append(neck)

        foot = trimesh.creation.box(extents=[0.52, 0.036, 0.32])
        foot.apply_translation([0, 0.018, -0.02])
        _set_colors(foot, stand_col)
        parts.append(foot)

    return trimesh.util.concatenate(parts)


def _create_bed(p: str) -> trimesh.Trimesh:
    """Detailed bed with frame legs, headboard, mattress, blanket, and pillows."""
    parts = []
    wood = _extract_color(p, [120, 78, 46, 255])
    sheet_col = [235, 238, 245, 255]
    blanket_col = _extract_color(p, [58, 102, 165, 255])

    for dx in [-0.68, 0.68]:
        for dz, h_post in [(-0.96, 0.88), (0.96, 0.44)]:
            post = trimesh.creation.box(extents=[0.08, h_post, 0.08])
            post.apply_translation([dx, h_post / 2, dz])
            _set_colors(post, wood)
            parts.append(post)

    headboard = trimesh.creation.box(extents=[1.36, 0.56, 0.06])
    headboard.apply_translation([0, 0.56, -0.96])
    _set_colors(headboard, wood)
    parts.append(headboard)

    frame = trimesh.creation.box(extents=[1.42, 0.14, 1.96])
    frame.apply_translation([0, 0.25, 0])
    _set_colors(frame, wood)
    parts.append(frame)

    mattress = trimesh.creation.box(extents=[1.30, 0.18, 1.84])
    mattress.apply_translation([0, 0.40, 0.02])
    _set_colors(mattress, sheet_col)
    parts.append(mattress)

    blanket = trimesh.creation.box(extents=[1.34, 0.12, 1.24])
    blanket.apply_translation([0, 0.45, 0.34])
    _set_colors(blanket, blanket_col)
    parts.append(blanket)

    for px in [-0.32, 0.32]:
        pillow = trimesh.creation.box(extents=[0.46, 0.11, 0.28])
        pillow.apply_translation([px, 0.54, -0.68])
        _set_colors(pillow, [248, 248, 252, 255])
        parts.append(pillow)

    return trimesh.util.concatenate(parts)


def _create_appliance(p: str) -> trimesh.Trimesh:
    """Household appliances: fridge, microwave, oven/stove, washing machine, or toaster."""
    parts = []
    body_col = _extract_color(p, [214, 220, 228, 255])
    dark_trim = [32, 36, 44, 255]
    chrome = [180, 190, 204, 255]

    if any(w in p for w in ["fridge", "refrigerator", "freezer"]):
        lower = trimesh.creation.box(extents=[0.84, 1.12, 0.78])
        lower.apply_translation([0, 0.58, 0])
        _set_colors(lower, body_col)
        parts.append(lower)

        upper = trimesh.creation.box(extents=[0.84, 0.54, 0.78])
        upper.apply_translation([0, 1.43, 0])
        _set_colors(upper, body_col)
        parts.append(upper)

        for cy, ch in [(0.65, 0.72), (1.42, 0.34)]:
            handle = _cyl_y(0.025, ch, 14)
            handle.apply_translation([-0.30, cy, 0.42])
            _set_colors(handle, chrome)
            parts.append(handle)

        dispenser = trimesh.creation.box(extents=[0.22, 0.28, 0.04])
        dispenser.apply_translation([0.14, 0.92, 0.39])
        _set_colors(dispenser, dark_trim)
        parts.append(dispenser)
        return trimesh.util.concatenate(parts)

    if any(w in p for w in ["washing machine", "washer", "dryer"]):
        cab = trimesh.creation.box(extents=[0.84, 0.96, 0.78])
        cab.apply_translation([0, 0.50, 0])
        _set_colors(cab, body_col)
        parts.append(cab)

        rim = _torus_y(0.24, 0.036, 30)
        _rot_x(rim, math.pi / 2)
        rim.apply_translation([0, 0.44, 0.40])
        _set_colors(rim, chrome)
        parts.append(rim)

        drum = _cyl_z(0.21, 0.04, 26)
        drum.apply_translation([0, 0.44, 0.38])
        _set_colors(drum, [24, 42, 68, 255])
        parts.append(drum)

        dial = _cyl_z(0.055, 0.045, 18)
        dial.apply_translation([0.0, 0.86, 0.40])
        _set_colors(dial, dark_trim)
        parts.append(dial)

        drawer = trimesh.creation.box(extents=[0.24, 0.11, 0.04])
        drawer.apply_translation([-0.24, 0.86, 0.39])
        _set_colors(drawer, chrome)
        parts.append(drawer)
        return trimesh.util.concatenate(parts)

    if "toaster" in p:
        shell = trimesh.creation.box(extents=[0.74, 0.46, 0.44])
        shell.apply_translation([0, 0.25, 0])
        _set_colors(shell, chrome)
        parts.append(shell)

        for sz in [-0.09, 0.09]:
            slot = trimesh.creation.box(extents=[0.52, 0.04, 0.065])
            slot.apply_translation([0, 0.48, sz])
            _set_colors(slot, dark_trim)
            parts.append(slot)

            toast = trimesh.creation.box(extents=[0.38, 0.18, 0.045])
            toast.apply_translation([0, 0.56, sz])
            _set_colors(toast, [196, 138, 72, 255])
            parts.append(toast)

        lever = trimesh.creation.box(extents=[0.07, 0.06, 0.11])
        lever.apply_translation([0.39, 0.28, 0])
        _set_colors(lever, dark_trim)
        parts.append(lever)
        return trimesh.util.concatenate(parts)

    # Microwave / Oven
    is_oven = "oven" in p or "stove" in p
    w, h, d = (0.86, 0.92, 0.78) if is_oven else (1.02, 0.58, 0.56)
    chassis = trimesh.creation.box(extents=[w, h, d])
    chassis.apply_translation([0, h / 2 + 0.04, 0])
    _set_colors(chassis, body_col)
    parts.append(chassis)

    win_w, win_h, win_x, win_y = (
        (0.64, 0.46, 0.0, 0.42) if is_oven else (0.64, 0.38, -0.12, h / 2 + 0.04)
    )
    window = trimesh.creation.box(extents=[win_w, win_h, 0.035])
    window.apply_translation([win_x, win_y, d / 2 + 0.01])
    _set_colors(window, dark_trim)
    parts.append(window)

    if is_oven:
        for bx in [-0.20, 0.20]:
            for bz in [-0.18, 0.18]:
                burner = _cyl_y(0.11, 0.03, 20)
                burner.apply_translation([bx, h + 0.055, bz])
                _set_colors(burner, dark_trim)
                parts.append(burner)
        hbar = _cyl_x(0.025, 0.62, 14)
        hbar.apply_translation([0, 0.68, d / 2 + 0.05])
        _set_colors(hbar, chrome)
        parts.append(hbar)
    else:
        keypad = trimesh.creation.box(extents=[0.18, 0.38, 0.03])
        keypad.apply_translation([0.36, h / 2 + 0.04, d / 2 + 0.01])
        _set_colors(keypad, dark_trim)
        parts.append(keypad)

        dial = _cyl_z(0.04, 0.04, 16)
        dial.apply_translation([0.36, 0.18, d / 2 + 0.03])
        _set_colors(dial, chrome)
        parts.append(dial)

        hbar = _cyl_y(0.024, 0.36, 12)
        hbar.apply_translation([0.21, h / 2 + 0.04, d / 2 + 0.045])
        _set_colors(hbar, chrome)
        parts.append(hbar)

    return trimesh.util.concatenate(parts)


def _create_bag_luggage(p: str) -> trimesh.Trimesh:
    """Backpack, rolling suitcase, or structured briefcase."""
    parts = []
    main_col = _extract_color(p, [54, 88, 145, 255])
    trim_col = [34, 38, 46, 255]
    chrome = [185, 192, 204, 255]

    if any(w in p for w in ["suitcase", "luggage"]):
        shell = trimesh.creation.box(extents=[0.74, 1.05, 0.42])
        shell.apply_translation([0, 0.62, 0])
        _set_colors(shell, main_col)
        parts.append(shell)

        for rx in [-0.20, 0.0, 0.20]:
            rib = trimesh.creation.box(extents=[0.04, 0.88, 0.44])
            rib.apply_translation([rx, 0.62, 0])
            _set_colors(rib, trim_col)
            parts.append(rib)

        for dx in [-0.26, 0.26]:
            for dz in [-0.14, 0.14]:
                wh = _cyl_x(0.05, 0.045, 14)
                wh.apply_translation([dx, 0.05, dz])
                _set_colors(wh, trim_col)
                parts.append(wh)

        for hx in [-0.14, 0.14]:
            rod = _cyl_y(0.022, 0.36, 12)
            rod.apply_translation([hx, 1.31, -0.06])
            _set_colors(rod, chrome)
            parts.append(rod)

        grip = trimesh.creation.box(extents=[0.34, 0.045, 0.055])
        grip.apply_translation([0, 1.49, -0.06])
        _set_colors(grip, trim_col)
        parts.append(grip)
        return trimesh.util.concatenate(parts)

    if any(w in p for w in ["briefcase"]):
        body = trimesh.creation.box(extents=[0.96, 0.68, 0.24])
        body.apply_translation([0, 0.36, 0])
        _set_colors(body, _extract_color(p, [110, 66, 36, 255]))
        parts.append(body)

        arch = trimesh.creation.box(extents=[0.26, 0.05, 0.055])
        arch.apply_translation([0, 0.78, 0])
        _set_colors(arch, trim_col)
        parts.append(arch)
        for sx in [-0.11, 0.11]:
            post = _cyl_y(0.024, 0.11, 12)
            post.apply_translation([sx, 0.73, 0])
            _set_colors(post, chrome)
            parts.append(post)
        for cx in [-0.26, 0.26]:
            clasp = trimesh.creation.box(extents=[0.07, 0.09, 0.035])
            clasp.apply_translation([cx, 0.44, 0.13])
            _set_colors(clasp, [225, 182, 55, 255])
            parts.append(clasp)
        return trimesh.util.concatenate(parts)

    # Contoured Ergonomic Backpack / Travel Bag (curved shell, suede leather boot, side pockets, brass hardware)
    leather_boot = [132, 82, 46, 255]
    brass = [214, 174, 62, 255]
    strap_col = [38, 44, 56, 255]
    pocket_col = [int(c * 0.80) for c in main_col[:3]] + [255]

    shell = trimesh.creation.icosphere(subdivisions=3, radius=0.44)
    shell.apply_scale([0.92, 1.24, 0.58])
    shell.apply_translation([0, 0.58, 0.0])
    _set_colors(shell, main_col)
    parts.append(shell)

    boot = trimesh.creation.box(extents=[0.74, 0.20, 0.44])
    boot.apply_translation([0, 0.14, 0.0])
    _set_colors(boot, leather_boot)
    parts.append(boot)

    pocket = trimesh.creation.icosphere(subdivisions=3, radius=0.30)
    pocket.apply_scale([0.92, 0.78, 0.34])
    pocket.apply_translation([0, 0.38, 0.23])
    _set_colors(pocket, pocket_col)
    parts.append(pocket)

    zip_trim = trimesh.creation.box(extents=[0.42, 0.032, 0.04])
    zip_trim.apply_translation([0, 0.56, 0.30])
    _set_colors(zip_trim, brass)
    parts.append(zip_trim)

    flap = trimesh.creation.icosphere(subdivisions=2, radius=0.34)
    flap.apply_scale([0.96, 0.28, 0.56])
    flap.apply_translation([0, 0.94, 0.04])
    _set_colors(flap, leather_boot)
    parts.append(flap)

    clasp = trimesh.creation.box(extents=[0.08, 0.10, 0.045])
    clasp.apply_translation([0, 0.82, 0.23])
    _set_colors(clasp, brass)
    parts.append(clasp)

    for sx in [-0.39, 0.39]:
        side_pouch = _cyl_y(0.085, 0.32, 18)
        side_pouch.apply_translation([sx, 0.34, 0.0])
        _set_colors(side_pouch, pocket_col)
        parts.append(side_pouch)

    for sx in [-0.19, 0.19]:
        upper_strap = trimesh.creation.box(extents=[0.11, 0.52, 0.055])
        _rot_x(upper_strap, 0.14)
        upper_strap.apply_translation([sx, 0.72, -0.26])
        _set_colors(upper_strap, strap_col)
        parts.append(upper_strap)

        lower_strap = trimesh.creation.box(extents=[0.09, 0.36, 0.045])
        _rot_x(lower_strap, -0.18)
        lower_strap.apply_translation([sx, 0.32, -0.27])
        _set_colors(lower_strap, strap_col)
        parts.append(lower_strap)

        buckle = trimesh.creation.box(extents=[0.10, 0.055, 0.06])
        buckle.apply_translation([sx, 0.48, -0.28])
        _set_colors(buckle, brass)
        parts.append(buckle)

    handle = _torus_y(0.11, 0.028, 22)
    _rot_x(handle, math.pi / 2)
    handle.apply_translation([0, 1.12, -0.05])
    _set_colors(handle, leather_boot)
    parts.append(handle)
    return trimesh.util.concatenate(parts)


def _create_skateboard_surfboard(p: str) -> trimesh.Trimesh:
    """Skateboard with upturned kicktails, trucks & 4 wheels, or tapered surfboard with fins."""
    parts = []
    deck_col = _extract_color(p, [42, 46, 56, 255])
    accent = [235, 72, 52, 255]

    if "surfboard" in p or "snowboard" in p:
        board = trimesh.creation.icosphere(subdivisions=3, radius=0.45)
        board.apply_scale([0.48, 0.09, 2.2])
        board.apply_translation([0, 0.12, 0])
        _set_colors(board, _extract_color(p, [242, 245, 250, 255]))
        parts.append(board)

        stripe = trimesh.creation.box(extents=[0.07, 0.085, 1.78])
        stripe.apply_translation([0, 0.125, 0])
        _set_colors(stripe, accent)
        parts.append(stripe)

        if "surfboard" in p:
            fin = trimesh.creation.box(extents=[0.03, 0.20, 0.24])
            fin.apply_translation([0, 0.03, -0.68])
            _set_colors(fin, deck_col)
            parts.append(fin)
        return trimesh.util.concatenate(parts)

    # Skateboard
    deck = trimesh.creation.box(extents=[0.42, 0.04, 1.15])
    deck.apply_translation([0, 0.20, 0])
    _set_colors(deck, deck_col)
    parts.append(deck)

    for sign in [-1, 1]:
        kick = trimesh.creation.box(extents=[0.40, 0.04, 0.28])
        _rot_x(kick, sign * -0.32)
        kick.apply_translation([0, 0.24, sign * 0.68])
        _set_colors(kick, accent)
        parts.append(kick)

        axle = _cyl_x(0.032, 0.44, 14)
        axle.apply_translation([0, 0.09, sign * 0.42])
        _set_colors(axle, [185, 195, 208, 255])
        parts.append(axle)

        riser = trimesh.creation.box(extents=[0.12, 0.09, 0.12])
        riser.apply_translation([0, 0.14, sign * 0.42])
        _set_colors(riser, [160, 170, 185, 255])
        parts.append(riser)

        for wx in [-0.21, 0.21]:
            wheel = _cyl_x(0.085, 0.075, 18)
            wheel.apply_translation([wx, 0.085, sign * 0.42])
            _set_colors(wheel, accent)
            parts.append(wheel)

    return trimesh.util.concatenate(parts)


def _create_dumbbell_barbell(p: str) -> trimesh.Trimesh:
    """Gym dumbbell, Olympic barbell, or kettlebell."""
    parts = []
    iron = [38, 42, 50, 255]
    chrome = [195, 204, 218, 255]
    plate_col = _extract_color(p, [44, 48, 56, 255])

    if "kettlebell" in p:
        bell = trimesh.creation.icosphere(subdivisions=3, radius=0.42)
        bell.apply_scale([1.0, 0.92, 1.0])
        bell.apply_translation([0, 0.38, 0])
        _set_colors(bell, plate_col)
        parts.append(bell)

        handle = _torus_y(0.24, 0.055, 26)
        _rot_x(handle, math.pi / 2)
        handle.apply_translation([0, 0.80, 0])
        _set_colors(handle, plate_col)
        parts.append(handle)
        return trimesh.util.concatenate(parts)

    is_barbell = "barbell" in p
    bar_len = 1.95 if is_barbell else 0.96
    bar = _cyl_x(0.042, bar_len, 20)
    bar.apply_translation([0, 0.36, 0])
    _set_colors(bar, chrome)
    parts.append(bar)

    offsets = [0.68, 0.78, 0.88] if is_barbell else [0.28, 0.38]
    r_base = 0.36 if is_barbell else 0.25
    for sign in [-1, 1]:
        for idx, ox in enumerate(offsets):
            plate = _cyl_x(r_base - idx * 0.03, 0.075, 16)
            plate.apply_translation([sign * ox, 0.36, 0])
            _set_colors(plate, plate_col if idx % 2 == 0 else iron)
            parts.append(plate)

    return trimesh.util.concatenate(parts)


def _create_ladder(p: str) -> trimesh.Trimesh:
    """A-frame stepladder with inclined aluminum rails, treads, and top tray."""
    parts = []
    rail_col = _extract_color(p, [190, 198, 210, 255])
    step_col = [235, 165, 35, 255]

    for sign in [-1, 1]:
        for rx in [-0.32, 0.32]:
            rail = trimesh.creation.box(extents=[0.045, 1.52, 0.08])
            _rot_x(rail, sign * 0.22)
            rail.apply_translation([rx, 0.74, sign * 0.20])
            _set_colors(rail, rail_col)
            parts.append(rail)

    for k in range(5):
        frac = (k + 1) / 6.0
        sy = 1.42 * frac
        sz = -0.34 * (1 - frac) - 0.06
        step = trimesh.creation.box(extents=[0.62, 0.035, 0.14])
        step.apply_translation([0, sy, sz])
        _set_colors(step, step_col if k == 4 else rail_col)
        parts.append(step)

    top_cap = trimesh.creation.box(extents=[0.68, 0.055, 0.24])
    top_cap.apply_translation([0, 1.48, 0])
    _set_colors(top_cap, step_col)
    parts.append(top_cap)
    return trimesh.util.concatenate(parts)


def _create_traffic_hydrant(p: str) -> trimesh.Trimesh:
    """Three-aspect traffic signal on pole, or classic cast-iron fire hydrant."""
    parts = []
    if any(w in p for w in ["hydrant", "fire hydrant"]):
        red = _extract_color(p, [215, 38, 38, 255])
        silver = [190, 198, 208, 255]

        flange = _cyl_y(0.32, 0.10, 12)
        flange.apply_translation([0, 0.05, 0])
        _set_colors(flange, red)
        parts.append(flange)

        barrel = _cyl_y(0.22, 0.92, 18)
        barrel.apply_translation([0, 0.56, 0])
        _set_colors(barrel, red)
        parts.append(barrel)

        collar = _torus_y(0.24, 0.035, 20)
        collar.apply_translation([0, 1.00, 0])
        _set_colors(collar, red)
        parts.append(collar)

        dome = trimesh.creation.icosphere(subdivisions=2, radius=0.22)
        dome.apply_scale([1, 0.72, 1])
        dome.apply_translation([0, 1.04, 0])
        _set_colors(dome, red)
        parts.append(dome)

        top_nut = _cyl_y(0.06, 0.10, 6)
        top_nut.apply_translation([0, 1.24, 0])
        _set_colors(top_nut, silver)
        parts.append(top_nut)

        for sx in [-0.26, 0.26]:
            nozzle = _cyl_x(0.085, 0.16, 14)
            nozzle.apply_translation([sx, 0.76, 0])
            _set_colors(nozzle, silver)
            parts.append(nozzle)

        front_nozzle = _cyl_z(0.11, 0.16, 14)
        front_nozzle.apply_translation([0, 0.66, 0.26])
        _set_colors(front_nozzle, silver)
        parts.append(front_nozzle)
        return trimesh.util.concatenate(parts)

    # Traffic light
    pole_col = [52, 58, 68, 255]
    base = _cyl_y(0.24, 0.08, 20)
    base.apply_translation([0, 0.04, 0])
    _set_colors(base, pole_col)
    parts.append(base)

    pole = _cyl_y(0.055, 0.85, 16)
    pole.apply_translation([0, 0.48, 0])
    _set_colors(pole, pole_col)
    parts.append(pole)

    housing = trimesh.creation.box(extents=[0.38, 0.94, 0.30])
    housing.apply_translation([0, 1.32, 0])
    _set_colors(housing, [36, 40, 48, 255])
    parts.append(housing)

    for ly, col in [(1.60, [240, 45, 45, 255]), (1.32, [245, 185, 35, 255]), (1.04, [35, 220, 95, 255])]:
        lens = trimesh.creation.icosphere(subdivisions=2, radius=0.105)
        lens.apply_scale([1, 1, 0.5])
        lens.apply_translation([0, ly, 0.145])
        _set_colors(lens, col)
        parts.append(lens)

        hood = _cyl_z(0.12, 0.11, 16)
        hood.apply_translation([0, ly + 0.04, 0.19])
        _set_colors(hood, [28, 30, 36, 255])
        parts.append(hood)

    return trimesh.util.concatenate(parts)


def _create_globe_microscope(p: str) -> trimesh.Trimesh:
    """World globe on meridian arc, Saturn/planet, lab microscope, or astronomical telescope."""
    parts = []
    if "microscope" in p:
        base_col = _extract_color(p, [230, 234, 240, 255])
        dark = [32, 36, 44, 255]
        chrome = [185, 195, 208, 255]

        foot = trimesh.creation.box(extents=[0.56, 0.09, 0.72])
        foot.apply_translation([0, 0.045, 0])
        _set_colors(foot, base_col)
        parts.append(foot)

        pillar = trimesh.creation.box(extents=[0.16, 0.62, 0.18])
        pillar.apply_translation([0, 0.36, -0.22])
        _set_colors(pillar, base_col)
        parts.append(pillar)

        arm = trimesh.creation.box(extents=[0.14, 0.52, 0.14])
        _rot_x(arm, 0.35)
        arm.apply_translation([0, 0.80, -0.10])
        _set_colors(arm, base_col)
        parts.append(arm)

        stage = trimesh.creation.box(extents=[0.42, 0.045, 0.42])
        stage.apply_translation([0, 0.52, 0.06])
        _set_colors(stage, dark)
        parts.append(stage)

        knob = _cyl_x(0.075, 0.24, 16)
        knob.apply_translation([0, 0.38, -0.22])
        _set_colors(knob, dark)
        parts.append(knob)

        turret = _cyl_y(0.11, 0.07, 18)
        turret.apply_translation([0, 0.88, 0.06])
        _set_colors(turret, dark)
        parts.append(turret)

        for ox, oz in [(0.0, 0.10), (-0.06, 0.02), (0.06, 0.02)]:
            lens = _cyl_y(0.03, 0.16, 12)
            lens.apply_translation([ox, 0.76, oz])
            _set_colors(lens, chrome)
            parts.append(lens)

        eyepiece = _cyl_y(0.048, 0.44, 16)
        _rot_x(eyepiece, 0.45)
        eyepiece.apply_translation([0, 1.18, 0.10])
        _set_colors(eyepiece, dark)
        parts.append(eyepiece)
        return trimesh.util.concatenate(parts)

    if "telescope" in p:
        tube_col = _extract_color(p, [235, 238, 244, 255])
        dark = [36, 40, 48, 255]
        brass = [215, 172, 48, 255]

        for i in range(3):
            angle = 2 * math.pi * i / 3
            leg = _cyl_y(0.032, 0.92, 14)
            _rot_x(leg, -0.32)
            leg.apply_translation([0, 0.44, 0.16])
            _rot_y(leg, angle)
            _set_colors(leg, brass)
            parts.append(leg)

        mount = trimesh.creation.box(extents=[0.16, 0.18, 0.16])
        mount.apply_translation([0, 0.92, 0])
        _set_colors(mount, dark)
        parts.append(mount)

        tube = _cyl_z(0.11, 1.25, 24)
        _rot_x(tube, -0.38)
        tube.apply_translation([0, 1.08, 0.05])
        _set_colors(tube, tube_col)
        parts.append(tube)

        dew = _cyl_z(0.13, 0.24, 24)
        _rot_x(dew, -0.38)
        dew.apply_translation([0, 1.29, 0.56])
        _set_colors(dew, brass)
        parts.append(dew)

        eye = _cyl_z(0.04, 0.18, 16)
        _rot_x(eye, -0.38)
        eye.apply_translation([0, 0.84, -0.56])
        _set_colors(eye, dark)
        parts.append(eye)
        return trimesh.util.concatenate(parts)

    # Globe / Earth / Planet
    is_saturn = any(w in p for w in ["planet", "saturn"])
    stand_col = [198, 162, 52, 255]
    base = _cyl_y(0.28, 0.065, 24)
    base.apply_translation([0, 0.032, 0])
    _set_colors(base, [88, 56, 36, 255])
    parts.append(base)

    stem = _cyl_y(0.04, 0.22, 16)
    stem.apply_translation([0, 0.16, 0])
    _set_colors(stem, stand_col)
    parts.append(stem)

    meridian = _torus_y(0.56, 0.028, 32)
    _rot_x(meridian, math.pi / 2)
    _rot_z(meridian, 0.25)
    meridian.apply_translation([0, 0.80, 0])
    _set_colors(meridian, stand_col)
    parts.append(meridian)

    sphere = trimesh.creation.icosphere(subdivisions=3, radius=0.48)
    sphere.apply_translation([0, 0.80, 0])
    _set_colors(sphere, _extract_color(p, [34, 118, 212, 255]))
    parts.append(sphere)

    if is_saturn:
        ring = _torus_y(0.84, 0.055, 36)
        ring.apply_scale([1, 0.22, 1])
        _rot_z(ring, 0.30)
        ring.apply_translation([0, 0.80, 0])
        _set_colors(ring, [222, 194, 138, 255])
        parts.append(ring)
    else:
        for cx, cy, cz, r in [(-0.18, 0.92, 0.36, 0.14), (0.20, 0.84, 0.34, 0.16), (0.14, 0.88, -0.36, 0.15)]:
            land = trimesh.creation.icosphere(subdivisions=2, radius=r)
            land.apply_translation([cx, cy, cz])
            _set_colors(land, [54, 168, 72, 255])
            parts.append(land)

    return trimesh.util.concatenate(parts)


def _create_bathroom_fixture(p: str) -> trimesh.Trimesh:
    """Porcelain toilet, pedestal sink, or bathtub with chrome faucet."""
    parts = []
    porcelain = [242, 245, 250, 255]
    chrome = [190, 198, 210, 255]

    if "toilet" in p:
        foot = _cyl_y(0.24, 0.28, 20)
        foot.apply_translation([0, 0.14, 0.05])
        _set_colors(foot, porcelain)
        parts.append(foot)

        bowl = trimesh.creation.icosphere(subdivisions=3, radius=0.32)
        bowl.apply_scale([0.92, 0.65, 1.12])
        bowl.apply_translation([0, 0.40, 0.12])
        _set_colors(bowl, porcelain)
        parts.append(bowl)

        lid = _cyl_y(0.28, 0.045, 22)
        lid.apply_scale([0.92, 1.0, 1.12])
        lid.apply_translation([0, 0.56, 0.12])
        _set_colors(lid, [252, 252, 255, 255])
        parts.append(lid)

        tank = trimesh.creation.box(extents=[0.54, 0.56, 0.24])
        tank.apply_translation([0, 0.72, -0.28])
        _set_colors(tank, porcelain)
        parts.append(tank)

        lever = _cyl_z(0.025, 0.08, 12)
        lever.apply_translation([-0.22, 0.90, -0.15])
        _set_colors(lever, chrome)
        parts.append(lever)
        return trimesh.util.concatenate(parts)

    if any(w in p for w in ["bathtub", "tub"]):
        shell = trimesh.creation.box(extents=[1.62, 0.56, 0.84])
        shell.apply_translation([0, 0.34, 0])
        _set_colors(shell, porcelain)
        parts.append(shell)

        water = trimesh.creation.box(extents=[1.42, 0.04, 0.66])
        water.apply_translation([0, 0.62, 0])
        _set_colors(water, [96, 185, 232, 255])
        parts.append(water)

        for lx in [-0.66, 0.66]:
            for lz in [-0.30, 0.30]:
                claw = _cyl_y(0.055, 0.10, 12)
                claw.apply_translation([lx, 0.05, lz])
                _set_colors(claw, chrome)
                parts.append(claw)

        spout = _cyl_y(0.032, 0.26, 14)
        spout.apply_translation([0.68, 0.72, 0])
        _set_colors(spout, chrome)
        parts.append(spout)
        return trimesh.util.concatenate(parts)

    # Pedestal Sink
    pedestal = _cyl_y(0.14, 0.74, 20)
    pedestal.apply_translation([0, 0.37, 0])
    _set_colors(pedestal, porcelain)
    parts.append(pedestal)

    basin = trimesh.creation.box(extents=[0.74, 0.18, 0.54])
    basin.apply_translation([0, 0.82, 0.02])
    _set_colors(basin, porcelain)
    parts.append(basin)

    faucet = _cyl_y(0.028, 0.22, 14)
    faucet.apply_translation([0, 1.00, -0.18])
    _set_colors(faucet, chrome)
    parts.append(faucet)

    spout = _cyl_z(0.025, 0.14, 12)
    spout.apply_translation([0, 1.09, -0.12])
    _set_colors(spout, chrome)
    parts.append(spout)
    return trimesh.util.concatenate(parts)


def _create_hand_tools(p: str) -> trimesh.Trimesh:
    """Scissors, open-end wrench, screwdriver, or classic hexagonal pencil."""
    parts = []
    steel = [192, 200, 212, 255]
    accent = _extract_color(p, [230, 58, 48, 255])

    if "scissors" in p:
        for sign in [-1, 1]:
            blade = trimesh.creation.box(extents=[0.09, 0.76, 0.026])
            blade.apply_translation([0, 0.36, sign * 0.014])
            _rot_z(blade, sign * 0.22)
            blade.apply_translation([0, 0.72, 0])
            _set_colors(blade, steel)
            parts.append(blade)

            ring = _torus_y(0.14, 0.032, 24)
            _rot_x(ring, math.pi / 2)
            ring.apply_translation([sign * 0.16, 0.24, 0])
            _set_colors(ring, accent)
            parts.append(ring)

        pivot = _cyl_z(0.032, 0.06, 14)
        pivot.apply_translation([0, 0.72, 0])
        _set_colors(pivot, [220, 180, 55, 255])
        parts.append(pivot)
        return trimesh.util.concatenate(parts)

    if any(w in p for w in ["wrench", "spanner"]):
        beam = trimesh.creation.box(extents=[0.14, 1.15, 0.055])
        beam.apply_translation([0, 0.72, 0])
        _set_colors(beam, steel)
        parts.append(beam)

        for y_end, r_head in [(0.14, 0.16), (1.30, 0.20)]:
            for jx in [-r_head * 0.55, r_head * 0.55]:
                jaw = trimesh.creation.box(extents=[0.075, r_head * 1.1, 0.06])
                jaw.apply_translation([jx, y_end, 0])
                _set_colors(jaw, steel)
                parts.append(jaw)
        return trimesh.util.concatenate(parts)

    if "screwdriver" in p:
        handle = _cyl_y(0.11, 0.48, 12)
        handle.apply_translation([0, 0.24, 0])
        _set_colors(handle, accent)
        parts.append(handle)

        shaft = _cyl_y(0.028, 0.76, 14)
        shaft.apply_translation([0, 0.86, 0])
        _set_colors(shaft, steel)
        parts.append(shaft)

        tip = trimesh.creation.box(extents=[0.075, 0.12, 0.025])
        tip.apply_translation([0, 1.28, 0])
        _set_colors(tip, [145, 152, 165, 255])
        parts.append(tip)
        return trimesh.util.concatenate(parts)

    # Pencil / Pen / Paintbrush
    body = _cyl_y(0.075, 1.05, 6)
    body.apply_translation([0, 0.68, 0])
    _set_colors(body, _extract_color(p, [238, 188, 42, 255]))
    parts.append(body)

    ferrule = _cyl_y(0.078, 0.11, 18)
    ferrule.apply_translation([0, 0.14, 0])
    _set_colors(ferrule, steel)
    parts.append(ferrule)

    eraser = _cyl_y(0.072, 0.10, 18)
    eraser.apply_translation([0, 0.05, 0])
    _set_colors(eraser, [238, 125, 148, 255])
    parts.append(eraser)

    cone = _cone_y(0.075, 0.24, 16)
    cone.apply_translation([0, 1.32, 0])
    _set_colors(cone, [225, 186, 136, 255])
    parts.append(cone)

    lead = _cone_y(0.028, 0.09, 12)
    lead.apply_translation([0, 1.44, 0])
    _set_colors(lead, [36, 38, 44, 255])
    parts.append(lead)
    return trimesh.util.concatenate(parts)


def match_extended_archetype(clean_prompt: str) -> Optional[trimesh.Trimesh]:
    """Matches extended everyday, nature, animal, architecture, and vehicle objects cleanly."""
    p = clean_prompt.lower()

    # Check specific compound nouns before generic ones (e.g. 'robot dog' before 'robot')
    if _match(p, ["fan", "ceiling fan", "table fan", "pedestal fan", "desk fan", "standing fan", "exhaust fan", "box fan", "ventilator", "blower"]):
        return _create_fan(p)
    if _match(p, ["tv", "television", "monitor", "screen", "display", "pc monitor", "flatscreen"]):
        return _create_tv_monitor(p)
    if _match(p, ["bed", "mattress", "bunk bed", "king bed", "single bed"]):
        return _create_bed(p)
    if _match(p, ["fridge", "refrigerator", "freezer", "microwave", "toaster", "oven", "stove", "washing machine", "washer", "dryer"]):
        return _create_appliance(p)
    if _match(p, ["backpack", "rucksack", "suitcase", "luggage", "briefcase", "bag", "tote"]):
        return _create_bag_luggage(p)
    if _match(p, ["skateboard", "longboard", "surfboard", "snowboard"]):
        return _create_skateboard_surfboard(p)
    if _match(p, ["dumbbell", "barbell", "kettlebell", "weights"]):
        return _create_dumbbell_barbell(p)
    if _match(p, ["ladder", "stepladder"]):
        return _create_ladder(p)
    if _match(p, ["traffic light", "stoplight", "fire hydrant", "hydrant"]):
        return _create_traffic_hydrant(p)
    if _match(p, ["globe", "earth", "planet", "saturn", "microscope", "telescope"]):
        return _create_globe_microscope(p)
    if _match(p, ["toilet", "bathtub", "tub", "sink", "basin"]):
        return _create_bathroom_fixture(p)
    if _match(p, ["scissors", "wrench", "spanner", "screwdriver", "pencil", "pen", "paintbrush"]):
        return _create_hand_tools(p)
    if _match(p, ["dog", "puppy", "wolf", "fox", "cat", "kitten", "lion", "tiger", "bear", "horse", "panther"]):
        return _create_quadruped(p)
    if _match(p, ["wristwatch", "watch", "smartwatch", "clock", "alarm clock", "timepiece"]):
        return _create_wristwatch(p)
    if _match(p, ["coffee maker", "espresso machine", "espresso", "coffee machine", "kettle", "teapot"]):
        return _create_coffee_maker(p)
    if _match(p, ["house", "home", "cottage", "cabin", "villa", "barn", "shack", "building", "temple"]):
        return _create_house(p)
    if _match(p, ["windmill"]):
        return _create_windmill(p)
    if _match(p, ["bridge", "viaduct", "overpass"]):
        return _create_bridge(p)
    if _match(p, ["cactus", "succulent"]):
        return _create_cactus(p)
    if _match(p, ["flower", "rose", "sunflower", "lotus", "tulip", "daisy"]):
        return _create_flower(p)
    if _match(p, ["apple", "orange", "peach", "cherry", "tomato", "lemon", "fruit", "pear"]):
        return _create_apple_fruit(p)
    if _match(p, ["dragon", "wyvern", "dinosaur", "trex"]):
        return _create_dragon(p)
    if _match(p, ["bird", "eagle", "owl", "duck", "penguin", "hawk", "parrot"]):
        return _create_bird_penguin(p)
    if _match(p, ["fish", "shark", "whale", "dolphin", "orca"]):
        return _create_fish(p)
    if _match(p, ["butterfly", "moth"]):
        return _create_butterfly(p)
    if _match(p, ["snowman"]):
        return _create_snowman(p)
    if _match(p, ["train", "locomotive", "tram", "subway"]):
        return _create_train(p)
    if _match(p, ["submarine", "submersible"]):
        return _create_submarine(p)
    if _match(p, ["satellite"]):
        return _create_satellite(p)
    if _match(p, ["shoe", "sneaker", "boot", "footwear"]):
        return _create_shoe(p)
    if _match(p, ["glasses", "sunglasses", "eyewear", "spectacles"]):
        return _create_glasses(p)
    if _match(p, ["book", "journal", "diary", "bible", "tome"]):
        return _create_book(p)
    if _match(p, ["hat", "cap", "wizard hat", "beanie"]):
        return _create_hat(p)
    if _match(p, ["umbrella", "parasol"]):
        return _create_umbrella(p)
    if _match(p, ["lantern"]):
        return _create_lantern(p)
    if _match(p, ["microphone", "mic", "speaker", "subwoofer", "boombox"]):
        return _create_microphone_speaker(p)
    if _match(p, ["key", "padlock", "lock"]):
        return _create_key_or_lock(p)
    if _match(p, ["cake", "cupcake", "donut", "doughnut", "bagel", "burger", "pizza"]):
        return _create_cake_donut_pizza(p)
    if _match(p, ["compass", "anchor", "chess", "pawn", "queen", "knight", "bishop", "rook"]):
        return _create_compass_anchor_chess(p)

    return None


def try_compose_compound_prompt(
    clean_prompt: str,
    resolver: Callable[[str], Optional[trimesh.Trimesh]],
) -> Optional[trimesh.Trimesh]:
    """Handles 'A on B' / 'A in B' / 'A with B' prompts by assembling two distinct objects together."""
    match = re.search(r"^(.+?)\s+(?:on|in|atop|inside)\s+(?:a\s+|an\s+|the\s+)?(.+)$", clean_prompt, re.IGNORECASE)
    if not match:
        return None
    top_text, base_text = match.group(1).strip(), match.group(2).strip()
    top_mesh = resolver(top_text)
    base_mesh = resolver(base_text)
    if top_mesh is None or base_mesh is None:
        return None

    b_max_y = float(base_mesh.bounds[1][1])
    t_min_y = float(top_mesh.bounds[0][1])
    top_copy = top_mesh.copy()
    top_copy.apply_translation([0.0, b_max_y - t_min_y - 0.04, 0.0])
    return trimesh.util.concatenate([base_mesh, top_copy])
