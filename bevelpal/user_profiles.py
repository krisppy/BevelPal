"""Persistent custom user bevel profiles and 64x64 silhouette icon generator."""

import json
import math
import os
import re
import struct
import zlib

import bpy  # type: ignore

_OVERRIDE_DIR: str | None = None
_USER_PROFILES_CACHE: list | None = None


def set_override_dir(path: str | None) -> None:
    """Override config directory (used by automated tests)."""
    global _OVERRIDE_DIR, _USER_PROFILES_CACHE
    _OVERRIDE_DIR = path
    _USER_PROFILES_CACHE = None


def get_config_dir() -> str | None:
    if _OVERRIDE_DIR:
        os.makedirs(_OVERRIDE_DIR, exist_ok=True)
        return _OVERRIDE_DIR
    try:
        return bpy.utils.user_resource("CONFIG", path="bevelpal", create=True)
    except Exception:
        return None


def get_user_icons_dir() -> str | None:
    cfg = get_config_dir()
    if not cfg:
        return None
    d = os.path.join(cfg, "icons")
    os.makedirs(d, exist_ok=True)
    return d


def get_user_icon_path(profile_id: str) -> str | None:
    d = get_user_icons_dir()
    if not d:
        return None
    return os.path.join(d, f"{profile_id}.png")


def _json_path() -> str | None:
    cfg = get_config_dir()
    if not cfg:
        return None
    return os.path.join(cfg, "user_profiles.json")


def load_user_profiles(force: bool = False) -> list:
    """Load saved user ProfileDef list from user_profiles.json."""
    global _USER_PROFILES_CACHE
    if _USER_PROFILES_CACHE is not None and not force:
        return list(_USER_PROFILES_CACHE)

    from . import profiles

    path = _json_path()
    loaded: list[profiles.ProfileDef] = []
    if path and os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, list):
                for idx, item in enumerate(raw, start=1):
                    if not isinstance(item, dict):
                        continue
                    pid = str(item.get("id") or f"usr_{idx:02d}")
                    name = str(item.get("name") or f"Custom {idx}")
                    code = str(item.get("code") or f"USR{idx:02d}")
                    segs = max(1, min(64, int(item.get("default_segments", 8))))
                    width = max(0.001, float(item.get("default_width", 0.05)))
                    pts_raw = item.get("points") or []
                    pts = tuple((float(p[0]), float(p[1]), str(p[2])) for p in pts_raw if len(p) >= 3)
                    eh = str(item.get("endpoint_handle", "VECTOR"))
                    straight = bool(item.get("sample_straight_edges", True))
                    loaded.append(
                        profiles.ProfileDef(
                            id=pid,
                            code=code,
                            name=name,
                            category="USER",
                            pro=True,
                            tags=("user", "custom", name.lower()),
                            default_segments=segs,
                            default_width=width,
                            superellipse=None,
                            points=pts,
                            endpoint_handle=eh,
                            sample_straight_edges=straight,
                        )
                    )
        except Exception:
            loaded = []

    _USER_PROFILES_CACHE = loaded
    return list(loaded)


