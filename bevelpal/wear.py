"""Procedural 3D Edge Wear Modifiers (7 stackable wear layers) for BevelPal."""

import bmesh  # type: ignore
from mathutils import Vector, noise  # type: ignore

from . import edition

WEAR_MODES = (
    ("FRESH", "Fresh", "Clean machined edge with no wear", False),
    ("LIGHT", "Light Wear", "Subtle micro-softening and gentle surface variation", True),
    ("MEDIUM", "Medium Wear", "Noticeable hand-worn and used-edge irregularity", True),
    ("HEAVY", "Heavy Wear", "Strong hammered and worn edge deformation", True),
    ("DAMAGED", "Damaged", "Localized deep impact dents and dings along edges", True),
    ("CHIPPED", "Chipped", "Crisp angular chips knocked out of the bevel edge", True),
    ("CORRODED", "Corroded", "Pitted rust and jagged high-frequency corrosion", True),
)

WEAR_BY_ID = {wid: (wid, name, desc, is_pro) for wid, name, desc, is_pro in WEAR_MODES}


def is_wear_unlocked(wear_id: str) -> bool:
    """Return True if the given wear mode is usable in the current edition."""
    entry = WEAR_BY_ID.get(wear_id)
    if entry is None or not entry[3]:
        return True
    return edition.is_pro()


def format_wear_label(wear_id: str) -> str:
    """Format wear display name, appending ' (Pro)' when locked in Free edition."""
    entry = WEAR_BY_ID.get(wear_id)
    if entry is None:
        return str(wear_id)
    if is_wear_unlocked(wear_id):
        return entry[1]
    return f"{entry[1]} (Pro)"


def apply_edge_wear(
    bm,
    bevel_faces,
    width: float,
    wear_mode: str,
    strength: float = 1.0,
    scale: float = 1.0,
    seed: int = 0,
):
    """Subdivide long bevel spans and apply 3D procedural edge wear along vertex normals."""
    valid_faces = [f for f in bevel_faces if f.is_valid]
    if not valid_faces or wear_mode == "FRESH" or strength <= 0.0 or width <= 0.0:
        return valid_faces

    bevel_set = set(valid_faces)
    min_sub_len = max(width * 1.5, 0.02)
    long_edges = list({
        e for f in valid_faces for e in f.edges
        if e.is_valid and e.calc_length() > min_sub_len
    })

    if long_edges:
        target_step = max(width * 0.65, 0.015) / max(0.25, float(scale))
        max_len = max(e.calc_length() for e in long_edges)
        cuts = max(2, min(20, int(round(max_len / target_step)) - 1))
        sub = bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=cuts, use_grid_fill=True)
        for g in sub.get("geom", []):
            if isinstance(g, bmesh.types.BMFace) and g.is_valid:
                bevel_set.add(g)

    valid_faces = [f for f in bevel_set if f.is_valid]
    bevel_set = set(valid_faces)
    bm.normal_update()

    seed_offset = Vector((seed * 17.31, seed * 31.17, seed * 53.79))
    freq = (1.0 / max(width * 2.5, 0.04)) * max(0.1, float(scale))
    max_disp = min(width * 0.65 * strength, width * 0.9)
    boundary_w = 0.50 if wear_mode in ("CHIPPED", "DAMAGED") else 0.32

    wear_verts = {v for f in valid_faces for v in f.verts if v.is_valid}
    displacements = {}

    for v in wear_verts:
        is_interior = all(lf in bevel_set for lf in v.link_faces)
        weight = 1.0 if is_interior else boundary_w
        p = v.co * freq + seed_offset

        if wear_mode == "LIGHT":
            disp = noise.fractal(p, 0.8, 2.0, 2) * 0.10 * width * strength
        elif wear_mode == "MEDIUM":
            disp = (-0.35 + noise.fractal(p * 1.2, 0.7, 2.1, 3)) * 0.20 * width * strength
        elif wear_mode == "HEAVY":
            ridged = noise.ridged_multi_fractal(p * 1.1, 0.8, 2.0, 3, 1.0, 2.0)
            frac = noise.fractal(p * 1.8, 0.7, 2.0, 2)
            disp = (-0.45 - 0.5 * ridged + 0.4 * frac) * 0.24 * width * strength
        elif wear_mode == "DAMAGED":
            dists, _locs = noise.voronoi(p * 0.85, distance_metric="DISTANCE")
            d0 = dists[0]
            disp = -(((0.42 - d0) / 0.42) ** 1.5) * 0.50 * width * strength if d0 < 0.42 else 0.0
        elif wear_mode == "CHIPPED":
            dists, _locs = noise.voronoi(p * 1.1, distance_metric="MANHATTAN")
            d0 = dists[0]
            disp = -(((0.45 - d0) / 0.45) ** 0.85) * 0.48 * width * strength if d0 < 0.45 else 0.0
        elif wear_mode == "CORRODED":
            t = noise.turbulence(p * 2.4, 4, True)
            pit = max(0.0, t - 0.35) * 1.4
            disp = -(0.08 + pit) * 0.28 * width * strength
        else:
            disp = 0.0

        disp = max(-max_disp, min(max_disp, disp)) * weight
        if abs(disp) > 1e-9:
            displacements[v] = v.normal * disp

    for v, delta in displacements.items():
        v.co += delta

    bm.normal_update()
    return valid_faces
