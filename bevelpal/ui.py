"""BevelPal N-panel Profile Library browser and Edit Mode menu entries."""

import bpy  # type: ignore

from . import edition, icons, profiles, state, wear


class BEVELPAL_PT_main(bpy.types.Panel):
    bl_label = "BevelPal"
    bl_idname = "BEVELPAL_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BevelPal"

    def draw_header(self, _context):
        icon_id = icons.get_icon_id("kp_labs")
        if icon_id:
            self.layout.label(text="", icon_value=icon_id)

    def draw(self, context):
        layout = self.layout
        bp = getattr(context.scene, "bevelpal", None)

        # Primary Action
        if context.mode == "EDIT_MESH":
            col = layout.column(align=True)
            col.scale_y = 1.3
            col.operator_context = "INVOKE_DEFAULT"
            op = col.operator("mesh.bevelpal", text="Bevel (Interactive)", icon="MOD_BEVEL")
            op.use_scene_profile = True
        else:
            col = layout.column(align=True)
            col.scale_y = 1.3
            col.operator_context = "EXEC_DEFAULT"
            col.operator("object.bevelpal_apply_modifier", text="Apply to Bevel Modifier", icon="MOD_BEVEL")

        # Profile Library Browser
        if bp is not None:
            lib = layout.box()
            header_row = lib.row(align=True)
            header_row.label(text="Profile Library", icon="ASSET_MANAGER")
            header_row.prop(bp, "use_profile_segments", text="Auto Segs", toggle=True)

            lib.prop(bp, "category", text="")
            lib.prop(bp, "search", text="", icon="VIEWZOOM")

            lib.template_icon_view(bp, "active_profile", show_labels=True, scale=3.5, scale_popup=4.5)

            pid = getattr(bp, "active_profile", "NONE")
            prof = profiles.get_profile(pid) if pid and pid != "NONE" else None
            if prof is not None:
                info_row = lib.row(align=True)
                info_row.label(text=f"{prof.code} · {edition.format_profile_label(prof)}")
                info_row.label(text=f"{prof.default_segments} segs")
                fav_icon = "SOLO_ON" if state.is_favorite(prof.id) else "SOLO_OFF"
                fav_op = info_row.operator("bevelpal.toggle_favorite", text="", icon=fav_icon, emboss=False)
                fav_op.profile_id = prof.id

                if not edition.is_profile_unlocked(prof):
                    pro_box = lib.box()
                    pro_box.label(text="BevelPal Pro required for this profile", icon="LOCKED")
                    pro_box.operator("wm.url_open", text="Get BevelPal Pro", icon="URL").url = edition.PRO_STORE_URL

        # Mode-specific controls
        if context.mode == "EDIT_MESH":
            if bp is not None:
                wear_box = layout.box()
                wear_box.label(text="Edge Wear", icon="MOD_DISPLACE")
                wear_box.prop(bp, "wear_mode", text="")
                wm_id = getattr(bp, "wear_mode", "FRESH")
                if not wear.is_wear_unlocked(wm_id):
                    pro_w = wear_box.box()
                    pro_w.label(text="BevelPal Pro required for Edge Wear", icon="LOCKED")
                    pro_w.operator("wm.url_open", text="Get BevelPal Pro", icon="URL").url = edition.PRO_STORE_URL
                elif wm_id != "FRESH":
                    col_w = wear_box.column(align=True)
                    col_w.prop(bp, "wear_strength", slider=True)
                    col_w.prop(bp, "wear_scale", slider=True)
                    col_w.prop(bp, "wear_seed")

            row = layout.row(align=True)
            row.operator_context = "EXEC_DEFAULT"
            for preset_id, label in (("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High")):
                op = row.operator("mesh.bevelpal", text=label)
                op.preset = preset_id
                op.preset_pending = True

            layout.label(text="Press F9 to fine-tune the last bevel", icon="PREFERENCES")
        else:
            if bp is not None:
                mod_box = layout.box()
                mod_box.label(text="Modifier Sync", icon="MODIFIER")
                mod_box.prop(bp, "bevel_width")
                mod_box.prop(bp, "modifier_angle_limit")

        # Custom Profile Editor & User Presets
        if bp is not None:
            ed_box = layout.box()
            ed_hdr = ed_box.row(align=True)
            tria = "TRIA_DOWN" if bp.show_profile_editor else "TRIA_RIGHT"
            ed_hdr.prop(bp, "show_profile_editor", text="Custom Profile Editor", icon=tria, emboss=False)
            if bp.show_profile_editor:
                if not edition.is_pro():
                    pro_ed = ed_box.box()
                    pro_ed.label(text="BevelPal Pro required for Custom Editor", icon="LOCKED")
                    pro_ed.operator("wm.url_open", text="Get BevelPal Pro", icon="URL").url = edition.PRO_STORE_URL
                else:
                    top_ed = ed_box.row(align=True)
                    top_ed.operator("bevelpal.load_to_editor", text="Load Active", icon="IMPORT")
                    top_ed.operator("bevelpal.use_editor_curve", text="Preview Live", icon="PLAY")
                    ed_box.template_curveprofile(context.scene.tool_settings, "custom_bevel_profile_preset")
                    row_meta = ed_box.row(align=True)
                    row_meta.prop(bp, "editor_name", text="")
                    row_meta.prop(bp, "editor_segments", text="Segs")
                    act_row = ed_box.row(align=True)
                    act_row.operator("bevelpal.save_user_profile", text="Save Preset", icon="FILE_TICK")
                    pid = getattr(bp, "active_profile", "NONE")
                    prof = profiles.get_profile(pid) if pid and pid != "NONE" else None
                    del_col = act_row.column(align=True)
                    del_col.enabled = bool(prof is not None and prof.category == "USER")
                    del_op = del_col.operator("bevelpal.delete_user_profile", text="", icon="TRASH")
                    if prof is not None:
                        del_op.profile_id = prof.id


def draw_menu_entry(self, _context):
    layout = self.layout
    layout.separator()
    layout.operator_context = "INVOKE_DEFAULT"
    icon_id = icons.get_icon_id("kp_labs")
    if icon_id:
        op = layout.operator("mesh.bevelpal", text="BevelPal", icon_value=icon_id)
    else:
        op = layout.operator("mesh.bevelpal", text="BevelPal", icon="MOD_BEVEL")
    op.use_scene_profile = True
