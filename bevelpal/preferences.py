"""BevelPal add-on preferences."""

import bpy  # type: ignore
import rna_keymap_ui  # type: ignore

from . import edition, icons, updater


class BevelPalPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    def draw(self, context):
        layout = self.layout
        icon_id = icons.get_icon_id("kp_labs")
        if icon_id:
            row = layout.row()
            row.alignment = "LEFT"
            row.template_icon(icon_value=icon_id, scale=2.2)
        layout.label(text="Edit Mode: Ctrl+Alt+B or right-click > BevelPal")

        box = layout.box()
        box.label(text="Hotkey")
        col = box.column()
        try:
            kc = context.window_manager.keyconfigs.user
            km = kc.keymaps.get("Mesh") if kc is not None else None
            if km is not None:
                kmi = next((item for item in km.keymap_items if item.idname == "mesh.bevelpal"), None)
                if kmi is not None:
                    rna_keymap_ui.draw_kmi([], kc, km, kmi, col, 0)
                else:
                    col.label(text="Keymap item not found in Mesh keymap.")
            else:
                col.label(text="Mesh keymap not found.")
        except Exception as exc:
            col.label(text=f"Unable to display keymap: {exc}")

        upd_box = layout.box()
        upd_row = upd_box.row(align=True)
        st = updater.get_state()
        title = "BevelPal Pro" if edition.is_pro() else "BevelPal"
        ver = updater.get_current_version_str()
        if st.get("update_available"):
            upd_row.label(
                text=f"Update available: v{st['latest_version']} (current v{ver})",
                icon="INFO",
            )
            op = upd_row.operator("wm.url_open", text="Open Release")
            op.url = st.get("latest_url") or updater.RELEASES_URL
        elif st.get("checking"):
            upd_row.label(text="Checking GitHub Releases...", icon="TIME")
        else:
            if st.get("checked") and not st.get("error"):
                lbl = f"{title} v{ver} (up to date)"
                ico = "CHECKMARK"
            else:
                lbl = f"{title} v{ver}"
                ico = "PREFERENCES"
            upd_row.label(text=lbl, icon=ico)
            upd_row.operator("bevelpal.check_updates", text="Check Updates", icon="URL")
        if st.get("error"):
            upd_box.label(text=f"Update check: {st['error']}", icon="ERROR")
