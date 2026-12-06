"""Scene state, profile browser properties, and local favorites persistence."""

import json
import math
import os
import time
import bpy  # type: ignore
from bpy.props import (  # type: ignore
    BoolProperty,
    EnumProperty,
    FloatProperty,
    StringProperty,
)

from . import edition, icons, profiles, user_profiles, wear

_ENUM_ITEMS_CACHE: list[tuple] = []
_FAVORITES_CACHE: set[str] | None = None
_LAST_FILTER_TS: float = 0.0
_PENDING_PROFILE_ID: str | None = None
_SYNCING_FROM_MODAL: bool = False


def _favorites_path() -> str | None:
    try:
        cfg = bpy.utils.user_resource("CONFIG", path="bevelpal", create=True)
        if cfg:
            return os.path.join(cfg, "favorites.json")
    except Exception:
        pass
    return None


def load_favorites() -> set[str]:
    global _FAVORITES_CACHE
    if _FAVORITES_CACHE is not None:
        return set(_FAVORITES_CACHE)
    path = _favorites_path()
    favs: set[str] = set()
    if path and os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                favs = {str(x) for x in data if profiles.get_profile(str(x)) is not None}
        except Exception:
            favs = set()
    _FAVORITES_CACHE = favs
    return set(favs)


def save_favorites(favs: set[str]) -> None:
    global _FAVORITES_CACHE
    clean = sorted(x for x in favs if profiles.get_profile(x) is not None)
    _FAVORITES_CACHE = set(clean)
    path = _favorites_path()
    if not path:
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(clean, f, indent=2)
    except Exception:
        pass


def is_favorite(profile_id: str) -> bool:
    return profile_id in load_favorites()


def toggle_favorite(profile_id: str) -> bool:
    if profiles.get_profile(profile_id) is None:
        return False
    favs = load_favorites()
    if profile_id in favs:
        favs.remove(profile_id)
        added = False
    else:
        favs.add(profile_id)
        added = True
    save_favorites(favs)
    return added


def _category_items(_self, _context):
    all_count = len(profiles.all_profiles())
    usr_count = len(user_profiles.load_user_profiles())
    items = [
        ("ALL", f"All ({all_count})", f"Show all {all_count} semantic bevel profiles", "COLLAPSEMENU", 0),
        ("FAVORITES", "Favorites", "Show starred favorite profiles", "SOLO_ON", 1),
        ("USER", f"User ({usr_count})", "Your saved custom bevel profiles", "USER", 2),
    ]
    for idx, (cid, label, desc) in enumerate(profiles.CATEGORIES, start=3):
        items.append((cid, label, desc, "NONE", idx))
    return items


def _profile_enum_items(self, _context):
    global _ENUM_ITEMS_CACHE
    cat = getattr(self, "category", "ALL")
    search = getattr(self, "search", "")
    favs = load_favorites() if cat == "FAVORITES" else None
    matched = profiles.filter_profiles(category=cat, search=search, favorites=favs)
    if not matched:
        _ENUM_ITEMS_CACHE = [("NONE", "No matching profiles", "Adjust category or search query", "INFO", 0)]
        return _ENUM_ITEMS_CACHE

    items = []
    for idx, prof in enumerate(matched):
        label = edition.format_profile_label(prof)
        desc = f"[{prof.code}] {prof.name} — {', '.join(prof.tags[:4])}"
        icon_id = icons.get_profile_icon_id(prof.id)
        if icon_id:
            items.append((prof.id, label, desc, icon_id, idx))
        else:
            items.append((prof.id, label, desc, "MOD_BEVEL", idx))
    _ENUM_ITEMS_CACHE = items
    return _ENUM_ITEMS_CACHE


def _on_filter_change(_self, _context):
    global _LAST_FILTER_TS
    _LAST_FILTER_TS = time.monotonic()


def _deferred_preview():
    global _PENDING_PROFILE_ID
    pid = _PENDING_PROFILE_ID
    _PENDING_PROFILE_ID = None
    if pid:
        from . import operators
        operators.trigger_profile_preview(pid)
    return None


def _on_active_profile_update(self, _context):
    global _PENDING_PROFILE_ID
    if bpy.app.background or _SYNCING_FROM_MODAL:
        return
    if time.monotonic() - _LAST_FILTER_TS < 0.25:
        return
    pid = getattr(self, "active_profile", "NONE")
    if not pid or pid == "NONE":
        return
    _PENDING_PROFILE_ID = pid
    if not bpy.app.timers.is_registered(_deferred_preview):
        bpy.app.timers.register(_deferred_preview, first_interval=0.01)


def _wear_enum_items(_self, _context):
    return [
        (wid, wear.format_wear_label(wid), desc, idx)
        for idx, (wid, _name, desc, _is_pro) in enumerate(wear.WEAR_MODES)
    ]


def _on_wear_update(_self, _context):
    if bpy.app.background or _SYNCING_FROM_MODAL:
        return
    from . import operators
    operators.sync_active_modal_wear()


class BevelPalSceneProps(bpy.types.PropertyGroup):
    category: EnumProperty(
        name="Category",
        description="Filter bevel profiles by category",
        items=_category_items,
        update=_on_filter_change,
    )
    search: StringProperty(
        name="Search",
        description="Filter profiles by name, code, or tag (e.g. apple, cnc, shadow, gundam)",
        default="",
        options={"TEXTEDIT_UPDATE"},
        update=_on_filter_change,
    )
    active_profile: EnumProperty(
        name="Profile",
        description="Active semantic bevel profile",
        items=_profile_enum_items,
        update=_on_active_profile_update,
    )
    use_profile_segments: BoolProperty(
        name="Auto Segments",
        description="Use each profile's recommended segment count automatically",
        default=True,
    )
    bevel_width: FloatProperty(
        name="Width",
        description="Default bevel width for quick bevel and Bevel Modifier sync",
        default=0.05,
        min=0.0,
        soft_max=1.0,
        subtype="DISTANCE",
        precision=4,
        step=0.1,
    )
    modifier_angle_limit: FloatProperty(
        name="Angle Limit",
        description="Angle limit when syncing BevelPal profile to a Bevel Modifier",
        default=math.radians(30.0),
        min=0.0,
        max=math.pi,
        subtype="ANGLE",
    )
    wear_mode: EnumProperty(
        name="Edge Wear",
        description="Procedural 3D edge wear modifier applied after beveling",
        items=_wear_enum_items,
        update=_on_wear_update,
    )
    wear_strength: FloatProperty(
        name="Strength",
        description="Intensity of the 3D edge wear displacement",
        default=1.0,
        min=0.0,
        soft_max=2.0,
        max=3.0,
        update=_on_wear_update,
    )
    wear_scale: FloatProperty(
        name="Scale",
        description="Spatial frequency of the 3D edge wear pattern",
        default=1.0,
        min=0.1,
        soft_max=4.0,
        max=10.0,
        update=_on_wear_update,
    )
    wear_seed: bpy.props.IntProperty(
        name="Seed",
        description="Random seed for procedural 3D edge wear",
        default=0,
        min=0,
        max=9999,
        update=_on_wear_update,
    )
    show_profile_editor: BoolProperty(
        name="Custom Profile Editor",
        description="Expand or collapse the Custom Profile Editor",
        default=False,
    )
    editor_name: StringProperty(
        name="Name",
        description="Preset name for saving the custom profile",
        default="My Custom Profile",
    )
    editor_segments: bpy.props.IntProperty(
        name="Segments",
        description="Default segment count for the saved custom profile",
        default=8,
        min=1,
        max=64,
    )
