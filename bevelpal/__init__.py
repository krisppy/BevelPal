"""BevelPal — Smart per-corner clamped edge bevels & semantic profile studio for Blender (4.2 LTS - 5.3+)."""

bl_info = {
    "name": "BevelPal",
    "author": "KP Labs (Kris Pruekvimolphan)",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > N-panel > BevelPal / Edit Mode right-click",
    "description": "Smart per-corner clamped edge bevels with semantic profile library",
    "category": "Mesh",
}

import importlib
import bpy  # type: ignore

if "solver" in locals():
    importlib.reload(edition)
    importlib.reload(updater)
    importlib.reload(wear)
    importlib.reload(profiles)
    importlib.reload(user_profiles)
    importlib.reload(icons)
    importlib.reload(state)
    importlib.reload(solver)
    importlib.reload(handle_overlay)
    importlib.reload(operators)
    importlib.reload(ui)
    importlib.reload(preferences)
    importlib.reload(keymaps)
else:
    from . import edition, updater, wear, profiles, user_profiles, icons, state, solver, handle_overlay, operators, ui, preferences, keymaps

_CLASSES = (
    state.BevelPalSceneProps,
    preferences.BevelPalPreferences,
    operators.BEVELPAL_OT_bevel,
    operators.BEVELPAL_OT_apply_modifier,
    operators.BEVELPAL_OT_toggle_favorite,
    operators.BEVELPAL_OT_load_to_editor,
    operators.BEVELPAL_OT_save_user_profile,
    operators.BEVELPAL_OT_delete_user_profile,
    operators.BEVELPAL_OT_use_editor_curve,
    operators.BEVELPAL_OT_check_updates,
    ui.BEVELPAL_PT_main,
)


def register():
    icons.register()
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.bevelpal = bpy.props.PointerProperty(type=state.BevelPalSceneProps)
    bpy.types.VIEW3D_MT_edit_mesh_context_menu.append(ui.draw_menu_entry)
    bpy.types.VIEW3D_MT_edit_mesh_edges.append(ui.draw_menu_entry)
    keymaps.register()


def unregister():
    try:
        keymaps.unregister()
    except Exception:
        pass
    try:
        bpy.types.VIEW3D_MT_edit_mesh_edges.remove(ui.draw_menu_entry)
    except Exception:
        pass
    try:
        bpy.types.VIEW3D_MT_edit_mesh_context_menu.remove(ui.draw_menu_entry)
    except Exception:
        pass
    try:
        if hasattr(bpy.types.Scene, "bevelpal"):
            del bpy.types.Scene.bevelpal
    except Exception:
        pass
    for cls in reversed(_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
    icons.unregister()
