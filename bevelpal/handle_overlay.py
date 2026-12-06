"""Interactive 3D viewport width handle overlay (gpu + blf) for BevelPal."""

import math
import bpy  # type: ignore
import blf  # type: ignore
import gpu  # type: ignore
from bpy_extras import view3d_utils  # type: ignore
from gpu_extras.batch import batch_for_shader  # type: ignore


def get_window_region_and_rv3d(context):
    """Return the VIEW_3D WINDOW region and RegionView3D even when invoked from UI/N-panel."""
    area = getattr(context, "area", None)
    win_region = None
    if area is not None:
        win_region = next((r for r in area.regions if r.type == "WINDOW"), None)
    if win_region is None:
        win_region = getattr(context, "region", None)
    space = getattr(context, "space_data", None)
    rv3d = getattr(space, "region_3d", None) or getattr(context, "region_data", None)
    return win_region, rv3d


def compute_handle_screen_pos(context, anchor_world, dir_world, width):
    """Project the 3D anchor and width direction into 2D region pixel coordinates."""
    if anchor_world is None or dir_world is None:
        return None
    region, rv3d = get_window_region_and_rv3d(context)
    if region is None or rv3d is None:
        return None

    p0 = view3d_utils.location_3d_to_region_2d(region, rv3d, anchor_world)
    if p0 is None:
        return None

    tip_world = anchor_world + dir_world * max(float(width), 0.05)
    p1 = view3d_utils.location_3d_to_region_2d(region, rv3d, tip_world)
    if p1 is not None:
        vx = p1.x - p0.x
        vy = p1.y - p0.y
        proj_len = math.hypot(vx, vy)
    else:
        vx, vy, proj_len = 1.0, 0.0, 0.0

    if proj_len < 1e-3:
        dx, dy = 1.0, 0.0
    else:
        dx, dy = vx / proj_len, vy / proj_len

    stem_len = max(48.0, min(140.0, proj_len + 38.0))
    kx = p0.x + dx * stem_len
    ky = p0.y + dy * stem_len
    return {
        "anchor": (p0.x, p0.y),
        "knob": (kx, ky),
        "dir2d": (dx, dy),
    }


def hit_test(op, context, mouse_x: float, mouse_y: float) -> bool:
    """Return True if window-absolute (mouse_x, mouse_y) is over the handle knob or pill."""
    region, _rv3d = get_window_region_and_rv3d(context)
    if region is None:
        return False
    mx = mouse_x - region.x
    my = mouse_y - region.y
    anchor = getattr(op, "_handle_anchor", None)
    hdir = getattr(op, "_handle_dir", None)
    info = compute_handle_screen_pos(context, anchor, hdir, getattr(op, "width", 0.05))
    if info is None:
        return False
    kx, ky = info["knob"]
    if math.hypot(mx - kx, my - ky) <= 22.0:
        return True
    # Pill hit box to the right of the knob
    if (kx + 12.0) <= mx <= (kx + 92.0) and (ky - 14.0) <= my <= (ky + 14.0):
        return True
    return False


def _draw_circle_fan(shader, cx, cy, radius, color, segments=24):
    verts = [(cx, cy)]
    for i in range(segments + 1):
        ang = (i / segments) * (math.pi * 2.0)
        verts.append((cx + math.cos(ang) * radius, cy + math.sin(ang) * radius))
    batch = batch_for_shader(shader, "TRI_FAN", {"pos": verts})
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def _draw_circle_ring(shader, cx, cy, radius, color, width=2.0, segments=28):
    verts = []
    for i in range(segments + 1):
        ang = (i / segments) * (math.pi * 2.0)
        verts.append((cx + math.cos(ang) * radius, cy + math.sin(ang) * radius))
    gpu.state.line_width_set(width)
    batch = batch_for_shader(shader, "LINE_STRIP", {"pos": verts})
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def _draw_rounded_rect(shader, x0, y0, x1, y1, color):
    verts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    indices = ((0, 1, 2), (0, 2, 3))
    batch = batch_for_shader(shader, "TRIS", {"pos": verts}, indices=indices)
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def draw_handle(op):
    """Draw the interactive 3D bevel width handle and live readout in VIEW_3D."""
    if bpy.app.background or getattr(op, "_select_mode", False):
        return
    context = bpy.context
    anchor = getattr(op, "_handle_anchor", None)
    hdir = getattr(op, "_handle_dir", None)
    info = compute_handle_screen_pos(context, anchor, hdir, getattr(op, "width", 0.05))
    if info is None:
        return

    ax, ay = info["anchor"]
    kx, ky = info["knob"]
    active = bool(getattr(op, "_dragging_handle", False) or getattr(op, "_hover_handle", False))

    cyan = (0.27, 0.85, 0.90, 1.0)
    amber = (0.96, 0.66, 0.14, 1.0)
    col = amber if active else cyan
    glow = (amber[0], amber[1], amber[2], 0.24) if active else (cyan[0], cyan[1], cyan[2], 0.18)

    try:
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")

        # Stem line
        gpu.state.line_width_set(2.5 if active else 2.0)
        line_batch = batch_for_shader(shader, "LINES", {"pos": [(ax, ay), (kx, ky)]})
        shader.bind()
        shader.uniform_float("color", col)
        line_batch.draw(shader)

        # Anchor dot
        _draw_circle_fan(shader, ax, ay, 4.5, col, segments=16)

        # Outer glow + knob + crisp rim
        _draw_circle_fan(shader, kx, ky, 15.0 if active else 13.0, glow, segments=24)
        _draw_circle_fan(shader, kx, ky, 8.5 if active else 7.5, col, segments=24)
        _draw_circle_ring(shader, kx, ky, 9.5 if active else 8.5, (1.0, 1.0, 1.0, 0.9), width=1.6)

        # Width readout pill
        label = f"{getattr(op, 'width', 0.0):.3f} m"
        font_id = 0
        blf.size(font_id, 12)
        tw, th = blf.dimensions(font_id, label)
        px0 = kx + 15.0
        py0 = ky - 11.0
        px1 = px0 + tw + 14.0
        py1 = ky + 11.0
        _draw_rounded_rect(shader, px0, py0, px1, py1, (0.08, 0.09, 0.13, 0.86))
        gpu.state.line_width_set(1.2)
        border = [(px0, py0), (px1, py0), (px1, py1), (px0, py1), (px0, py0)]
        b_batch = batch_for_shader(shader, "LINE_STRIP", {"pos": border})
        shader.bind()
        shader.uniform_float("color", col)
        b_batch.draw(shader)

        blf.color(font_id, 0.95, 0.97, 1.0, 1.0)
        blf.position(font_id, px0 + 7.0, ky - th * 0.45, 0.0)
        blf.draw(font_id, label)
    finally:
        gpu.state.blend_set("NONE")
        gpu.state.line_width_set(1.0)
