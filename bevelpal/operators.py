"""BevelPal interactive modal, redo, modifier sync, and favorite operators."""

import json
import bpy  # type: ignore
import bmesh  # type: ignore
from bpy.props import (  # type: ignore
    BoolProperty,
    EnumProperty,
    FloatProperty,
    IntProperty,
    StringProperty,
)
from bpy_extras import view3d_utils  # type: ignore
from mathutils import Vector  # type: ignore

from . import edition, handle_overlay, profiles, solver, state, updater, user_profiles, wear

PRESETS = {
    "LOW": {"width": 0.02, "segments": 2, "profile_type": "ROUND"},
    "MEDIUM": {"width": 0.05, "segments": 3, "profile_type": "ROUND"},
    "HIGH": {"width": 0.10, "segments": 6, "profile_type": "ROUND"},
}

_PROFILE_CYCLE = ("ROUND", "SQUARE", "CONCAVE")
_CLAMP_CYCLE = ("SMART", "UNIFORM", "NONE")
_PROFILE_LABELS = {"ROUND": "Round", "SQUARE": "Square", "CONCAVE": "Concave", "CUSTOM": "Custom"}
_CLAMP_LABELS = {"SMART": "Smart", "UNIFORM": "Uniform", "NONE": "Off"}
_ACTIVE_MODAL = None


def _curve_signature(cp):
    pts = tuple(
        (round(float(p.location.x), 4), round(float(p.location.y), 4), p.handle_type_1, p.handle_type_2)
        for p in cp.points
    )
    return pts + (bool(getattr(cp, "use_sample_straight_edges", True)),)


def apply_preset(props, name):
    """Apply preset parameter values onto an operator or property group."""
    data = PRESETS.get(name)
    if not data:
        return
    for key, val in data.items():
        setattr(props, key, val)


def _on_preset(self, _context):
    if self.preset != "CUSTOM":
        apply_preset(self, self.preset)


