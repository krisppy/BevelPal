"""Custom KP Labs and Profile Library icon loader for BevelPal."""

import os
import bpy.utils.previews  # type: ignore

_pcoll = None


def register():
    global _pcoll
    unregister()
    pcoll = bpy.utils.previews.new()
    icons_dir = os.path.join(os.path.dirname(__file__), "icons")
    if os.path.isdir(icons_dir):
        for fn in sorted(os.listdir(icons_dir)):
            if fn.lower().endswith(".png"):
                key = os.path.splitext(fn)[0]
                pcoll.load(key, os.path.join(icons_dir, fn), "IMAGE")

    prof_dir = os.path.join(icons_dir, "profiles")
    if os.path.isdir(prof_dir):
        for fn in sorted(os.listdir(prof_dir)):
            if fn.lower().endswith(".png"):
                key = f"prof_{os.path.splitext(fn)[0]}"
                pcoll.load(key, os.path.join(prof_dir, fn), "IMAGE")

    from . import user_profiles
    user_dir = user_profiles.get_user_icons_dir()
    if user_dir and os.path.isdir(user_dir):
        for fn in sorted(os.listdir(user_dir)):
            if fn.lower().endswith(".png"):
                key = f"prof_{os.path.splitext(fn)[0]}"
                if key not in pcoll:
                    pcoll.load(key, os.path.join(user_dir, fn), "IMAGE")

    _pcoll = pcoll


def load_user_profile_icon(profile_id: str, filepath: str) -> None:
    """Load or reload a user profile's 64x64 PNG into the preview collection."""
    if _pcoll is None or not os.path.isfile(filepath):
        return
    key = f"prof_{profile_id}"
    if key in _pcoll:
        try:
            del _pcoll[key]
        except Exception:
            register()
            return
    try:
        _pcoll.load(key, filepath, "IMAGE")
    except Exception:
        pass


def unregister():
    global _pcoll
    if _pcoll is not None:
        try:
            bpy.utils.previews.remove(_pcoll)
        except Exception:
            pass
        _pcoll = None


def get_icon_id(name):
    if _pcoll is None:
        return 0
    item = _pcoll.get(name)
    return int(item.icon_id) if item is not None else 0


def get_profile_icon_id(profile_id: str) -> int:
    return get_icon_id(f"prof_{profile_id}")