def _write_user_profiles(items: list) -> None:
    global _USER_PROFILES_CACHE
    _USER_PROFILES_CACHE = list(items)
    path = _json_path()
    if not path:
        return
    data = []
    for idx, p in enumerate(items, start=1):
        data.append(
            {
                "id": p.id,
                "code": f"USR{idx:02d}",
                "name": p.name,
                "default_segments": p.default_segments,
                "default_width": p.default_width,
                "points": [[pt[0], pt[1], pt[2]] for pt in (p.points or ())],
                "endpoint_handle": p.endpoint_handle,
                "sample_straight_edges": p.sample_straight_edges,
            }
        )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def render_user_icon_png(prof, out_path: str) -> None:
    """Render a 64x64 monochrome silhouette PNG for a user ProfileDef."""
    from . import profiles

    size = 64
    sub = 2
    pad = 8.0
    span = size - 2.0 * pad

    def to_px(pt):
        return (pad + pt[0] * span, pad + (1.0 - pt[1]) * span)

    def point_in_poly(x, y, poly):
        inside = False
        n = len(poly)
        j = n - 1
        for i in range(n):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    def dist_seg(px, py, ax, ay, bx, by):
        dx = bx - ax
        dy = by - ay
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(px - ax, py - ay)
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    curve_norm = profiles.sample_profile_polyline(prof, steps=36)
    curve_px = [to_px(pt) for pt in curve_norm]
    poly_px = [to_px((0.0, 0.0)), to_px((0.0, 1.0))] + curve_px + [to_px((1.0, 0.0))]

    rgba = bytearray(size * size * 4)
    inv_sub2 = 1.0 / (sub * sub)
    stroke_r = 1.8

    for py in range(size):
        for px in range(size):
            fill_hits = 0
            stroke_hits = 0
            for sy in range(sub):
                y = py + (sy + 0.5) / sub
                for sx in range(sub):
                    x = px + (sx + 0.5) / sub
                    if point_in_poly(x, y, poly_px):
                        fill_hits += 1
                    min_d = 999.0
                    for i in range(len(curve_px) - 1):
                        d = dist_seg(x, y, curve_px[i][0], curve_px[i][1], curve_px[i + 1][0], curve_px[i + 1][1])
                        if d < min_d:
                            min_d = d
                    if min_d <= stroke_r:
                        stroke_hits += 1

            fill_cov = fill_hits * inv_sub2
            stroke_cov = stroke_hits * inv_sub2
            if fill_cov <= 0.0 and stroke_cov <= 0.0:
                continue

            fa = fill_cov * 0.85
            sa = stroke_cov
            out_a = sa + fa * (1.0 - sa)
            if out_a <= 1e-4:
                continue
            r = (255.0 * sa + 204.0 * fa * (1.0 - sa)) / out_a
            g = (255.0 * sa + 212.0 * fa * (1.0 - sa)) / out_a
            b = (255.0 * sa + 223.0 * fa * (1.0 - sa)) / out_a

            idx = (py * size + px) * 4
            rgba[idx] = max(0, min(255, int(round(r))))
            rgba[idx + 1] = max(0, min(255, int(round(g))))
            rgba[idx + 2] = max(0, min(255, int(round(b))))
            rgba[idx + 3] = max(0, min(255, int(round(out_a * 255.0))))

    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)
        start = y * stride
        raw.extend(rgba[start : start + stride])
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(png)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return slug or "custom"


def save_user_profile(name: str, cp, default_segments: int = 8, default_width: float = 0.05):
    """Save a CurveProfile into user_profiles.json, render its icon, and return ProfileDef."""
    from . import icons, profiles

    clean_name = (name or "").strip() or "My Custom Profile"
    pid = f"usr_{_slugify(clean_name)}"

    pts_list = list(cp.points)
    mid_pts = tuple(
        (round(float(p.location.x), 4), round(float(p.location.y), 4), str(p.handle_type_1))
        for p in pts_list[1:-1]
    )
    eh = str(pts_list[0].handle_type_1) if pts_list else "VECTOR"
    straight = bool(getattr(cp, "use_sample_straight_edges", True))

    existing = load_user_profiles(force=True)
    idx_match = next((i for i, p in enumerate(existing) if p.id == pid), None)
    code = f"USR{(idx_match + 1) if idx_match is not None else (len(existing) + 1):02d}"

    prof = profiles.ProfileDef(
        id=pid,
        code=code,
        name=clean_name,
        category="USER",
        pro=True,
        tags=("user", "custom", clean_name.lower()),
        default_segments=max(1, min(64, int(default_segments))),
        default_width=max(0.001, float(default_width)),
        superellipse=None,
        points=mid_pts,
        endpoint_handle=eh,
        sample_straight_edges=straight,
    )

    if idx_match is not None:
        existing[idx_match] = prof
    else:
        existing.append(prof)
    _write_user_profiles(existing)

    icon_path = get_user_icon_path(prof.id)
    if icon_path:
        render_user_icon_png(prof, icon_path)
        icons.load_user_profile_icon(prof.id, icon_path)

    return prof


def delete_user_profile(profile_id: str) -> bool:
    """Delete a saved user profile by ID."""
    existing = load_user_profiles(force=True)
    kept = [p for p in existing if p.id != profile_id]
    if len(kept) == len(existing):
        return False
    _write_user_profiles(kept)

    icon_path = get_user_icon_path(profile_id)
    if icon_path and os.path.isfile(icon_path):
        try:
            os.remove(icon_path)
        except Exception:
            pass
    return True