class BEVELPAL_OT_bevel(bpy.types.Operator):
    """Bevel selected edges with smart per-corner clamping"""

    bl_idname = "mesh.bevelpal"
    bl_label = "BevelPal Bevel"
    bl_options = {"REGISTER", "UNDO"}

    preset: EnumProperty(
        name="Preset",
        items=[
            ("CUSTOM", "Custom", "Use custom bevel settings"),
            ("LOW", "Low", "Subtle 2-segment bevel"),
            ("MEDIUM", "Medium", "Balanced 3-segment bevel"),
            ("HIGH", "High", "Wide 6-segment bevel"),
        ],
        default="CUSTOM",
        options={"SKIP_SAVE"},
        update=_on_preset,
    )
    preset_pending: BoolProperty(
        default=False,
        options={"HIDDEN", "SKIP_SAVE"},
    )
    use_scene_profile: BoolProperty(
        default=False,
        options={"HIDDEN", "SKIP_SAVE"},
    )
    profile_id: StringProperty(
        name="Library Profile",
        description="Semantic profile ID from the BevelPal Profile Library",
        default="",
        options={"SKIP_SAVE"},
    )
    edge_indices_json: StringProperty(
        default="",
        options={"HIDDEN", "SKIP_SAVE"},
    )

    width: FloatProperty(
        name="Width",
        description="Bevel offset width in object local space",
        default=0.05,
        min=0.0,
        soft_max=1.0,
        subtype="DISTANCE",
        precision=4,
        step=0.1,
    )
    offset_type: EnumProperty(
        name="Width Type",
        items=[
            ("OFFSET", "Offset", "Amount is offset of new edges from original"),
            ("WIDTH", "Width", "Amount is width of new face"),
            ("DEPTH", "Depth", "Amount is perpendicular distance from original edge to bevel face"),
        ],
        default="OFFSET",
    )
    segments: IntProperty(
        name="Segments",
        description="Number of bevel profile segments",
        default=3,
        min=1,
        max=64,
    )
    profile_type: EnumProperty(
        name="Profile",
        items=[
            ("ROUND", "Round", "Standard rounded profile (0.5)"),
            ("SQUARE", "Square", "Sharp square/chamfer profile (1.0)"),
            ("CONCAVE", "Concave", "Inward concave profile (0.2)"),
            ("CUSTOM", "Custom", "Custom superellipse shape value"),
        ],
        default="ROUND",
    )
    profile_shape: FloatProperty(
        name="Profile Shape",
        description="Superellipse profile shape when Profile is set to Custom",
        default=0.5,
        min=0.0,
        max=1.0,
    )
    clamp_mode: EnumProperty(
        name="Clamp Mode",
        items=[
            ("SMART", "Smart (Per Corner)", "Clamp only corners that would overshoot adjacent edges"),
            ("UNIFORM", "Uniform (Blender)", "Clamp all edges uniformly using Blender's built-in clamp"),
            ("NONE", "Off", "Disable overlap clamping"),
        ],
        default="SMART",
    )
    clearance: FloatProperty(
        name="Clearance",
        description="Minimum remaining edge length kept by Smart Clamp",
        default=0.001,
        min=0.0,
        subtype="DISTANCE",
        precision=4,
        step=0.05,
    )
    merge: BoolProperty(
        name="Merge Overlaps",
        description="Merge nearby vertices created by the bevel",
        default=False,
    )
    merge_distance: FloatProperty(
        name="Merge Distance",
        description="Distance threshold for merging overlapping vertices",
        default=0.001,
        min=0.0,
        subtype="DISTANCE",
        precision=4,
        step=0.05,
    )
    select_result: BoolProperty(
        name="Select Result",
        description="Select the newly created bevel faces",
        default=True,
    )
    harden_normals: BoolProperty(
        name="Harden Normals",
        description="Match normals of new faces to adjacent faces",
        default=False,
    )
    mark_sharp: BoolProperty(
        name="Mark Sharp",
        description="Mark beveled edges as sharp",
        default=False,
    )
    mark_seam: BoolProperty(
        name="Mark Seam",
        description="Mark beveled edges as UV seams",
        default=False,
    )
    miter_outer: EnumProperty(
        name="Outer Miter",
        items=[
            ("SHARP", "Sharp", "Sharp outer miter"),
            ("PATCH", "Patch", "Patch outer miter"),
            ("ARC", "Arc", "Arc outer miter"),
        ],
        default="SHARP",
    )
    wear_mode: EnumProperty(
        name="Edge Wear",
        items=[(wid, name, desc, idx) for idx, (wid, name, desc, _p) in enumerate(wear.WEAR_MODES)],
        default="FRESH",
    )
    wear_strength: FloatProperty(
        name="Wear Strength",
        default=1.0,
        min=0.0,
        soft_max=2.0,
        max=3.0,
    )
    wear_scale: FloatProperty(
        name="Wear Scale",
        default=1.0,
        min=0.1,
        soft_max=4.0,
        max=10.0,
    )
    wear_seed: IntProperty(
        name="Wear Seed",
        default=0,
        min=0,
        max=9999,
    )

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return context.mode == "EDIT_MESH" and obj is not None and obj.type == "MESH"

    def _resolve_scene_profile(self, context, init_segments=False):
        bp = getattr(context.scene, "bevelpal", None)
        if self.use_scene_profile and bp is not None:
            if not self.profile_id:
                pid = getattr(bp, "active_profile", "NONE")
                if pid and pid != "NONE":
                    self.profile_id = pid
            sc_wear = getattr(bp, "wear_mode", "FRESH")
            if wear.is_wear_unlocked(sc_wear):
                self.wear_mode = sc_wear
            else:
                self.wear_mode = "FRESH"
            self.wear_strength = getattr(bp, "wear_strength", 1.0)
            self.wear_scale = getattr(bp, "wear_scale", 1.0)
            self.wear_seed = getattr(bp, "wear_seed", 0)

        if not wear.is_wear_unlocked(self.wear_mode):
            w_name = wear.WEAR_BY_ID.get(self.wear_mode, ("", self.wear_mode))[1]
            self.report({"WARNING"}, f"BevelPal Pro required for '{w_name}' Edge Wear.")
            self.wear_mode = "FRESH"

        if self.profile_id == solver.EDITOR_PROFILE_ID:
            if not edition.is_pro():
                self.report({"WARNING"}, "BevelPal Pro required for Custom Profile Editor.")
                return False
            return True

        prof = profiles.get_profile(self.profile_id) if self.profile_id else None
        if prof is not None:
            if not edition.is_profile_unlocked(prof):
                self.report(
                    {"WARNING"},
                    f"BevelPal Pro required for '{prof.name}'. Upgrade to unlock all {len(profiles.PROFILES)} profiles.",
                )
                return False
            if init_segments and bp is not None and getattr(bp, "use_profile_segments", True):
                self.segments = prof.default_segments
            if prof.points is None and prof.superellipse is not None:
                self.profile_type = "CUSTOM"
                self.profile_shape = prof.superellipse
        return True

    def _settings(self) -> solver.BevelSettings:
        prof = profiles.get_profile(self.profile_id) if self.profile_id else None
        if prof is not None and prof.points is None and prof.superellipse is not None:
            shape = prof.superellipse
        elif self.profile_type == "CUSTOM":
            shape = self.profile_shape
        else:
            shape = solver.PROFILE_VALUES.get(self.profile_type, 0.5)

        return solver.BevelSettings(
            width=self.width,
            offset_type=self.offset_type,
            segments=self.segments,
            profile=shape,
            profile_id=self.profile_id,
            clamp_mode=self.clamp_mode,
            clearance=self.clearance,
            merge=self.merge,
            merge_distance=self.merge_distance,
            select_result=self.select_result,
            harden_normals=self.harden_normals,
            mark_sharp=self.mark_sharp,
            mark_seam=self.mark_seam,
            miter_outer=self.miter_outer,
            wear_mode=self.wear_mode,
            wear_strength=self.wear_strength,
            wear_scale=self.wear_scale,
            wear_seed=self.wear_seed,
        )

    @staticmethod
    def _edit_objects(context):
        objs = [
            ob for ob in getattr(context, "objects_in_mode_unique_data", [])
            if ob is not None and ob.type == "MESH"
        ]
        if not objs and context.edit_object is not None and context.edit_object.type == "MESH":
            objs = [context.edit_object]
        return objs

    def execute(self, context):
        if self.preset_pending:
            apply_preset(self, self.preset)
            self.preset_pending = False

        if not self._resolve_scene_profile(context, init_segments=self.use_scene_profile):
            return {"CANCELLED"}
        self.use_scene_profile = False

        settings = self._settings()
        saved_map = None
        if self.edge_indices_json:
            try:
                saved_map = json.loads(self.edge_indices_json)
            except Exception:
                saved_map = None

        res = solver.bevel_edit_objects(context, self._edit_objects(context), settings, saved_map=saved_map)
        if res["edges"] == 0:
            self.report({"WARNING"}, "BevelPal: select at least one edge")
            return {"CANCELLED"}
        return {"FINISHED"}

    def draw(self, context):
        layout = self.layout

        prof = None if self.profile_id == solver.EDITOR_PROFILE_ID else (
            profiles.get_profile(self.profile_id) if self.profile_id else None
        )
        if self.profile_id == solver.EDITOR_PROFILE_ID:
            box = layout.box()
            box.label(text="Profile: Custom Editor", icon="MOD_BEVEL")
        elif prof is not None:
            box = layout.box()
            box.label(text=f"Profile: [{prof.code}] {prof.name}", icon="MOD_BEVEL")

        row = layout.row(align=True)
        row.prop(self, "preset", expand=True)

        col = layout.column(align=True)
        col.prop(self, "width")
        col.prop(self, "offset_type")
        col.prop(self, "segments")

        if prof is None or prof.points is None:
            prof_row = layout.row(align=True)
            prof_row.prop(self, "profile_type", expand=True)
            if self.profile_type == "CUSTOM":
                layout.prop(self, "profile_shape", slider=True)

        box = layout.box()
        box.label(text="Clamp")
        box.prop(self, "clamp_mode", text="")
        if self.clamp_mode == "SMART":
            box.prop(self, "clearance")

        layout.prop(self, "merge")
        if self.merge:
            layout.prop(self, "merge_distance")

        layout.prop(self, "select_result")

        extras = layout.box()
        extras.label(text="Extras")
        extras.prop(self, "harden_normals")
        extras.prop(self, "mark_sharp")
        extras.prop(self, "mark_seam")
        extras.prop(self, "miter_outer")

        wear_box = layout.box()
        wear_box.label(text="Edge Wear")
        wear_box.prop(self, "wear_mode", text="")
        if self.wear_mode != "FRESH":
            wear_box.prop(self, "wear_strength", slider=True)
            wear_box.prop(self, "wear_scale", slider=True)
            wear_box.prop(self, "wear_seed")

    # ------------------------------------------------------------------
    # Modal interactive bevel
    # ------------------------------------------------------------------

    def _free_backups(self):
        backups = getattr(self, "_backups", None)
        if not backups:
            return
        for mb in backups.values():
            try:
                if mb is not None and mb.name in bpy.data.meshes:
                    bpy.data.meshes.remove(mb)
            except Exception:
                pass
        self._backups = {}

    def _get_bm_select_mode(self, context):
        msm = getattr(self, "_saved_select_mode", None) or tuple(context.tool_settings.mesh_select_mode)
        mode = set()
        if msm[0]:
            mode.add("VERT")
        if msm[1]:
            mode.add("EDGE")
        if msm[2]:
            mode.add("FACE")
        return mode or {"EDGE"}

    def _restore_backups(self, context):
        backups = getattr(self, "_backups", None)
        if not backups:
            return
        sel_mode = self._get_bm_select_mode(context)
        for ob in self._edit_objects(context):
            mb = backups.get(ob.name)
            if mb is None:
                continue
            me = ob.data
            bm = bmesh.from_edit_mesh(me)
            bm.clear()
            bm.from_mesh(mb)
            bm.select_mode = sel_mode
            bm.select_flush_mode()
            bmesh.update_edit_mesh(me, loop_triangles=True, destructive=True)
        if getattr(self, "_saved_select_mode", None):
            context.tool_settings.mesh_select_mode = self._saved_select_mode

    def _sync_backups_from_edit(self, context):
        backups = getattr(self, "_backups", None)
        if not backups:
            return
        sel_map = {}
        for ob in self._edit_objects(context):
            mb = backups.get(ob.name)
            if mb is None:
                continue
            bm = bmesh.from_edit_mesh(ob.data)
            bm.edges.index_update()
            sel_map[ob.name] = [e.index for e in bm.edges if e.select]
            tmp = bm.copy()
            tmp.to_mesh(mb)
            tmp.free()
        self.edge_indices_json = json.dumps(sel_map)

    def _compute_units_per_px(self, context):
        selected_world = []
        avg_scale = 1.0
        got_scale = False
        for ob in self._edit_objects(context):
            bm = bmesh.from_edit_mesh(ob.data)
            edges = [e for e in bm.edges if e.select]
            if edges:
                if not got_scale:
                    avg_scale = sum(abs(c) for c in ob.scale) / 3.0
                    got_scale = True
                mat = ob.matrix_world
                for v in {v for e in edges for v in e.verts}:
                    selected_world.append(mat @ v.co)

        region, rv3d = handle_overlay.get_window_region_and_rv3d(context)
        if selected_world and region is not None and rv3d is not None:
            mean_co = sum(selected_world, Vector((0.0, 0.0, 0.0))) / len(selected_world)
            cam_right = rv3d.view_rotation @ Vector((1.0, 0.0, 0.0))
            p0 = view3d_utils.location_3d_to_region_2d(region, rv3d, mean_co)
            p1 = view3d_utils.location_3d_to_region_2d(region, rv3d, mean_co + cam_right)
            if p0 is not None and p1 is not None and (p1 - p0).length > 1e-4:
                return 1.0 / ((p1 - p0).length * max(avg_scale, 1e-4))
        return 0.002

    def _apply_modal(self, context):
        settings = self._settings()
        backups = getattr(self, "_backups", {})
        sel_mode = self._get_bm_select_mode(context)
        objs = self._edit_objects(context)
        for ob in objs:
            mb = backups.get(ob.name)
            if mb is None:
                continue
            me = ob.data
            bm = bmesh.from_edit_mesh(me)
            bm.clear()
            bm.from_mesh(mb)
            bm.select_mode = sel_mode
            bm.select_flush_mode()
            bmesh.update_edit_mesh(me, loop_triangles=True, destructive=True)

        solver.bevel_edit_objects(context, objs, settings)

        for ob in objs:
            bm = bmesh.from_edit_mesh(ob.data)
            bm.select_mode = sel_mode
            bmesh.update_edit_mesh(ob.data, loop_triangles=True, destructive=True)
        if getattr(self, "_saved_select_mode", None):
            context.tool_settings.mesh_select_mode = self._saved_select_mode

    def _cycle_library_profile(self, context, step: int) -> bool:
        bp = getattr(context.scene, "bevelpal", None)
        cat = getattr(bp, "category", "ALL") if bp is not None else "ALL"
        search = getattr(bp, "search", "") if bp is not None else ""
        favs = state.load_favorites() if cat == "FAVORITES" else None
        pool = [
            p for p in profiles.filter_profiles(category=cat, search=search, favorites=favs)
            if edition.is_profile_unlocked(p)
        ]
        if not pool:
            return False
        ids = [p.id for p in pool]
        idx = ids.index(self.profile_id) if self.profile_id in ids else -1
        nxt = pool[(idx + step) % len(pool)]
        self.profile_id = nxt.id
        if bp is not None:
            state._SYNCING_FROM_MODAL = True
            try:
                bp.active_profile = nxt.id
            except Exception:
                pass
            finally:
                state._SYNCING_FROM_MODAL = False
            if getattr(bp, "use_profile_segments", True):
                self.segments = nxt.default_segments
        if context.area is not None:
            context.area.tag_redraw()
        if nxt.points is None and nxt.superellipse is not None:
            self.profile_type = "CUSTOM"
            self.profile_shape = nxt.superellipse
        return True

    def _update_hud(self, context):
        if getattr(self, "_select_mode", False):
            header = (
                "BevelPal [SELECT EDGES]  LMB: Toggle Edge  Alt+LMB: Toggle Loop  "
                "B: Box  |  E: Resume Bevel  Enter: Confirm  Esc: Cancel"
            )
            status = (
                "LMB: Toggle Edge  Alt+LMB: Toggle Loop  B: Box Select  A: All  |  "
                "E: Resume Bevel  Enter: Confirm  Esc: Cancel"
            )
        else:
            if self.profile_id == solver.EDITOR_PROFILE_ID:
                prof_lbl = "Custom Editor"
            else:
                prof = profiles.get_profile(self.profile_id) if self.profile_id else None
                if prof is not None:
                    prof_lbl = prof.name
                elif self.profile_type == "CUSTOM":
                    prof_lbl = f"Custom ({self.profile_shape:.2f})"
                else:
                    prof_lbl = _PROFILE_LABELS.get(self.profile_type, self.profile_type)
            clamp_lbl = _CLAMP_LABELS.get(self.clamp_mode, self.clamp_mode)
            merge_lbl = "On" if self.merge else "Off"
            wear_lbl = wear.WEAR_BY_ID.get(self.wear_mode, ("", "Fresh"))[1]
            wear_seg = f"  Wear: {wear_lbl}" if self.wear_mode != "FRESH" else ""
            header = (
                f"BevelPal  Width: {self.width:.4f}  Segments: {self.segments}  "
                f"Profile: {prof_lbl}{wear_seg}  Clamp: {clamp_lbl}  Merge: {merge_lbl}  |  "
                f"Drag Handle: Width  Scroll: Segments  Ctrl+Scroll: Profile  W: Wear  E: Edges"
            )
            status = (
                "Drag Handle: Width  LMB Outside/Enter: Confirm  RMB/Esc: Cancel  E: Select Edges  "
                "Wheel: Segments  Ctrl+Wheel: Profile  Alt+Wheel: Curve  W: Wear  Shift: Precision  Ctrl: Snap  C: Clamp  M: Merge"
            )
        if context.area is not None:
            context.area.header_text_set(header)
        if context.workspace is not None:
            context.workspace.status_text_set(status)

    @staticmethod
    def _is_in_window_region(context, event) -> bool:
        area = context.area
        if area is None:
            return False
        mx = event.mouse_x
        my = event.mouse_y
        win_region = None
        for r in area.regions:
            if r.width <= 0 or r.height <= 0:
                continue
            if r.type == "WINDOW":
                win_region = r
                continue
            if r.x <= mx < r.x + r.width and r.y <= my < r.y + r.height:
                return False
        if win_region is None:
            return False
        return (
            win_region.x <= mx < win_region.x + win_region.width
            and win_region.y <= my < win_region.y + win_region.height
        )
    def _compute_handle_geometry(self, context):
        selected_world = []
        normals_world = []
        for ob in self._edit_objects(context):
            bm = bmesh.from_edit_mesh(ob.data)
            edges = [e for e in bm.edges if e.select]
            if not edges:
                continue
            mat = ob.matrix_world
            nmat = mat.to_3x3().inverted().transposed()
            for v in {v for e in edges for v in e.verts}:
                selected_world.append(mat @ v.co)
                normals_world.append((nmat @ v.normal).normalized())

        if not selected_world:
            return None, Vector((1.0, 0.0, 0.0))

        anchor = sum(selected_world, Vector((0.0, 0.0, 0.0))) / len(selected_world)
        ndir = sum(normals_world, Vector((0.0, 0.0, 0.0)))
        if ndir.length < 1e-4:
            ndir = Vector((1.0, 0.0, 0.0))
        else:
            ndir.normalize()
        return anchor, ndir

    @staticmethod
    def _clear_hud(context):
        if context.area is not None:
            context.area.header_text_set(None)
        if context.workspace is not None:
            context.workspace.status_text_set(None)

    def invoke(self, context, event):
        if context.mode != "EDIT_MESH":
            self.report({"WARNING"}, "BevelPal: switch to Edit Mode and select edges")
            return {"CANCELLED"}

        objs = self._edit_objects(context)
        has_edges = False
        for ob in objs:
            bm = bmesh.from_edit_mesh(ob.data)
            if any(e.select for e in bm.edges):
                has_edges = True
                break

        if not has_edges:
            self.report({"WARNING"}, "BevelPal: select at least one edge")
            return {"CANCELLED"}

        if self.preset_pending:
            apply_preset(self, self.preset)
            self.preset_pending = False

        if not self._resolve_scene_profile(context, init_segments=True):
            return {"CANCELLED"}
        self.use_scene_profile = False

        if context.area is None or context.area.type != "VIEW_3D":
            return self.execute(context)

        msm = tuple(context.tool_settings.mesh_select_mode)
        if not any(msm):
            msm = (False, True, False)
        self._saved_select_mode = msm

        self.edge_indices_json = ""
        self._backups = {}
        for ob in objs:
            bm = bmesh.from_edit_mesh(ob.data)
            tmp = bm.copy()
            mb = bpy.data.meshes.new(f"BevelPal_backup_{ob.name}")
            tmp.to_mesh(mb)
            tmp.free()
            self._backups[ob.name] = mb

        self._units_per_px = self._compute_units_per_px(context)
        self._select_mode = False
        self._in_viewport = False
        self._dragging_handle = False
        self._hover_handle = False
        self._drag_last_xy = None
        self._handle_anchor, self._handle_dir = self._compute_handle_geometry(context)
        self._editor_sig = _curve_signature(context.scene.tool_settings.custom_bevel_profile_preset)
        self._editor_timer = context.window_manager.event_timer_add(0.15, window=context.window)
        self._draw_handle = None
        try:
            self._draw_handle = bpy.types.SpaceView3D.draw_handler_add(
                handle_overlay.draw_handle,
                (self,),
                "WINDOW",
                "POST_PIXEL",
            )
        except Exception:
            self._draw_handle = None
        self._apply_modal(context)
        self._update_hud(context)
        if context.area is not None:
            context.area.tag_redraw()
        global _ACTIVE_MODAL
        _ACTIVE_MODAL = self
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def hot_swap_profile(self, context, profile_id: str) -> bool:
        """Swap to a new library profile live during an active modal bevel."""
        prof = profiles.get_profile(profile_id)
        if prof is None or not edition.is_profile_unlocked(prof):
            return False
        self.profile_id = prof.id
        bp = getattr(context.scene, "bevelpal", None)
        if bp is not None and getattr(bp, "use_profile_segments", True):
            self.segments = prof.default_segments
        if prof.points is None and prof.superellipse is not None:
            self.profile_type = "CUSTOM"
            self.profile_shape = prof.superellipse
        self._apply_modal(context)
        self._update_hud(context)
        return True

    def _end_modal(self, context):
        global _ACTIVE_MODAL
        if _ACTIVE_MODAL is self:
            _ACTIVE_MODAL = None
        dh = getattr(self, "_draw_handle", None)
        if dh is not None:
            try:
                bpy.types.SpaceView3D.draw_handler_remove(dh, "WINDOW")
            except Exception:
                pass
            self._draw_handle = None
        t = getattr(self, "_editor_timer", None)
        if t is not None:
            try:
                context.window_manager.event_timer_remove(t)
            except Exception:
                pass
            self._editor_timer = None
        self._free_backups()
        self._clear_hud(context)
        if context.area is not None:
            context.area.tag_redraw()

    def modal(self, context, event):
        if getattr(self, "_select_mode", False):
            if event.type == "E" and event.value == "PRESS" and not (event.ctrl or event.alt or event.shift):
                self._sync_backups_from_edit(context)
                self._select_mode = False
                self._units_per_px = self._compute_units_per_px(context)
                self._handle_anchor, self._handle_dir = self._compute_handle_geometry(context)
                self._apply_modal(context)
                self._update_hud(context)
                if context.area is not None:
                    context.area.tag_redraw()
                return {"RUNNING_MODAL"}

            if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS":
                self._sync_backups_from_edit(context)
                self._select_mode = False
                self._apply_modal(context)
                if getattr(self, "_saved_select_mode", None):
                    context.tool_settings.mesh_select_mode = self._saved_select_mode
                self._end_modal(context)
                return {"FINISHED"}

            if event.type == "ESC" and event.value == "PRESS":
                self._restore_backups(context)
                self._end_modal(context)
                return {"CANCELLED"}

            if event.type == "LEFTMOUSE" and event.value == "PRESS":
                region = context.region
                in_region = (
                    region is None
                    or (0 <= event.mouse_region_x <= region.width and 0 <= event.mouse_region_y <= region.height)
                )
                if in_region:
                    try:
                        if event.alt:
                            bpy.ops.mesh.loop_select("INVOKE_DEFAULT", toggle=True)
                        else:
                            bpy.ops.view3d.select(
                                toggle=True,
                                location=(event.mouse_region_x, event.mouse_region_y),
                            )
                    except Exception:
                        pass
                    return {"RUNNING_MODAL"}

            return {"PASS_THROUGH"}

        if event.type in {
            "MIDDLEMOUSE",
            "TRACKPADPAN",
            "TRACKPADZOOM",
            "NDOF_MOTION",
            "NDOF_BUTTON_MENU",
            "NDOF_BUTTON_FIT",
        }:
            return {"PASS_THROUGH"}

        if event.type == "TIMER":
            bp = getattr(context.scene, "bevelpal", None)
            if bp is not None and (
                getattr(bp, "show_profile_editor", False)
                or self.profile_id == solver.EDITOR_PROFILE_ID
            ):
                cp = context.scene.tool_settings.custom_bevel_profile_preset
                sig = _curve_signature(cp)
                if sig != getattr(self, "_editor_sig", None):
                    self._editor_sig = sig
                    self.profile_id = solver.EDITOR_PROFILE_ID
                    self._apply_modal(context)
                    self._update_hud(context)
            return {"PASS_THROUGH"}

        if getattr(self, "_dragging_handle", False):
            if event.type == "MOUSEMOVE":
                mx, my = event.mouse_x, event.mouse_y
                lx, ly = getattr(self, "_drag_last_xy", None) or (mx, my)
                dx = mx - lx
                dy = my - ly
                self._drag_last_xy = (mx, my)
                info = handle_overlay.compute_handle_screen_pos(
                    context,
                    getattr(self, "_handle_anchor", None),
                    getattr(self, "_handle_dir", None),
                    self.width,
                )
                ux, uy = info["dir2d"] if info is not None else (1.0, 0.0)
                proj = dx * ux + dy * uy
                if abs(proj) > 1e-6:
                    scale = 0.1 if event.shift else 1.0
                    raw = getattr(self, "_drag_raw_width", self.width)
                    raw = max(0.0, raw + proj * self._units_per_px * scale)
                    self._drag_raw_width = raw
                    if event.ctrl:
                        snap = 0.01 if event.shift else 0.05
                        new_w = round(raw / snap) * snap
                    else:
                        new_w = raw
                    if abs(new_w - self.width) > 1e-7:
                        self.width = new_w
                        self._apply_modal(context)
                        self._update_hud(context)
                if context.area is not None:
                    context.area.tag_redraw()
                return {"RUNNING_MODAL"}
            if event.type == "LEFTMOUSE" and event.value == "RELEASE":
                self._dragging_handle = False
                self._drag_last_xy = None
                if context.area is not None:
                    context.area.tag_redraw()
                return {"RUNNING_MODAL"}
            if event.type in {"RIGHTMOUSE", "ESC"} and event.value == "PRESS":
                self._restore_backups(context)
                self._end_modal(context)
                return {"CANCELLED"}
            return {"RUNNING_MODAL"}

        if not self._is_in_window_region(context, event):
            if getattr(self, "_hover_handle", False):
                self._hover_handle = False
                if context.area is not None:
                    context.area.tag_redraw()
            self._in_viewport = False
            if event.type == "ESC" and event.value == "PRESS":
                self._restore_backups(context)
                self._end_modal(context)
                return {"CANCELLED"}
            return {"PASS_THROUGH"}

        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if handle_overlay.hit_test(self, context, event.mouse_x, event.mouse_y):
                self._dragging_handle = True
                self._hover_handle = True
                self._drag_last_xy = (event.mouse_x, event.mouse_y)
                self._drag_raw_width = self.width
                self._units_per_px = self._compute_units_per_px(context)
                if context.area is not None:
                    context.area.tag_redraw()
                return {"RUNNING_MODAL"}
            if getattr(self, "_saved_select_mode", None):
                context.tool_settings.mesh_select_mode = self._saved_select_mode
            self._end_modal(context)
            return {"FINISHED"}

        if event.type in {"RET", "NUMPAD_ENTER", "SPACE"} and event.value == "PRESS":
            if getattr(self, "_saved_select_mode", None):
                context.tool_settings.mesh_select_mode = self._saved_select_mode
            self._end_modal(context)
            return {"FINISHED"}

        if event.type in {"RIGHTMOUSE", "ESC"} and event.value == "PRESS":
            self._restore_backups(context)
            self._end_modal(context)
            return {"CANCELLED"}

        changed = False

        if event.type == "MOUSEMOVE":
            self._in_viewport = True
            hovered = handle_overlay.hit_test(self, context, event.mouse_x, event.mouse_y)
            if hovered != getattr(self, "_hover_handle", False):
                self._hover_handle = hovered
                if context.area is not None:
                    context.area.tag_redraw()
            return {"RUNNING_MODAL"}

        elif event.type in {"WHEELUPMOUSE", "NUMPAD_PLUS", "PAGE_UP"} and event.value == "PRESS":
            if event.ctrl:
                if not self._cycle_library_profile(context, 1):
                    idx = _PROFILE_CYCLE.index(self.profile_type) if self.profile_type in _PROFILE_CYCLE else -1
                    self.profile_type = _PROFILE_CYCLE[(idx + 1) % len(_PROFILE_CYCLE)]
            elif event.alt:
                self.profile_id = ""
                if self.profile_type != "CUSTOM":
                    self.profile_shape = solver.PROFILE_VALUES.get(self.profile_type, 0.5)
                    self.profile_type = "CUSTOM"
                step = 0.01 if event.shift else 0.05
                self.profile_shape = max(0.0, min(1.0, round(self.profile_shape + step, 3)))
            else:
                self.segments = min(64, self.segments + 1)
            changed = True

        elif event.type in {"WHEELDOWNMOUSE", "NUMPAD_MINUS", "PAGE_DOWN"} and event.value == "PRESS":
            if event.ctrl:
                if not self._cycle_library_profile(context, -1):
                    idx = _PROFILE_CYCLE.index(self.profile_type) if self.profile_type in _PROFILE_CYCLE else 0
                    self.profile_type = _PROFILE_CYCLE[(idx - 1) % len(_PROFILE_CYCLE)]
            elif event.alt:
                self.profile_id = ""
                if self.profile_type != "CUSTOM":
                    self.profile_shape = solver.PROFILE_VALUES.get(self.profile_type, 0.5)
                    self.profile_type = "CUSTOM"
                step = 0.01 if event.shift else 0.05
                self.profile_shape = max(0.0, min(1.0, round(self.profile_shape - step, 3)))
            else:
                self.segments = max(1, self.segments - 1)
            changed = True

        elif event.type == "C" and event.value == "PRESS":
            idx = _CLAMP_CYCLE.index(self.clamp_mode) if self.clamp_mode in _CLAMP_CYCLE else -1
            self.clamp_mode = _CLAMP_CYCLE[(idx + 1) % len(_CLAMP_CYCLE)]
            changed = True

        elif event.type == "E" and event.value == "PRESS" and not (event.ctrl or event.alt or event.shift):
            self._select_mode = True
            self._restore_backups(context)
            self._update_hud(context)
            return {"RUNNING_MODAL"}

        elif event.type == "M" and event.value == "PRESS":
            self.merge = not self.merge
            changed = True

        elif event.type == "W" and event.value == "PRESS" and not (event.ctrl or event.alt or event.shift):
            unlocked = [wid for wid, _n, _d, _p in wear.WEAR_MODES if wear.is_wear_unlocked(wid)]
            if unlocked:
                idx = unlocked.index(self.wear_mode) if self.wear_mode in unlocked else -1
                self.wear_mode = unlocked[(idx + 1) % len(unlocked)]
                bp = getattr(context.scene, "bevelpal", None)
                if bp is not None:
                    state._SYNCING_FROM_MODAL = True
                    try:
                        bp.wear_mode = self.wear_mode
                    except Exception:
                        pass
                    finally:
                        state._SYNCING_FROM_MODAL = False
                if context.area is not None:
                    context.area.tag_redraw()
                changed = True

        if changed:
            self._apply_modal(context)
            self._update_hud(context)

        return {"RUNNING_MODAL"}

    def cancel(self, context):
        self._end_modal(context)


