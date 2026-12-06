"""Pure bmesh bevel solver with per-corner smart clamping and custom profiles."""

from dataclasses import dataclass
import bpy  # type: ignore
import bmesh  # type: ignore
from mathutils import Vector, kdtree  # type: ignore

from . import profiles, wear

EDITOR_PROFILE_ID = "__EDITOR__"

PROFILE_VALUES = {
    "ROUND": 0.5,
    "SQUARE": 1.0,
    "CONCAVE": 0.2,
}


@dataclass
class BevelSettings:
    width: float = 0.05
    offset_type: str = "OFFSET"
    segments: int = 3
    profile: float = 0.5
    profile_id: str = ""
    clamp_mode: str = "SMART"  # "SMART" | "UNIFORM" | "NONE"
    clearance: float = 0.001
    merge: bool = False
    merge_distance: float = 0.001
    select_result: bool = True
    harden_normals: bool = False
    mark_sharp: bool = False
    mark_seam: bool = False
    miter_outer: str = "SHARP"
    wear_mode: str = "FRESH"
    wear_strength: float = 1.0
    wear_scale: float = 1.0
    wear_seed: int = 0


def _smart_factors(targets, clearance):
    """Compute per-corner scale factors so adjacent corners do not overshoot."""
    factor = {}
    for v, (origin, dv, v_key) in targets.items():
        for e in v.link_edges:
            u = e.other_vert(v)
            if u in targets:
                ou, du, u_key = targets[u]
            else:
                ou = u.co.copy()
                du = Vector((0.0, 0.0, 0.0))
                u_key = None
            if u_key == v_key:
                continue
            spoke = ou - origin
            length = spoke.length
            if length < 1e-9:
                continue
            sn = spoke / length
            a_par = dv.dot(sn)
            if a_par <= 1e-9:
                continue
            b_par = max(0.0, du.dot(-sn))
            ends = 2 if b_par > 1e-9 else 1
            avail = length - clearance * ends
            if a_par + b_par <= avail:
                continue
            f = max(0.0, avail) / (a_par + b_par)
            factor[v_key] = min(factor.get(v_key, 1.0), f)
    return factor


def bevel_edges(bm, edges, s: BevelSettings):
    """Bevel the given bmesh edges using SUPERELLIPSE profile and Smart Clamping."""
    valid_edges = [e for e in edges if e.is_valid]
    if not valid_edges or s.width <= 0.0:
        return {"faces": [], "moved": 0, "clamped": 0, "invalid_ids": 0}

    bm.verts.index_update()
    orig_coords = [v.co.copy() for v in bm.verts]
    orig_set = {tuple(c) for c in orig_coords}
    sel_verts = {v for e in valid_edges for v in e.verts}

    kd = None
    if s.clamp_mode == "SMART":
        kd = kdtree.KDTree(len(orig_coords))
        for i, co in enumerate(orig_coords):
            kd.insert(co, i)
        kd.balance()

        lens = [e.calc_length() for v in sel_verts for e in v.link_edges]
        min_len = min([ln for ln in lens if ln > 1e-9], default=s.width)
        eps = min(s.width, max(0.05 * min_len, s.width * 0.01))
        bevel_offset = eps
        scale = s.width / eps
    else:
        bevel_offset = s.width
        scale = 1.0

    verts_in_sel = list(sel_verts)
    kwargs = dict(
        offset=bevel_offset,
        offset_type=s.offset_type,
        profile_type="SUPERELLIPSE",
        segments=s.segments,
        profile=s.profile,
        affect="EDGES",
        clamp_overlap=(s.clamp_mode == "UNIFORM"),
        loop_slide=True,
        mark_seam=s.mark_seam,
        mark_sharp=s.mark_sharp,
        harden_normals=s.harden_normals,
        miter_outer=s.miter_outer,
        miter_inner="SHARP",
        vmesh_method="ADJ",
        face_strength_mode="NONE",
    )

    try:
        res = bmesh.ops.bevel(bm, geom=list(valid_edges) + verts_in_sel, **kwargs)
    except Exception:
        res = bmesh.ops.bevel(bm, geom=list(valid_edges), **kwargs)

    targets = {}
    clamped = 0

    if s.clamp_mode == "SMART" and kd is not None:
        for v in bm.verts:
            if not v.is_valid or tuple(v.co) in orig_set:
                continue
            co0, idx, _dist = kd.find(v.co)
            origin = co0.copy() if hasattr(co0, "copy") else Vector(co0)
            targets[v] = (origin, (v.co - origin) * scale, idx)

        factor = _smart_factors(targets, s.clearance)
        for v, (origin, d_full, key) in targets.items():
            f = factor.get(key, 1.0)
            v.co = origin + d_full * f
            if f < 1.0:
                clamped += 1

    result_faces = [f for f in res.get("faces", []) if f.is_valid]

    if s.merge and result_faces:
        merge_set = set()
        for f in result_faces:
            for v in f.verts:
                if v.is_valid:
                    merge_set.add(v)
                    for e in v.link_edges:
                        ov = e.other_vert(v)
                        if ov.is_valid:
                            merge_set.add(ov)
        if merge_set:
            bmesh.ops.remove_doubles(bm, verts=list(merge_set), dist=s.merge_distance)
        result_faces = [f for f in result_faces if f.is_valid]

    if s.wear_mode != "FRESH" and result_faces:
        result_faces = wear.apply_edge_wear(
            bm,
            result_faces,
            s.width,
            s.wear_mode,
            s.wear_strength,
            s.wear_scale,
            s.wear_seed,
        )

    if s.select_result:
        for v in bm.verts:
            v.select_set(False)
        for e in bm.edges:
            e.select_set(False)
        for f in bm.faces:
            f.select_set(False)
        for f in result_faces:
            f.select_set(True)
        bm.select_flush(True)

    bm.normal_update()

    return {
        "faces": result_faces,
        "moved": len(targets),
        "clamped": clamped,
        "invalid_ids": 0,
    }


