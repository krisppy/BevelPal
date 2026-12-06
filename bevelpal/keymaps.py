"""BevelPal keymap registration (Ctrl+Alt+B in Mesh Edit Mode)."""

import bpy  # type: ignore

addon_keymaps = []


def register():
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    if kc is None:
        return
    km = kc.keymaps.new(name="Mesh", space_type="EMPTY")
    kmi = km.keymap_items.new(
        "mesh.bevelpal",
        "B",
        "PRESS",
        ctrl=True,
        alt=True,
    )
    addon_keymaps.append((km, kmi))


def unregister():
    for km, kmi in addon_keymaps:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    addon_keymaps.clear()
