"""Semantic Bevel Profile Library (108 profiles across 9 categories)."""

from dataclasses import dataclass
import math
from typing import Iterable, Optional


CATEGORIES = (
    ("BASIC", "Basic", "Core chamfers, rounds, and standard edge breaks"),
    ("MECHANICAL", "Mechanical", "Machined steps, recesses, and panel seams"),
    ("MANUFACTURING", "Manufacturing", "CNC, milling, molding, and metalforming edges"),
    ("ELECTRONICS", "Consumer Electronics", "Squircles, device frames, and sleek housings"),
    ("AUTOMOTIVE", "Automotive", "Body panels, fenders, trim, and seals"),
    ("ARCHITECTURAL", "Architectural", "Classical stone, wood, and trim moldings"),
    ("INTERIOR", "Interior Design", "Modern millwork, shadow gaps, countertops, and fluted trim"),
    ("SCIFI", "Sci-Fi", "Mecha armor, hull plating, and hard-surface tech"),
    ("STYLIZED", "Stylized", "Soft animation, clay, toon, and toy bevels"),
)


@dataclass(frozen=True)
class ProfileDef:
    id: str
    code: str
    name: str
    category: str
    pro: bool
    tags: tuple[str, ...]
    default_segments: int = 4
    default_width: float = 0.05
    superellipse: Optional[float] = None
    points: Optional[tuple[tuple[float, float, str], ...]] = None
    endpoint_handle: str = "VECTOR"
    sample_straight_edges: bool = True


def _p(
    pid: str,
    code: str,
    name: str,
    category: str,
    tags: Iterable[str],
    *,
    pro: bool = False,
    segs: int = 4,
    width: float = 0.05,
    superellipse: Optional[float] = None,
    points: Optional[tuple[tuple[float, float, str], ...]] = None,
    endpoint_handle: str = "VECTOR",
    straight: bool = True,
) -> ProfileDef:
    return ProfileDef(
        id=pid,
        code=code,
        name=name,
        category=category,
        pro=pro,
        tags=tuple(tags),
        default_segments=segs,
        default_width=width,
        superellipse=superellipse,
        points=points,
        endpoint_handle=endpoint_handle,
        sample_straight_edges=straight,
    )