def bevel_edit_objects(context, objs, s: BevelSettings, saved_map=None):
    """Bevel selected edges on edit-mode objects, supporting custom CurveProfile shapes."""
    use_editor = s.profile_id == EDITOR_PROFILE_ID
    prof = None if use_editor else (profiles.get_profile(s.profile_id) if s.profile_id else None)

    if not use_editor and (prof is None or prof.points is None):
        total_edges = 0
        total_moved = 0
        total_clamped = 0
        for ob in objs:
            me = ob.data
            bm = bmesh.from_edit_mesh(me)
            if saved_map is not None and ob.name in saved_map:
                bm.edges.ensure_lookup_table()
                edges = [bm.edges[i] for i in saved_map[ob.name] if 0 <= i < len(bm.edges)]
            else:
                edges = [e for e in bm.edges if e.select]
            if not edges:
                continue
            total_edges += len(edges)
            res = bevel_edges(bm, edges, s)
            total_moved += res["moved"]
            total_clamped += res["clamped"]
            bmesh.update_edit_mesh(me, loop_triangles=True, destructive=True)
        return {"edges": total_edges, "moved": total_moved, "clamped": total_clamped}

    # Custom CurveProfile path: use bpy.ops.mesh.bevel with profile_type="CUSTOM"
    # followed by KDTree + _smart_factors() per-corner clamping.
    obj_records = []
    all_min_lens = []
    total_edges = 0

    for ob in objs:
        me = ob.data
        bm = bmesh.from_edit_mesh(me)
        if saved_map is not None and ob.name in saved_map:
            for v in bm.verts:
                v.select_set(False)
            for e in bm.edges:
                e.select_set(False)
            for f in bm.faces:
                f.select_set(False)
            bm.edges.ensure_lookup_table()
            edges = []
            for i in saved_map[ob.name]:
                if 0 <= i < len(bm.edges):
                    e = bm.edges[i]
                    e.select_set(True)
                    edges.append(e)
            bm.select_flush(True)
            bmesh.update_edit_mesh(me, loop_triangles=False, destructive=False)
        else:
            edges = [e for e in bm.edges if e.select]

        if not edges:
            continue

        total_edges += len(edges)
        orig_coords = [v.co.copy() for v in bm.verts]
        orig_set = {tuple(c) for c in orig_coords}
        sel_verts = {v for e in edges for v in e.verts}
        lens = [e.calc_length() for v in sel_verts for e in v.link_edges]
        min_len = min([ln for ln in lens if ln > 1e-9], default=s.width)
        all_min_lens.append(min_len)
        obj_records.append((ob, orig_coords, orig_set))

    if not obj_records or s.width <= 0.0:
        return {"edges": total_edges, "moved": 0, "clamped": 0}

    if s.clamp_mode == "SMART":
        global_min = min(all_min_lens, default=s.width)
        eps = min(s.width, max(0.05 * global_min, s.width * 0.01))
        bevel_offset = eps
        scale = s.width / eps
    else:
        bevel_offset = s.width
        scale = 1.0

    cp = context.scene.tool_settings.custom_bevel_profile_preset
    if use_editor:
        cp.update()
    else:
        profiles.apply_profile_to_curve(cp, prof)

    bpy.ops.mesh.bevel(
        "EXEC_DEFAULT",
        offset=bevel_offset,
        offset_type=s.offset_type,
        segments=s.segments,
        profile_type="CUSTOM",
        affect="EDGES",
        clamp_overlap=(s.clamp_mode == "UNIFORM"),
        loop_slide=True,
        mark_seam=s.mark_seam,
        mark_sharp=s.mark_sharp,
        harden_normals=s.harden_normals,
        miter_outer=s.miter_outer,
        miter_inner="SHARP",
        vmesh_method="ADJ",
        face_strength_mode="NONE",
    )

    total_moved = 0
    total_clamped = 0

    for ob, orig_coords, orig_set in obj_records:
        me = ob.data
        bm = bmesh.from_edit_mesh(me)
        targets = {}

        if s.clamp_mode == "SMART":
            kd = kdtree.KDTree(len(orig_coords))
            for i, co in enumerate(orig_coords):
                kd.insert(co, i)
            kd.balance()

            for v in bm.verts:
                if not v.is_valid or tuple(v.co) in orig_set:
                    continue
                co0, idx, _dist = kd.find(v.co)
                origin = co0.copy() if hasattr(co0, "copy") else Vector(co0)
                targets[v] = (origin, (v.co - origin) * scale, idx)

            factor = _smart_factors(targets, s.clearance)
            for v, (origin, d_full, key) in targets.items():
                f = factor.get(key, 1.0)
                v.co = origin + d_full * f
                if f < 1.0:
                    total_clamped += 1
            total_moved += len(targets)

        if s.merge:
            merge_set = set()
            for v in bm.verts:
                if v.is_valid and tuple(v.co) not in orig_set:
                    merge_set.add(v)
                    for e in v.link_edges:
                        ov = e.other_vert(v)
                        if ov.is_valid:
                            merge_set.add(ov)
            if merge_set:
                bmesh.ops.remove_doubles(bm, verts=list(merge_set), dist=s.merge_distance)

        if s.wear_mode != "FRESH":
            bevel_faces = [f for f in bm.faces if f.is_valid and f.select]
            if bevel_faces:
                worn_faces = wear.apply_edge_wear(
                    bm,
                    bevel_faces,
                    s.width,
                    s.wear_mode,
                    s.wear_strength,
                    s.wear_scale,
                    s.wear_seed,
                )
                if s.select_result:
                    for f in worn_faces:
                        if f.is_valid:
                            f.select_set(True)
                    bm.select_flush(True)

        if not s.select_result:
            for v in bm.verts:
                v.select_set(False)
            for e in bm.edges:
                e.select_set(False)
            for f in bm.faces:
                f.select_set(False)

        bm.normal_update()
        bmesh.update_edit_mesh(me, loop_triangles=True, destructive=True)

    return {"edges": total_edges, "moved": total_moved, "clamped": total_clamped}