class BEVELPAL_OT_apply_modifier(bpy.types.Operator):
    """Apply the active BevelPal profile to a non-destructive Bevel Modifier"""

    bl_idname = "object.bevelpal_apply_modifier"
    bl_label = "Apply Profile to Bevel Modifier"
    bl_options = {"REGISTER", "UNDO"}

    profile_id: StringProperty(default="", options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        objs = [ob for ob in (context.selected_objects or []) if ob.type == "MESH"]
        if not objs and context.active_object and context.active_object.type == "MESH":
            objs = [context.active_object]
        return bool(objs)

    def execute(self, context):
        bp = getattr(context.scene, "bevelpal", None)
        pid = self.profile_id or (getattr(bp, "active_profile", "NONE") if bp is not None else "NONE")
        prof = profiles.get_profile(pid)
        if prof is None:
            self.report({"WARNING"}, "BevelPal: select a profile first")
            return {"CANCELLED"}
        if not edition.is_profile_unlocked(prof):
            self.report(
                {"WARNING"},
                f"BevelPal Pro required for '{prof.name}'. Upgrade to unlock all {len(profiles.PROFILES)} profiles.",
            )
            return {"CANCELLED"}

        objs = [ob for ob in (context.selected_objects or []) if ob.type == "MESH"]
        if not objs and context.active_object and context.active_object.type == "MESH":
            objs = [context.active_object]

        width = getattr(bp, "bevel_width", prof.default_width) if bp is not None else prof.default_width
        angle = getattr(bp, "modifier_angle_limit", 0.523599) if bp is not None else 0.523599
        segs = prof.default_segments

        for ob in objs:
            solver.apply_profile_to_modifier(ob, prof, width=width, segments=segs, angle_limit=angle)

        self.report({"INFO"}, f"BevelPal: applied '{prof.name}' modifier to {len(objs)} object(s)")
        return {"FINISHED"}


class BEVELPAL_OT_toggle_favorite(bpy.types.Operator):
    """Star or unstar the active BevelPal profile"""

    bl_idname = "bevelpal.toggle_favorite"
    bl_label = "Toggle Favorite Profile"

    profile_id: StringProperty(default="", options={"SKIP_SAVE"})

    def execute(self, context):
        bp = getattr(context.scene, "bevelpal", None)
        pid = self.profile_id or (getattr(bp, "active_profile", "NONE") if bp is not None else "NONE")
        if not pid or pid == "NONE":
            return {"CANCELLED"}
        state.toggle_favorite(pid)
        if context.area is not None:
            context.area.tag_redraw()
        return {"FINISHED"}


class BEVELPAL_OT_load_to_editor(bpy.types.Operator):
    """Load the active library profile into the Custom Profile Editor"""

    bl_idname = "bevelpal.load_to_editor"
    bl_label = "Load Active Profile"

    profile_id: StringProperty(default="", options={"SKIP_SAVE"})

    def execute(self, context):
        bp = getattr(context.scene, "bevelpal", None)
        pid = self.profile_id or (getattr(bp, "active_profile", "NONE") if bp is not None else "NONE")
        prof = profiles.get_profile(pid)
        if prof is None:
            self.report({"WARNING"}, "BevelPal: select a profile to load")
            return {"CANCELLED"}
        cp = context.scene.tool_settings.custom_bevel_profile_preset
        profiles.apply_profile_to_curve(cp, prof)
        if bp is not None:
            bp.editor_name = prof.name if prof.category == "USER" else f"{prof.name} Copy"
            bp.editor_segments = prof.default_segments
            bp.show_profile_editor = True
        if context.area is not None:
            context.area.tag_redraw()
        self.report({"INFO"}, f"BevelPal: loaded '{prof.name}' into editor")
        return {"FINISHED"}


class BEVELPAL_OT_save_user_profile(bpy.types.Operator):
    """Save the Custom Profile Editor curve as a reusable User preset"""

    bl_idname = "bevelpal.save_user_profile"
    bl_label = "Save Preset"

    def execute(self, context):
        if not edition.is_pro():
            self.report({"WARNING"}, "BevelPal Pro required to save custom profiles.")
            return {"CANCELLED"}
        bp = getattr(context.scene, "bevelpal", None)
        name = getattr(bp, "editor_name", "My Custom Profile") if bp is not None else "My Custom Profile"
        segs = getattr(bp, "editor_segments", 8) if bp is not None else 8
        width = getattr(bp, "bevel_width", 0.05) if bp is not None else 0.05
        cp = context.scene.tool_settings.custom_bevel_profile_preset
        prof = user_profiles.save_user_profile(name, cp, default_segments=segs, default_width=width)
        if bp is not None:
            bp.category = "USER"
            try:
                bp.active_profile = prof.id
            except Exception:
                pass
        if context.area is not None:
            context.area.tag_redraw()
        self.report({"INFO"}, f"BevelPal: saved preset '{prof.name}' ({prof.code})")
        return {"FINISHED"}


class BEVELPAL_OT_delete_user_profile(bpy.types.Operator):
    """Delete the selected User preset"""

    bl_idname = "bevelpal.delete_user_profile"
    bl_label = "Delete Preset"

    profile_id: StringProperty(default="", options={"SKIP_SAVE"})

    def execute(self, context):
        bp = getattr(context.scene, "bevelpal", None)
        pid = self.profile_id or (getattr(bp, "active_profile", "NONE") if bp is not None else "NONE")
        prof = profiles.get_profile(pid)
        if prof is None or prof.category != "USER":
            self.report({"WARNING"}, "BevelPal: only User presets can be deleted")
            return {"CANCELLED"}
        if user_profiles.delete_user_profile(prof.id):
            if context.area is not None:
                context.area.tag_redraw()
            self.report({"INFO"}, f"BevelPal: deleted preset '{prof.name}'")
            return {"FINISHED"}
        return {"CANCELLED"}


class BEVELPAL_OT_use_editor_curve(bpy.types.Operator):
    """Apply the live Custom Profile Editor curve immediately without saving"""

    bl_idname = "bevelpal.use_editor_curve"
    bl_label = "Preview Live"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if not edition.is_pro():
            self.report({"WARNING"}, "BevelPal Pro required for Custom Profile Editor.")
            return {"CANCELLED"}

        bp = getattr(context.scene, "bevelpal", None)
        cp = context.scene.tool_settings.custom_bevel_profile_preset
        segs = getattr(bp, "editor_segments", 8) if bp is not None else 8

        if context.mode == "EDIT_MESH":
            if _ACTIVE_MODAL is not None:
                _ACTIVE_MODAL.profile_id = solver.EDITOR_PROFILE_ID
                _ACTIVE_MODAL.segments = segs
                _ACTIVE_MODAL._editor_sig = _curve_signature(cp)
                _ACTIVE_MODAL._apply_modal(context)
                _ACTIVE_MODAL._update_hud(context)
                return {"FINISHED"}

            wm = context.window_manager
            prev_width = None
            if wm is not None and wm.operators and getattr(wm.operators[-1], "bl_idname", "") == "MESH_OT_bevelpal":
                prev_width = float(getattr(wm.operators[-1], "width", 0.05))
                try:
                    bpy.ops.ed.undo()
                except Exception:
                    pass

            width = prev_width if prev_width is not None else (
                getattr(bp, "bevel_width", 0.05) if bp is not None else 0.05
            )
            ov = _find_view3d_override()
            if ov is not None:
                with context.temp_override(**ov):
                    bpy.ops.mesh.bevelpal(
                        "INVOKE_DEFAULT",
                        True,
                        use_scene_profile=True,
                        profile_id=solver.EDITOR_PROFILE_ID,
                        segments=segs,
                        width=width,
                    )
            else:
                bpy.ops.mesh.bevelpal(
                    "EXEC_DEFAULT",
                    True,
                    profile_id=solver.EDITOR_PROFILE_ID,
                    segments=segs,
                    width=width,
                )
            return {"FINISHED"}

        objs = [ob for ob in (context.selected_objects or []) if ob.type == "MESH"]
        if not objs and context.active_object and context.active_object.type == "MESH":
            objs = [context.active_object]
        if not objs:
            self.report({"WARNING"}, "BevelPal: select a mesh object")
            return {"CANCELLED"}

        width = getattr(bp, "bevel_width", 0.05) if bp is not None else 0.05
        angle = getattr(bp, "modifier_angle_limit", 0.523599) if bp is not None else 0.523599
        for ob in objs:
            solver.apply_editor_curve_to_modifier(ob, cp, width=width, segments=segs, angle_limit=angle)
        self.report({"INFO"}, f"BevelPal: applied live editor curve to {len(objs)} object(s)")
        return {"FINISHED"}


class BEVELPAL_OT_check_updates(bpy.types.Operator):
    """Check GitHub Releases for a newer version of BevelPal"""

    bl_idname = "bevelpal.check_updates"
    bl_label = "Check Updates"

    def execute(self, context):
        updater.check_for_updates_async(force=True)
        if context.area is not None:
            context.area.tag_redraw()
        self.report({"INFO"}, "Checking GitHub Releases for BevelPal updates...")
        return {"FINISHED"}


def swap_active_modal_profile(context, profile_id: str) -> bool:
    """If BevelPal modal is currently running, hot-swap it to profile_id."""
    if _ACTIVE_MODAL is None:
        return False
    try:
        return _ACTIVE_MODAL.hot_swap_profile(context, profile_id)
    except Exception:
        return False


def sync_active_modal_wear() -> bool:
    """Sync scene Edge Wear settings into an active modal bevel and re-apply live."""
    if _ACTIVE_MODAL is None:
        return False
    ov = _find_view3d_override()
    if ov is None:
        return False
    try:
        with bpy.context.temp_override(**ov):
            bp = getattr(bpy.context.scene, "bevelpal", None)
            if bp is None:
                return False
            sc_wear = getattr(bp, "wear_mode", "FRESH")
            _ACTIVE_MODAL.wear_mode = sc_wear if wear.is_wear_unlocked(sc_wear) else "FRESH"
            _ACTIVE_MODAL.wear_strength = getattr(bp, "wear_strength", 1.0)
            _ACTIVE_MODAL.wear_scale = getattr(bp, "wear_scale", 1.0)
            _ACTIVE_MODAL.wear_seed = getattr(bp, "wear_seed", 0)
            _ACTIVE_MODAL._apply_modal(bpy.context)
            _ACTIVE_MODAL._update_hud(bpy.context)
        return True
    except Exception:
        return False


def _find_view3d_override():
    wm = getattr(bpy.context, "window_manager", None)
    if wm is None:
        return None
    for win in wm.windows:
        scr = getattr(win, "screen", None)
        if scr is None:
            continue
        for area in scr.areas:
            if area.type != "VIEW_3D":
                continue
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is not None:
                return {"window": win, "area": area, "region": region}
    return None


def trigger_profile_preview(profile_id: str) -> None:
    """Auto-activate interactive bevel (undoing any immediately preceding BevelPal bevel) or update modifier."""
    prof = profiles.get_profile(profile_id)
    if prof is None or not edition.is_profile_unlocked(prof):
        return

    ov = _find_view3d_override()
    if ov is None:
        return

    if _ACTIVE_MODAL is not None:
        with bpy.context.temp_override(**ov):
            if swap_active_modal_profile(bpy.context, profile_id):
                return

    with bpy.context.temp_override(**ov):
        mode = bpy.context.mode
        if mode == "EDIT_MESH":
            wm = bpy.context.window_manager
            prev_width = None
            if wm is not None and wm.operators:
                last_op = wm.operators[-1]
                if getattr(last_op, "bl_idname", "") == "MESH_OT_bevelpal":
                    prev_width = float(getattr(last_op, "width", prof.default_width))
                    try:
                        bpy.ops.ed.undo()
                    except Exception:
                        pass

            objs = BEVELPAL_OT_bevel._edit_objects(bpy.context)
            has_edges = False
            for ob in objs:
                bm = bmesh.from_edit_mesh(ob.data)
                if any(e.select for e in bm.edges):
                    has_edges = True
                    break
            if not has_edges:
                return

            width = prev_width if prev_width is not None else prof.default_width
            try:
                bpy.ops.mesh.bevelpal(
                    "INVOKE_DEFAULT",
                    True,
                    use_scene_profile=True,
                    profile_id=prof.id,
                    width=width,
                )
            except Exception:
                pass
        elif mode == "OBJECT":
            bp = getattr(bpy.context.scene, "bevelpal", None)
            objs = [ob for ob in (bpy.context.selected_objects or []) if ob.type == "MESH"]
            if not objs and bpy.context.active_object and bpy.context.active_object.type == "MESH":
                objs = [bpy.context.active_object]
            width = getattr(bp, "bevel_width", prof.default_width) if bp is not None else prof.default_width
            angle = getattr(bp, "modifier_angle_limit", 0.523599) if bp is not None else 0.523599
            for ob in objs:
                if any(m.type == "BEVEL" and m.name == "BevelPal" for m in ob.modifiers):
                    solver.apply_profile_to_modifier(
                        ob,
                        prof,
                        width=width,
                        segments=prof.default_segments,
                        angle_limit=angle,
                    )
