# BevelPal

![BevelPal Hero Banner](assets/bevelpal-banner.jpg)

Smart per-corner clamped edge bevels with interactive viewport control for Blender **4.2 LTS – 5.3+** — by **KP Labs**.

## Features

- **Smart Per-Corner Clamping (`SMART`):** Unlike Blender's uniform clamp (which shrinks every beveled edge to the tightest corner), BevelPal clamps only the corners that would overshoot adjacent edges, preserving full bevel width elsewhere.
- **Interactive Modal Viewport Control:** Drag to adjust width (`Shift` for 10× precision), scroll wheel for segments, `Ctrl + Wheel` to cycle profile (`Round` → `Square` → `Concave`), `C` to cycle clamp mode, and `M` to toggle overlap merging, with a live header and status-bar HUD.
- **Live F9 Redo Panel & Working Presets:** `Low`, `Medium`, and `High` presets work both from the N-panel and live inside the `F9` Adjust Last Operation panel.
- **Standard Blender N-Panel (`BevelPal` tab):** Clean native UI in its own `BevelPal` tab (fully compatible with **TabSlate**), plus Edit Mode right-click context menu, `Edge` menu, and **`Ctrl+Alt+B`** hotkey (rebindable in Preferences).
- **Zero External Dependencies:** Pure `bmesh` + `mathutils` Blender Extension (`GPL-3.0-or-later`).

## Installation

1. Download `bevelpal-v1.0.0.zip`.
2. In Blender (`4.2 LTS` or newer), drag and drop the `.zip` onto the Blender window—or go to **Edit → Preferences → Get Extensions → Install from Disk...** and select `bevelpal-v1.0.0.zip`.
3. Enable **BevelPal** if not automatically enabled.

## Usage

1. Select a mesh object and enter **Edit Mode** (`Tab`).
2. Select one or more edges.
3. Launch **BevelPal** via:
   - **`Ctrl+Alt+B`** (Mesh Edit Mode)
   - **Right-click** in the 3D Viewport → **BevelPal**
   - **Edge** menu → **BevelPal**
   - **N-panel → BevelPal → Bevel (Interactive)** (or click **Low / Medium / High** for one-click presets)
4. Press **`F9`** after confirming to fine-tune any parameter.

## Modal Controls

| Input | Action |
|---|---|
| **Mouse Move** | Adjust bevel width |
| **Hold `Shift`** | Precision width adjustment (0.1× sensitivity) |
| **`Wheel Up / Down`** (or `Numpad +/-`, `Page Up/Down`) | Increase / decrease segments (`1–64`) |
| **`Ctrl + Wheel`** (or `Ctrl + +/-`, `Ctrl + Page Up/Down`) | Cycle profile (`Round` → `Square` → `Concave`) |
| **`Alt + Wheel`** (or `Alt + +/-`, `Alt + Page Up/Down`) | Increase / decrease profile curve (`0.0–1.0`; hold `Shift` for fine `0.01` steps) |
| **`C`** | Cycle clamp mode (`Smart` → `Uniform` → `Off`) |
| **`E`** | Toggle **Select Edges** mode (`LMB` toggles edge, `Alt+LMB` toggles loop, `B` for box select, `E` again to resume) |
| **`M`** | Toggle **Merge Overlaps** |
| **`LMB` / `Enter` / `Space`** | Confirm bevel |
| **`RMB` / `Esc`** | Cancel and restore original mesh |

## Redo Panel (`F9`) Parameters

| Parameter | Default | Description |
|---|---|---|
| **Preset** | `Custom` | `Custom`, `Low` (`0.02`, 2 seg), `Medium` (`0.05`, 3 seg), `High` (`0.10`, 6 seg) |
| **Width** | `0.05` | Bevel offset width in object local space |
| **Width Type** | `Offset` | `Offset`, `Width`, or `Depth` |
| **Segments** | `3` | Profile segment count (`1–64`) |
| **Profile** | `Round` | `Round` (`0.5`), `Square` (`1.0`), `Concave` (`0.2`), or `Custom` (`0.0–1.0`) |
| **Clamp Mode** | `Smart (Per Corner)` | `Smart (Per Corner)`, `Uniform (Blender)`, or `Off` |
| **Clearance** | `0.001` | Minimum remaining edge length kept by Smart Clamp |
| **Merge Overlaps** | `Off` | Merge nearby vertices created by the bevel |
| **Merge Distance** | `0.001` | Distance threshold for vertex merging |
| **Select Result** | `On` | Select the newly created bevel faces |
| **Harden Normals** | `Off` | Match new face normals to adjacent faces |
| **Mark Sharp** | `Off` | Mark beveled edges as sharp |
| **Mark Seam** | `Off` | Mark beveled edges as UV seams |
| **Outer Miter** | `Sharp` | `Sharp`, `Patch`, or `Arc` |

## Notes & Limitations

- **Object Scale:** Width is evaluated in object local space. Apply scale (`Ctrl+A → Scale`) for predictable world-space bevel widths.
- **Smart Clamp Behavior:** Smart Clamp scales each overshooting corner uniformly about its original vertex, so a corner's bevel width can taper along an edge when neighboring corners clamp differently.
- **Collision Scope:** Smart Clamp prevents overshoots along adjacent edges; it does not resolve interior n-gon self-intersections.
- **Acute Corners:** Extremely acute corners (under ~10°) may group imperfectly during KD-tree vertex matching.

## Roadmap

- Optional fillet / support-loop subdivision pass.

## License

GNU General Public License v3.0 or later (`GPL-3.0-or-later`). See [LICENSE](LICENSE).