PROFILES: tuple[ProfileDef, ...] = (
    # =========================================================================
    # 1. BASIC (12 profiles, Free)
    # =========================================================================
    _p("sb001_sharp", "SB001", "Sharp", "BASIC", ("sharp", "hard_surface", "low_poly", "90deg"),
       pro=False, segs=2, width=0.04, superellipse=1.0),
    _p("sb002_chamfer_30", "SB002", "Chamfer 30°", "BASIC", ("chamfer", "30", "asymmetric", "angle"),
       pro=False, segs=2, width=0.05, points=((0.64, 0.64, "VECTOR"),), straight=True),
    _p("sb003_chamfer_45", "SB003", "Chamfer 45°", "BASIC", ("chamfer", "45", "flat", "standard"),
       pro=False, segs=1, width=0.05, superellipse=0.25),
    _p("sb004_chamfer_60", "SB004", "Chamfer 60°", "BASIC", ("chamfer", "60", "steep", "asymmetric"),
       pro=False, segs=2, width=0.05, points=((0.36, 0.36, "VECTOR"),), straight=True),
    _p("sb005_micro_chamfer", "SB005", "Micro Chamfer", "BASIC", ("micro", "tiny", "edge_break", "highlight"),
       pro=False, segs=1, width=0.012, superellipse=0.25),
    _p("sb006_round", "SB006", "Round", "BASIC", ("round", "smooth", "standard"),
       pro=False, segs=4, width=0.05, superellipse=0.5),
    _p("sb007_large_round", "SB007", "Large Round", "BASIC", ("round", "wide", "soft", "fillet"),
       pro=False, segs=8, width=0.10, superellipse=0.55),
    _p("sb008_quarter_circle", "SB008", "Quarter Circle", "BASIC", ("quarter", "arc", "circular"),
       pro=False, segs=6, width=0.06, superellipse=0.501),
    _p("sb009_half_round", "SB009", "Half Round", "BASIC", ("half", "bulge", "convex", "arch"),
       pro=False, segs=8, width=0.06, points=((0.76, 0.56, "AUTO"), (0.56, 0.76, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb070_concave_quarter", "SB070", "Concave Quarter", "BASIC", ("concave", "inward", "scoop", "quarter"),
       pro=False, segs=6, width=0.05, superellipse=0.14),
    _p("sb071_double_round", "SB071", "Double Round", "BASIC", ("double", "round", "twin", "bead"),
       pro=False, segs=8, width=0.06, points=((0.84, 0.24, "AUTO"), (0.58, 0.44, "VECTOR"), (0.44, 0.58, "VECTOR"), (0.24, 0.84, "AUTO")),
       straight=False),
    _p("sb072_stepped_corner", "SB072", "Stepped Corner", "BASIC", ("step", "corner", "notch", "ledge"),
       pro=False, segs=4, width=0.05, points=((0.60, 0.0, "VECTOR"), (0.60, 0.60, "VECTOR"), (0.0, 0.60, "VECTOR"))),

    # =========================================================================
    # 2. MECHANICAL (8 profiles)
    # =========================================================================
    _p("sb010_double_chamfer", "SB010", "Double Chamfer", "MECHANICAL", ("double", "chamfer", "mechanical", "facet"),
       segs=4, points=((0.72, 0.52, "VECTOR"), (0.52, 0.72, "VECTOR"))),
    _p("sb011_triple_chamfer", "SB011", "Triple Chamfer", "MECHANICAL", ("triple", "chamfer", "three", "facet"),
       segs=6, points=((0.82, 0.42, "VECTOR"), (0.58, 0.58, "VECTOR"), (0.42, 0.82, "VECTOR"))),
    _p("sb012_step_chamfer", "SB012", "Step Chamfer", "MECHANICAL", ("step", "chamfer", "ledge", "machined"),
       segs=5, points=((0.74, 0.02, "VECTOR"), (0.74, 0.36, "VECTOR"), (0.36, 0.74, "VECTOR"), (0.02, 0.74, "VECTOR"))),
    _p("sb013_offset_step", "SB013", "Offset Step", "MECHANICAL", ("offset", "step", "notch", "mechanical"),
       segs=6, points=((0.7, 0.0, "VECTOR"), (0.7, 0.42, "VECTOR"), (0.42, 0.42, "VECTOR"), (0.42, 0.7, "VECTOR"), (0.0, 0.7, "VECTOR"))),
    _p("sb014_mech_edge", "SB014", "Mech Edge", "MECHANICAL", ("mech", "lip", "housing", "hard_surface"),
       segs=5, points=((0.82, 0.18, "VECTOR"), (0.56, 0.24, "VECTOR"), (0.24, 0.56, "VECTOR"), (0.18, 0.82, "VECTOR"))),
    _p("sb015_panel_cut", "SB015", "Panel Cut", "MECHANICAL", ("panel", "cut", "seam", "groove"),
       segs=5, points=((0.70, 0.0, "VECTOR"), (0.45, 0.45, "VECTOR"), (0.0, 0.70, "VECTOR"))),
    _p("sb016_recess_lip", "SB016", "Recess Lip", "MECHANICAL", ("recess", "lip", "flange", "inset"),
       segs=6, points=((0.8, 0.2, "VECTOR"), (0.54, 0.22, "VECTOR"), (0.22, 0.54, "VECTOR"), (0.2, 0.8, "VECTOR"))),
    _p("sb017_industrial_edge", "SB017", "Industrial Edge", "MECHANICAL", ("industrial", "heavy", "chamfer", "round"),
       segs=6, points=((0.78, 0.3, "VECTOR"), (0.54, 0.54, "AUTO"), (0.3, 0.78, "VECTOR"))),
    _p("sb073_dovetail_lip", "SB073", "Dovetail Lip", "MECHANICAL", ("dovetail", "lip", "interlock", "machined"),
       segs=6, points=((0.8, 0.0, "VECTOR"), (0.64, 0.4, "VECTOR"), (0.4, 0.4, "VECTOR"), (0.4, 0.64, "VECTOR"), (0.0, 0.8, "VECTOR"))),
    _p("sb074_t_slot_edge", "SB074", "T-Slot Edge", "MECHANICAL", ("t_slot", "extrusion", "rail", "groove"),
       segs=7, points=((0.76, 0.0, "VECTOR"), (0.76, 0.32, "VECTOR"), (0.52, 0.32, "VECTOR"), (0.32, 0.52, "VECTOR"), (0.32, 0.76, "VECTOR"), (0.0, 0.76, "VECTOR"))),
    _p("sb075_knurled_step", "SB075", "Knurled Step", "MECHANICAL", ("knurled", "grip", "ridge", "serrated"),
       segs=8, points=((0.84, 0.16, "VECTOR"), (0.72, 0.28, "VECTOR"), (0.6, 0.2, "VECTOR"), (0.48, 0.48, "VECTOR"), (0.2, 0.6, "VECTOR"), (0.28, 0.72, "VECTOR"), (0.16, 0.84, "VECTOR"))),
    _p("sb076_bearing_seat", "SB076", "Bearing Seat", "MECHANICAL", ("bearing", "seat", "shoulder", "fillet"),
       segs=7, points=((0.82, 0.0, "VECTOR"), (0.82, 0.36, "AUTO"), (0.54, 0.54, "AUTO"), (0.36, 0.82, "AUTO"), (0.0, 0.82, "VECTOR")),
       straight=False),

    # =========================================================================
    # 3. MANUFACTURING (9 profiles)
    # =========================================================================
    _p("sb018_cnc_radius", "SB018", "CNC Radius", "MANUFACTURING", ("cnc", "machined", "milled", "radius"),
       segs=6, points=((0.85, 0.0, "VECTOR"), (0.65, 0.45, "AUTO"), (0.45, 0.65, "AUTO"), (0.0, 0.85, "VECTOR")),
       straight=False),
    _p("sb019_endmill_radius", "SB019", "Endmill Radius", "MANUFACTURING", ("endmill", "cnc", "pocket", "concave"),
       segs=6, points=((0.78, 0.0, "VECTOR"), (0.50, 0.28, "AUTO"), (0.28, 0.50, "AUTO"), (0.0, 0.78, "VECTOR")),
       straight=False),
    _p("sb020_tool_relief", "SB020", "Tool Relief", "MANUFACTURING", ("tool", "relief", "undercut", "cnc"),
       segs=7, points=((0.82, 0.0, "VECTOR"), (0.62, 0.24, "VECTOR"), (0.42, 0.42, "AUTO"), (0.24, 0.62, "VECTOR"), (0.0, 0.82, "VECTOR"))),
    _p("sb021_injection_mold", "SB021", "Injection Mold", "MANUFACTURING", ("injection", "mold", "plastic", "draft"),
       segs=6, points=((0.88, 0.06, "VECTOR"), (0.7, 0.54, "AUTO"), (0.54, 0.7, "AUTO"), (0.06, 0.88, "VECTOR")),
       straight=False),
    _p("sb022_mold_draft", "SB022", "Mold Draft", "MANUFACTURING", ("mold", "draft", "taper", "cast"),
       segs=5, points=((0.86, 0.1, "VECTOR"), (0.58, 0.58, "AUTO"), (0.1, 0.86, "VECTOR"))),
    _p("sb023_cast_metal", "SB023", "Cast Metal", "MANUFACTURING", ("cast", "metal", "foundry", "organic"),
       segs=6, points=((0.82, 0.14, "AUTO"), (0.58, 0.46, "AUTO"), (0.46, 0.58, "AUTO"), (0.14, 0.82, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb024_forged_steel", "SB024", "Forged Steel", "MANUFACTURING", ("forged", "steel", "hammered", "heavy"),
       segs=6, points=((0.82, 0.26, "AUTO"), (0.62, 0.52, "AUTO"), (0.52, 0.62, "AUTO"), (0.26, 0.82, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb025_sheet_metal", "SB025", "Sheet Metal", "MANUFACTURING", ("sheet", "metal", "bend", "stamped"),
       segs=6, width=0.04, points=((0.92, 0.0, "VECTOR"), (0.72, 0.58, "AUTO"), (0.58, 0.72, "AUTO"), (0.0, 0.92, "VECTOR")),
       straight=False),
    _p("sb026_rolled_steel", "SB026", "Rolled Steel", "MANUFACTURING", ("rolled", "steel", "beam", "structural"),
       segs=7, points=((0.88, 0.12, "AUTO"), (0.68, 0.6, "AUTO"), (0.6, 0.68, "AUTO"), (0.12, 0.88, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb077_extruded_aluminum", "SB077", "Extruded Aluminum", "MANUFACTURING", ("extruded", "aluminum", "profile", "rib"),
       segs=7, points=((0.88, 0.0, "VECTOR"), (0.84, 0.42, "AUTO"), (0.6, 0.6, "VECTOR"), (0.42, 0.84, "AUTO"), (0.0, 0.88, "VECTOR"))),
    _p("sb078_die_cast_draft", "SB078", "Die-Cast Draft", "MANUFACTURING", ("die_cast", "draft", "alloy", "housing"),
       segs=6, points=((0.84, 0.08, "VECTOR"), (0.66, 0.52, "AUTO"), (0.52, 0.66, "AUTO"), (0.08, 0.84, "VECTOR")),
       straight=False),
    _p("sb079_laser_cut_kerf", "SB079", "Laser Cut Kerf", "MANUFACTURING", ("laser", "cut", "kerf", "plate"),
       segs=5, width=0.03, points=((0.88, 0.08, "VECTOR"), (0.72, 0.56, "VECTOR"), (0.56, 0.72, "VECTOR"), (0.08, 0.88, "VECTOR"))),

    # =========================================================================
    # 4. CONSUMER ELECTRONICS (7 profiles, store-safe names + brand tags)
    # =========================================================================
    _p("sb027_aero_squircle", "SB027", "Aero Squircle", "ELECTRONICS",
       ("apple", "iphone", "ipad", "mac", "squircle", "g2", "smooth", "device"),
       segs=8, width=0.06, superellipse=0.68),
    _p("sb028_neo_squircle", "SB028", "Neo Squircle", "ELECTRONICS",
       ("samsung", "galaxy", "squircle", "superellipse", "device"),
       segs=8, width=0.06, superellipse=0.62),
    _p("sb029_phone_frame", "SB029", "Phone Frame", "ELECTRONICS", ("phone", "frame", "bezel", "chassis", "aluminum"),
       segs=7, width=0.04, points=((0.88, 0.0, "VECTOR"), (0.76, 0.44, "AUTO"), (0.44, 0.76, "AUTO"), (0.0, 0.88, "VECTOR")),
       straight=False),
    _p("sb030_tablet_edge", "SB030", "Tablet Edge", "ELECTRONICS", ("tablet", "ipad", "flat", "chamfer", "slim"),
       segs=6, width=0.04, points=((0.86, 0.0, "VECTOR"), (0.68, 0.54, "VECTOR"), (0.54, 0.68, "VECTOR"), (0.0, 0.86, "VECTOR"))),
    _p("sb031_keyboard_edge", "SB031", "Keyboard Edge", "ELECTRONICS", ("keyboard", "keycap", "laptop", "deck"),
       segs=5, width=0.03, points=((0.84, 0.14, "VECTOR"), (0.54, 0.54, "VECTOR"), (0.14, 0.84, "VECTOR"))),
    _p("sb032_mouse_shell", "SB032", "Mouse Shell", "ELECTRONICS", ("mouse", "ergonomic", "shell", "plastic"),
       segs=8, width=0.07, points=((0.84, 0.34, "AUTO"), (0.66, 0.66, "AUTO"), (0.34, 0.84, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb033_speaker_frame", "SB033", "Speaker Frame", "ELECTRONICS", ("speaker", "grill", "audio", "lip"),
       segs=6, width=0.04, points=((0.8, 0.18, "VECTOR"), (0.58, 0.4, "AUTO"), (0.4, 0.58, "AUTO"), (0.18, 0.8, "VECTOR"))),
    _p("sb080_laptop_deck", "SB080", "Laptop Deck", "ELECTRONICS", ("laptop", "macbook", "unibody", "palmrest", "chamfer"),
       segs=6, width=0.035, points=((0.9, 0.0, "VECTOR"), (0.74, 0.48, "VECTOR"), (0.48, 0.74, "VECTOR"), (0.0, 0.9, "VECTOR"))),
    _p("sb081_watch_bezel", "SB081", "Watch Bezel", "ELECTRONICS", ("watch", "smartwatch", "bezel", "glass", "curved"),
       segs=8, width=0.05, points=((0.88, 0.16, "AUTO"), (0.72, 0.62, "AUTO"), (0.62, 0.72, "AUTO"), (0.16, 0.88, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb082_camera_bump", "SB082", "Camera Bump", "ELECTRONICS", ("camera", "bump", "plateau", "phone", "lens"),
       segs=7, width=0.04, points=((0.84, 0.0, "VECTOR"), (0.8, 0.42, "AUTO"), (0.42, 0.8, "AUTO"), (0.0, 0.84, "VECTOR")),
       straight=False),
    _p("sb083_game_controller", "SB083", "Game Controller", "ELECTRONICS", ("controller", "gamepad", "grip", "ergonomic"),
       segs=8, width=0.07, points=((0.84, 0.3, "AUTO"), (0.64, 0.64, "AUTO"), (0.3, 0.84, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb084_vr_visor", "SB084", "VR Visor", "ELECTRONICS", ("vr", "headset", "visor", "sleek", "housing"),
       segs=7, width=0.05, points=((0.88, 0.12, "VECTOR"), (0.7, 0.58, "AUTO"), (0.58, 0.7, "AUTO"), (0.12, 0.88, "VECTOR")),
       straight=False),

    # =========================================================================
    # 5. AUTOMOTIVE (6 profiles)
    # =========================================================================
    _p("sb034_fender", "SB034", "Fender", "AUTOMOTIVE", ("fender", "flare", "wheel", "arch", "car"),
       segs=8, width=0.07, points=((0.86, 0.22, "AUTO"), (0.66, 0.6, "AUTO"), (0.6, 0.66, "AUTO"), (0.22, 0.86, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb035_hood_fold", "SB035", "Hood Fold", "AUTOMOTIVE", ("hood", "crease", "fold", "line", "car"),
       segs=6, width=0.05, points=((0.76, 0.36, "VECTOR"), (0.56, 0.56, "AUTO"), (0.36, 0.76, "VECTOR"))),
    _p("sb036_car_body", "SB036", "Car Body", "AUTOMOTIVE", ("car", "body", "class_a", "smooth", "panel"),
       segs=8, width=0.08, superellipse=0.64),
    _p("sb037_door_panel", "SB037", "Door Panel", "AUTOMOTIVE", ("door", "gap", "shutline", "panel"),
       segs=6, width=0.04, points=((0.76, 0.0, "VECTOR"), (0.76, 0.32, "VECTOR"), (0.54, 0.54, "AUTO"), (0.32, 0.76, "VECTOR"), (0.0, 0.76, "VECTOR"))),
    _p("sb038_trim_piece", "SB038", "Trim Piece", "AUTOMOTIVE", ("trim", "molding", "bumper", "accent"),
       segs=6, width=0.04, points=((0.82, 0.16, "VECTOR"), (0.62, 0.46, "VECTOR"), (0.46, 0.62, "VECTOR"), (0.16, 0.82, "VECTOR"))),
    _p("sb039_rubber_seal", "SB039", "Rubber Seal", "AUTOMOTIVE", ("rubber", "seal", "gasket", "weatherstrip"),
       segs=8, width=0.035, points=((0.82, 0.42, "AUTO"), (0.74, 0.66, "AUTO"), (0.66, 0.74, "AUTO"), (0.42, 0.82, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb085_aero_splitter", "SB085", "Aero Splitter", "AUTOMOTIVE", ("aero", "splitter", "lip", "carbon", "race"),
       segs=6, width=0.05, points=((0.86, 0.0, "VECTOR"), (0.86, 0.28, "VECTOR"), (0.52, 0.52, "VECTOR"), (0.28, 0.86, "VECTOR"), (0.0, 0.86, "VECTOR"))),
    _p("sb086_diffuser_fin", "SB086", "Diffuser Fin", "AUTOMOTIVE", ("diffuser", "fin", "strake", "aero", "rear"),
       segs=6, width=0.04, points=((0.76, 0.0, "VECTOR"), (0.76, 0.44, "VECTOR"), (0.44, 0.76, "VECTOR"), (0.0, 0.76, "VECTOR"))),
    _p("sb087_headlight_bezel", "SB087", "Headlight Bezel", "AUTOMOTIVE", ("headlight", "bezel", "housing", "recess"),
       segs=7, width=0.05, points=((0.84, 0.12, "VECTOR"), (0.62, 0.36, "AUTO"), (0.36, 0.62, "AUTO"), (0.12, 0.84, "VECTOR"))),
    _p("sb088_grille_louver", "SB088", "Grille Louver", "AUTOMOTIVE", ("grille", "louver", "vent", "slat"),
       segs=6, width=0.04, points=((0.82, 0.14, "VECTOR"), (0.6, 0.4, "VECTOR"), (0.4, 0.6, "VECTOR"), (0.14, 0.82, "VECTOR"))),
    _p("sb089_rocker_panel", "SB089", "Rocker Panel", "AUTOMOTIVE", ("rocker", "skirt", "side", "sill"),
       segs=7, width=0.06, points=((0.86, 0.18, "AUTO"), (0.66, 0.56, "VECTOR"), (0.56, 0.66, "VECTOR"), (0.18, 0.86, "AUTO")),
       straight=False),
    _p("sb090_mirror_cap", "SB090", "Mirror Cap", "AUTOMOTIVE", ("mirror", "cap", "aerodynamic", "shell"),
       segs=8, width=0.06, points=((0.88, 0.24, "AUTO"), (0.7, 0.66, "AUTO"), (0.66, 0.7, "AUTO"), (0.24, 0.88, "AUTO")),
       endpoint_handle="AUTO", straight=False),

    # =========================================================================
    # 6. ARCHITECTURAL (9 profiles)
    # =========================================================================
    _p("sb040_bullnose", "SB040", "Bullnose", "ARCHITECTURAL", ("bullnose", "stone", "tile", "arch", "round"),
       segs=8, width=0.06, points=((0.88, 0.32, "AUTO"), (0.68, 0.68, "AUTO"), (0.32, 0.88, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb041_half_bullnose", "SB041", "Half Bullnose", "ARCHITECTURAL", ("half_bullnose", "stone", "step", "counter"),
       segs=7, width=0.06, points=((0.88, 0.0, "VECTOR"), (0.88, 0.45, "AUTO"), (0.55, 0.78, "AUTO"), (0.15, 0.94, "AUTO")),
       straight=False),
    _p("sb042_cove", "SB042", "Cove", "ARCHITECTURAL", ("cove", "concave", "molding", "scoop"),
       segs=8, width=0.06, points=((0.84, 0.06, "AUTO"), (0.48, 0.22, "AUTO"), (0.22, 0.48, "AUTO"), (0.06, 0.84, "AUTO")),
       straight=False),
    _p("sb043_double_cove", "SB043", "Double Cove", "ARCHITECTURAL", ("double_cove", "molding", "trim", "classic"),
       segs=10, width=0.07, points=((0.84, 0.08, "AUTO"), (0.56, 0.20, "AUTO"), (0.48, 0.48, "VECTOR"), (0.20, 0.56, "AUTO"), (0.08, 0.84, "AUTO")),
       straight=False),
    _p("sb044_ogee", "SB044", "Ogee", "ARCHITECTURAL", ("ogee", "s_curve", "molding", "classical", "stone"),
       segs=10, width=0.07, points=((0.86, 0.14, "AUTO"), (0.64, 0.46, "AUTO"), (0.46, 0.48, "AUTO"), (0.26, 0.62, "AUTO"), (0.08, 0.88, "AUTO")),
       straight=False),
    _p("sb045_roman_ogee", "SB045", "Roman Ogee", "ARCHITECTURAL", ("roman", "ogee", "step", "classical", "luxury"),
       segs=12, width=0.08, points=((0.86, 0.0, "VECTOR"), (0.86, 0.24, "VECTOR"), (0.66, 0.48, "AUTO"), (0.46, 0.48, "AUTO"), (0.26, 0.72, "AUTO"), (0.06, 0.90, "VECTOR")),
       straight=False),
    _p("sb046_bead", "SB046", "Bead", "ARCHITECTURAL", ("bead", "astragal", "torus", "wood"),
       segs=8, width=0.05, points=((0.84, 0.08, "VECTOR"), (0.74, 0.44, "AUTO"), (0.6, 0.6, "AUTO"), (0.44, 0.74, "AUTO"), (0.08, 0.84, "VECTOR")),
       straight=False),
    _p("sb047_fillet", "SB047", "Fillet", "ARCHITECTURAL", ("fillet", "step", "architectural", "trim"),
       segs=6, width=0.05, points=((0.82, 0.0, "VECTOR"), (0.82, 0.28, "VECTOR"), (0.54, 0.54, "AUTO"), (0.28, 0.82, "VECTOR"), (0.0, 0.82, "VECTOR"))),
    _p("sb048_crown_molding", "SB048", "Crown Molding", "ARCHITECTURAL", ("crown", "molding", "cornice", "ceiling"),
       segs=12, width=0.09, points=((0.86, 0.0, "VECTOR"), (0.86, 0.22, "VECTOR"), (0.64, 0.34, "AUTO"), (0.44, 0.56, "AUTO"), (0.24, 0.68, "VECTOR"), (0.08, 0.88, "VECTOR")),
       straight=False),
    _p("sb091_cyma_recta", "SB091", "Cyma Recta", "ARCHITECTURAL", ("cyma", "recta", "s_curve", "classical", "cornice"),
       segs=10, width=0.07, points=((0.86, 0.08, "AUTO"), (0.66, 0.22, "AUTO"), (0.48, 0.50, "AUTO"), (0.28, 0.78, "AUTO"), (0.08, 0.90, "AUTO")),
       straight=False),
    _p("sb092_scotia", "SB092", "Scotia", "ARCHITECTURAL", ("scotia", "concave", "column", "base", "classical"),
       segs=9, width=0.06, points=((0.86, 0.0, "VECTOR"), (0.86, 0.20, "VECTOR"), (0.56, 0.16, "AUTO"), (0.28, 0.42, "AUTO"), (0.16, 0.76, "VECTOR"), (0.0, 0.84, "VECTOR")),
       straight=False),
    _p("sb093_dentil_step", "SB093", "Dentil Step", "ARCHITECTURAL", ("dentil", "step", "facade", "stone", "classical"),
       segs=8, width=0.07, points=((0.84, 0.0, "VECTOR"), (0.84, 0.32, "VECTOR"), (0.58, 0.32, "VECTOR"), (0.58, 0.58, "VECTOR"), (0.32, 0.58, "VECTOR"), (0.32, 0.84, "VECTOR"), (0.0, 0.84, "VECTOR"))),

    # =========================================================================
    # 7. INTERIOR DESIGN (9 profiles — ArchViz & Millwork Essentials)
    # =========================================================================
    _p("sb049_shadow_gap", "SB049", "Shadow Gap", "INTERIOR",
       ("shadow", "gap", "reveal", "archviz", "wall", "ceiling", "modern", "millwork"),
       segs=6, width=0.04, points=((0.76, 0.0, "VECTOR"), (0.76, 0.48, "VECTOR"), (0.48, 0.48, "VECTOR"), (0.48, 0.76, "VECTOR"), (0.0, 0.76, "VECTOR"))),
    _p("sb050_eased_countertop", "SB050", "Eased Countertop", "INTERIOR",
       ("eased", "countertop", "quartz", "marble", "kitchen", "island", "table"),
       segs=6, width=0.04, points=((0.92, 0.04, "AUTO"), (0.86, 0.76, "AUTO"), (0.76, 0.86, "AUTO"), (0.04, 0.92, "AUTO")),
       straight=False),
    _p("sb051_dupont_countertop", "SB051", "Dupont Countertop", "INTERIOR",
       ("dupont", "countertop", "marble", "kitchen", "luxury", "stone"),
       segs=10, width=0.07, points=((0.88, 0.0, "VECTOR"), (0.88, 0.38, "VECTOR"), (0.66, 0.52, "AUTO"), (0.42, 0.56, "AUTO"), (0.18, 0.78, "AUTO"), (0.04, 0.92, "VECTOR")),
       straight=False),
    _p("sb052_shaker_step", "SB052", "Shaker Step", "INTERIOR",
       ("shaker", "cabinet", "door", "wardrobe", "millwork", "joinery"),
       segs=6, width=0.05, points=((0.82, 0.0, "VECTOR"), (0.82, 0.42, "VECTOR"), (0.42, 0.42, "VECTOR"), (0.42, 0.82, "VECTOR"), (0.0, 0.82, "VECTOR"))),
    _p("sb053_baseboard_skirting", "SB053", "Baseboard Skirting", "INTERIOR",
       ("baseboard", "skirting", "plinth", "wall", "trim", "interior"),
       segs=8, width=0.06, points=((0.88, 0.0, "VECTOR"), (0.88, 0.46, "VECTOR"), (0.64, 0.54, "AUTO"), (0.42, 0.72, "AUTO"), (0.16, 0.86, "VECTOR"))),
    _p("sb054_wainscoting_rail", "SB054", "Wainscoting Rail", "INTERIOR",
       ("wainscoting", "paneling", "wall", "frame", "boiserie", "trim"),
       segs=10, width=0.06, points=((0.84, 0.0, "VECTOR"), (0.84, 0.28, "VECTOR"), (0.60, 0.38, "AUTO"), (0.48, 0.60, "VECTOR"), (0.28, 0.66, "AUTO"), (0.10, 0.88, "VECTOR")),
       straight=False),
    _p("sb055_fluted_trim", "SB055", "Fluted Trim", "INTERIOR",
       ("fluted", "reeded", "slat", "ribbed", "wood", "feature_wall"),
       segs=12, width=0.08, points=((0.86, 0.14, "AUTO"), (0.7, 0.28, "AUTO"), (0.58, 0.22, "AUTO"), (0.46, 0.46, "AUTO"), (0.22, 0.58, "AUTO"), (0.28, 0.7, "AUTO"), (0.14, 0.86, "AUTO")),
       straight=False),
    _p("sb056_chair_rail", "SB056", "Chair Rail", "INTERIOR",
       ("chair", "rail", "casing", "door_frame", "architrave", "trim"),
       segs=8, width=0.06, points=((0.86, 0.0, "VECTOR"), (0.86, 0.24, "VECTOR"), (0.58, 0.36, "VECTOR"), (0.58, 0.58, "AUTO"), (0.28, 0.78, "AUTO"), (0.06, 0.90, "VECTOR"))),
    _p("sb057_upholstery_welt", "SB057", "Upholstery Welt", "INTERIOR",
       ("upholstery", "welt", "piping", "sofa", "cushion", "furniture", "seam"),
       segs=10, width=0.04, points=((0.86, 0.04, "VECTOR"), (0.66, 0.18, "VECTOR"), (0.62, 0.46, "AUTO"), (0.46, 0.62, "AUTO"), (0.18, 0.66, "VECTOR"), (0.04, 0.86, "VECTOR")),
       straight=False),
    _p("sb094_waterfall_stone", "SB094", "Waterfall Stone", "INTERIOR",
       ("waterfall", "stone", "island", "miter", "kitchen", "marble", "archviz"),
       segs=5, width=0.035, points=((0.92, 0.0, "VECTOR"), (0.84, 0.64, "VECTOR"), (0.64, 0.84, "VECTOR"), (0.0, 0.92, "VECTOR"))),
    _p("sb095_picture_rail", "SB095", "Picture Rail", "INTERIOR",
       ("picture", "rail", "wall", "trim", "gallery", "interior"),
       segs=8, width=0.05, points=((0.84, 0.0, "VECTOR"), (0.84, 0.32, "VECTOR"), (0.58, 0.44, "AUTO"), (0.42, 0.72, "AUTO"), (0.16, 0.72, "VECTOR"), (0.06, 0.90, "VECTOR")),
       straight=False),
    _p("sb096_acoustic_slat", "SB096", "Acoustic Slat", "INTERIOR",
       ("acoustic", "slat", "wood", "wall", "groove", "archviz", "interior"),
       segs=8, width=0.06, points=((0.86, 0.0, "VECTOR"), (0.86, 0.34, "VECTOR"), (0.62, 0.34, "VECTOR"), (0.62, 0.62, "VECTOR"), (0.34, 0.62, "VECTOR"), (0.34, 0.86, "VECTOR"), (0.0, 0.86, "VECTOR"))),

    # =========================================================================
    # 8. SCI-FI (7 profiles, store-safe names + brand tags)
    # =========================================================================
    _p("sb058_mecha_armor", "SB058", "Mecha Armor", "SCIFI",
       ("gundam", "mecha", "armor", "gunpla", "panel", "scifi"),
       segs=6, width=0.05, points=((0.76, 0.0, "VECTOR"), (0.76, 0.38, "VECTOR"), (0.38, 0.38, "VECTOR"), (0.38, 0.76, "VECTOR"), (0.0, 0.76, "VECTOR"))),
    _p("sb059_starship_hull", "SB059", "Starship Hull", "SCIFI", ("starship", "hull", "spaceship", "plate", "scifi"),
       segs=6, width=0.05, points=((0.84, 0.24, "AUTO"), (0.58, 0.48, "VECTOR"), (0.48, 0.58, "VECTOR"), (0.24, 0.84, "AUTO"))),
    _p("sb060_cargo_panel", "SB060", "Cargo Panel", "SCIFI", ("cargo", "crate", "panel", "industrial", "scifi"),
       segs=5, width=0.05, points=((0.76, 0.0, "VECTOR"), (0.52, 0.36, "VECTOR"), (0.36, 0.52, "VECTOR"), (0.0, 0.76, "VECTOR"))),
    _p("sb061_heavy_armor", "SB061", "Heavy Armor", "SCIFI", ("heavy", "armor", "tank", "mech", "stepped"),
       segs=8, width=0.06, points=((0.82, 0.0, "VECTOR"), (0.82, 0.26, "VECTOR"), (0.56, 0.26, "VECTOR"), (0.56, 0.56, "VECTOR"), (0.26, 0.56, "VECTOR"), (0.26, 0.82, "VECTOR"), (0.0, 0.82, "VECTOR"))),
    _p("sb062_cyberpunk", "SB062", "Cyberpunk", "SCIFI", ("cyberpunk", "tech", "visor", "angled", "scifi"),
       segs=6, width=0.05, points=((0.78, 0.0, "VECTOR"), (0.78, 0.36, "VECTOR"), (0.46, 0.46, "VECTOR"), (0.36, 0.78, "VECTOR"), (0.0, 0.78, "VECTOR"))),
    _p("sb063_mecha_joint", "SB063", "Mecha Joint", "SCIFI", ("mecha", "joint", "hinge", "robot", "collar"),
       segs=7, width=0.05, points=((0.86, 0.2, "AUTO"), (0.64, 0.52, "AUTO"), (0.52, 0.64, "AUTO"), (0.2, 0.86, "AUTO"))),
    _p("sb064_energy_panel", "SB064", "Energy Panel", "SCIFI", ("energy", "vent", "fin", "zigzag", "scifi"),
       segs=7, width=0.06, points=((0.78, 0.22, "VECTOR"), (0.58, 0.38, "VECTOR"), (0.48, 0.28, "VECTOR"), (0.28, 0.48, "VECTOR"), (0.38, 0.58, "VECTOR"), (0.22, 0.78, "VECTOR"))),
    _p("sb097_bulkhead_rib", "SB097", "Bulkhead Rib", "SCIFI", ("bulkhead", "rib", "corridor", "frame", "scifi"),
       segs=7, width=0.06, points=((0.84, 0.0, "VECTOR"), (0.84, 0.4, "VECTOR"), (0.56, 0.56, "VECTOR"), (0.4, 0.84, "VECTOR"), (0.0, 0.84, "VECTOR"))),
    _p("sb098_airlock_seal", "SB098", "Airlock Seal", "SCIFI", ("airlock", "seal", "hatch", "door", "scifi"),
       segs=8, width=0.05, points=((0.82, 0.14, "VECTOR"), (0.64, 0.4, "AUTO"), (0.4, 0.64, "AUTO"), (0.14, 0.82, "VECTOR"))),
    _p("sb099_mech_vent", "SB099", "Mech Vent", "SCIFI", ("mech", "vent", "exhaust", "louver", "scifi"),
       segs=8, width=0.06, points=((0.84, 0.14, "VECTOR"), (0.64, 0.36, "VECTOR"), (0.52, 0.26, "VECTOR"), (0.26, 0.52, "VECTOR"), (0.36, 0.64, "VECTOR"), (0.14, 0.84, "VECTOR"))),
    _p("sb100_laser_seam", "SB100", "Laser Seam", "SCIFI", ("laser", "seam", "v_groove", "cut", "scifi"),
       segs=5, width=0.04, points=((0.78, 0.0, "VECTOR"), (0.36, 0.36, "VECTOR"), (0.0, 0.78, "VECTOR"))),
    _p("sb101_exo_plate", "SB101", "Exo Plate", "SCIFI", ("exo", "plate", "suit", "armor", "scifi"),
       segs=6, width=0.05, points=((0.86, 0.18, "VECTOR"), (0.62, 0.52, "VECTOR"), (0.52, 0.62, "VECTOR"), (0.18, 0.86, "VECTOR"))),

    # =========================================================================
    # 9. STYLIZED (5 profiles, store-safe names + brand tags)
    # =========================================================================
    _p("sb065_studio_round", "SB065", "Studio Round", "STYLIZED",
       ("pixar", "disney", "animation", "film", "soft", "plush", "stylized"),
       segs=8, width=0.08, superellipse=0.58),
    _p("sb066_toon", "SB066", "Toon", "STYLIZED", ("toon", "cartoon", "bold", "chunky", "stylized"),
       segs=6, width=0.07, superellipse=0.66),
    _p("sb067_clay", "SB067", "Clay", "STYLIZED", ("clay", "sculpt", "organic", "soft", "stylized"),
       segs=8, width=0.08, points=((0.88, 0.36, "AUTO"), (0.7, 0.7, "AUTO"), (0.36, 0.88, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb068_anime_mecha", "SB068", "Anime Mecha", "STYLIZED", ("anime", "mecha", "cel", "sharp", "stylized"),
       segs=5, width=0.05, points=((0.78, 0.28, "VECTOR"), (0.54, 0.54, "VECTOR"), (0.28, 0.78, "VECTOR"))),
    _p("sb069_cute_toy", "SB069", "Cute Toy", "STYLIZED", ("cute", "toy", "vinyl", "chibi", "soft", "stylized"),
       segs=8, width=0.09, superellipse=0.72),
    _p("sb102_chibi_pillow", "SB102", "Chibi Pillow", "STYLIZED", ("chibi", "pillow", "puffy", "plush", "stylized"),
       segs=8, width=0.08, points=((0.88, 0.42, "AUTO"), (0.74, 0.74, "AUTO"), (0.42, 0.88, "AUTO")),
       endpoint_handle="AUTO", straight=False),
    _p("sb103_low_poly_facet", "SB103", "Low-Poly Facet", "STYLIZED", ("low_poly", "facet", "chunky", "game", "stylized"),
       segs=3, width=0.06, points=((0.76, 0.42, "VECTOR"), (0.42, 0.76, "VECTOR"))),
    _p("sb104_woodcut", "SB104", "Woodcut", "STYLIZED", ("woodcut", "carved", "handcrafted", "chisel", "stylized"),
       segs=4, width=0.05, points=((0.74, 0.22, "VECTOR"), (0.54, 0.54, "VECTOR"), (0.22, 0.74, "VECTOR"))),
    _p("sb105_plush_cushion", "SB105", "Plush Cushion", "STYLIZED", ("plush", "cushion", "soft", "pinched", "stylized"),
       segs=8, width=0.07, points=((0.84, 0.14, "VECTOR"), (0.76, 0.56, "AUTO"), (0.56, 0.76, "AUTO"), (0.14, 0.84, "VECTOR")),
       straight=False),
    _p("sb106_comic_ink", "SB106", "Comic Ink", "STYLIZED", ("comic", "ink", "bold", "cel", "graphic", "stylized"),
       segs=5, width=0.05, points=((0.84, 0.22, "VECTOR"), (0.64, 0.44, "VECTOR"), (0.44, 0.64, "VECTOR"), (0.22, 0.84, "VECTOR"))),
    _p("sb107_gummy", "SB107", "Gummy", "STYLIZED", ("gummy", "candy", "jelly", "bouncy", "stylized"),
       segs=8, width=0.09, superellipse=0.76),
    _p("sb108_retro_console", "SB108", "Retro Console", "STYLIZED", ("retro", "console", "nes", "arcade", "chunky", "stylized"),
       segs=6, width=0.05, points=((0.82, 0.0, "VECTOR"), (0.82, 0.34, "VECTOR"), (0.52, 0.52, "AUTO"), (0.34, 0.82, "VECTOR"), (0.0, 0.82, "VECTOR"))),
)


PROFILES_BY_ID: dict[str, ProfileDef] = {p.id: p for p in PROFILES}
CATEGORIES_BY_ID: dict[str, tuple[str, str, str]] = {c[0]: c for c in CATEGORIES}


def all_profiles() -> list[ProfileDef]:
    """Return built-in 108 profiles plus any saved user presets."""
    from . import user_profiles

    return list(PROFILES) + user_profiles.load_user_profiles()


def get_profile(profile_id: str) -> Optional[ProfileDef]:
    """Return ProfileDef by ID (built-in or user), or None if not found."""
    prof = PROFILES_BY_ID.get(profile_id)
    if prof is not None:
        return prof
    from . import user_profiles

    for u in user_profiles.load_user_profiles():
        if u.id == profile_id:
            return u
    return None


def filter_profiles(
    category: str = "ALL",
    search: str = "",
    favorites: Optional[set[str]] = None,
) -> list[ProfileDef]:
    """Filter profiles by category (ALL / FAVORITES / USER / category id) and search query."""
    favs = favorites or set()
    q = (search or "").strip().lower()
    out: list[ProfileDef] = []
    for p in all_profiles():
        if category == "FAVORITES":
            if p.id not in favs:
                continue
        elif category and category != "ALL":
            if p.category != category:
                continue
        if q:
            hay = f"{p.code} {p.name} {p.category} {' '.join(p.tags)}".lower()
            if q not in hay:
                continue
        out.append(p)
    return out


def apply_profile_to_curve(cp, prof: ProfileDef) -> None:
    """Populate a Blender CurveProfile from a ProfileDef (supports custom points & superellipse)."""
    while len(cp.points) > 2:
        cp.points.remove(cp.points[1])

    pts_to_add = prof.points
    eh = prof.endpoint_handle
    straight = bool(prof.sample_straight_edges)

    if pts_to_add is None:
        p_val = prof.superellipse if prof.superellipse is not None else 0.5
        if p_val >= 0.999:
            pts_to_add = ((1.0, 1.0, "VECTOR"),)
            eh = "VECTOR"
            straight = True
        elif abs(p_val - 0.25) < 0.01:
            pts_to_add = ()
            eh = "VECTOR"
            straight = True
        else:
            sampled = sample_profile_polyline(prof, steps=4)
            pts_to_add = tuple((round(x, 4), round(y, 4), "AUTO") for x, y in reversed(sampled[1:-1]))
            eh = "AUTO"
            straight = False

    if pts_to_add:
        for x, y, htype in pts_to_add:
            pt = cp.points.add(float(x), float(y))
            pt.handle_type_1 = htype
            pt.handle_type_2 = htype

    if len(cp.points) >= 2:
        cp.points[0].location = (1.0, 0.0)
        cp.points[0].handle_type_1 = eh
        cp.points[0].handle_type_2 = eh
        cp.points[-1].location = (0.0, 1.0)
        cp.points[-1].handle_type_1 = eh
        cp.points[-1].handle_type_2 = eh

    cp.use_sample_straight_edges = straight
    cp.use_sample_even_lengths = False
    cp.update()


def _catmull_rom(p0, p1, p2, p3, t: float):
    t2 = t * t
    t3 = t2 * t
    x = 0.5 * (
        (2.0 * p1[0])
        + (-p0[0] + p2[0]) * t
        + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
        + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
    )
    y = 0.5 * (
        (2.0 * p1[1])
        + (-p0[1] + p2[1]) * t
        + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
        + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
    )
    return (max(0.0, min(1.0, x)), max(0.0, min(1.0, y)))


def sample_profile_polyline(prof: ProfileDef, steps: int = 48) -> list[tuple[float, float]]:
    """Sample profile curve from (0, 1) to (1, 0) in [0, 1]^2 for icon rendering."""
    if prof.points is None:
        p_val = prof.superellipse if prof.superellipse is not None else 0.5
        if p_val >= 0.999:
            return [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
        if p_val <= 0.001:
            return [(0.0, 1.0), (0.0, 0.0), (1.0, 0.0)]
        # Superellipse exponent mapping matching Blender's profile parameter:
        # p=0.5 -> n=2.0 (circle), p=0.25 -> n=1.0 (chamfer), p->1 -> box
        n = -2.0 * math.log(2.0) / math.log(max(1e-4, min(0.9999, p_val)))
        pts = []
        for i in range(steps + 1):
            t = (i / steps) * (math.pi * 0.5)
            x = math.sin(t) ** (2.0 / n) if n > 0 else 0.0
            y = math.cos(t) ** (2.0 / n) if n > 0 else 0.0
            pts.append((x, y))
        return pts

    # Custom points: order from top-left (0, 1) to bottom-right (1, 0)
    ctrl = [(0.0, 1.0, prof.endpoint_handle)] + list(reversed(prof.points)) + [(1.0, 0.0, prof.endpoint_handle)]
    out: list[tuple[float, float]] = [(0.0, 1.0)]
    for i in range(len(ctrl) - 1):
        a = ctrl[i]
        b = ctrl[i + 1]
        if a[2] == "VECTOR" and b[2] == "VECTOR":
            out.append((b[0], b[1]))
        else:
            p0 = ctrl[max(0, i - 1)]
            p3 = ctrl[min(len(ctrl) - 1, i + 2)]
            sub = max(6, steps // max(1, len(ctrl) - 1))
            for s in range(1, sub + 1):
                out.append(_catmull_rom(p0, a, b, p3, s / sub))
    return out