def apply_profile_to_modifier(
    obj,
    prof: profiles.ProfileDef,
    width: float,
    segments: int,
    angle_limit: float,
):
    """Create or update a non-destructive 'BevelPal' Bevel Modifier on obj."""
    mod = next(
        (m for m in obj.modifiers if m.type == "BEVEL" and m.name == "BevelPal"),
        None,
    )
    if mod is None:
        mod = obj.modifiers.new(name="BevelPal", type="BEVEL")

    mod.affect = "EDGES"
    mod.offset_type = "OFFSET"
    mod.width = max(0.0, float(width))
    mod.segments = max(1, int(segments))
    mod.limit_method = "ANGLE"
    mod.angle_limit = float(angle_limit)
    mod.use_clamp_overlap = True

    if prof.points is not None:
        mod.profile_type = "CUSTOM"
        profiles.apply_profile_to_curve(mod.custom_profile, prof)
    else:
        mod.profile_type = "SUPERELLIPSE"
        mod.profile = prof.superellipse if prof.superellipse is not None else 0.5

    return mod


def apply_editor_curve_to_modifier(
    obj,
    cp,
    width: float,
    segments: int,
    angle_limit: float,
):
    """Copy the live Custom Profile Editor CurveProfile into a 'BevelPal' Bevel Modifier."""
    mod = next(
        (m for m in obj.modifiers if m.type == "BEVEL" and m.name == "BevelPal"),
        None,
    )
    if mod is None:
        mod = obj.modifiers.new(name="BevelPal", type="BEVEL")

    mod.affect = "EDGES"
    mod.offset_type = "OFFSET"
    mod.width = max(0.0, float(width))
    mod.segments = max(1, int(segments))
    mod.limit_method = "ANGLE"
    mod.angle_limit = float(angle_limit)
    mod.use_clamp_overlap = True
    mod.profile_type = "CUSTOM"

    dst = mod.custom_profile
    while len(dst.points) > 2:
        dst.points.remove(dst.points[1])

    src_pts = list(cp.points)
    if len(dst.points) >= 2 and len(src_pts) >= 2:
        dst.points[0].location = (src_pts[0].location.x, src_pts[0].location.y)
        dst.points[0].handle_type_1 = src_pts[0].handle_type_1
        dst.points[0].handle_type_2 = src_pts[0].handle_type_2
        dst.points[1].location = (src_pts[-1].location.x, src_pts[-1].location.y)
        dst.points[1].handle_type_1 = src_pts[-1].handle_type_1
        dst.points[1].handle_type_2 = src_pts[-1].handle_type_2

    for p in src_pts[1:-1]:
        pt = dst.points.add(float(p.location.x), float(p.location.y))
        pt.handle_type_1 = p.handle_type_1
        pt.handle_type_2 = p.handle_type_2

    dst.use_sample_straight_edges = bool(getattr(cp, "use_sample_straight_edges", True))
    dst.use_sample_even_lengths = False
    dst.update()
    return mod
