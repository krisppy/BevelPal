# BevelPal — Smart Per-Corner Clamping, Interactive 3D Handle & 108 Semantic Profiles for Blender

![BevelPal Banner](assets/bevelpal-banner.jpg)

**BevelPal** replaces Blender's brittle global bevel clamp with **smart per-corner clamping**, an **interactive 3D viewport width handle**, and a **108-profile semantic preset library** across 9 architectural and hard-surface categories. Wide bevels keep expanding cleanly where geometry has room while tight corners stop smoothly right at their local limit—no pinching, no overlap, and no blown-out meshes.

> **Support Development ($0+ Free / $5+ Pro on Gumroad):** BevelPal Free is open-source. If it saves you time in your pipeline, please consider supporting it on [Gumroad ($0+ PWYW)](https://pkrisppy.gumroad.com/l/rpchz) or picking up **[BevelPal Pro ($5+ PWYW)](https://pkrisppy.gumroad.com/l/mmqgw)** — every purchase directly helps support ongoing maintenance and new free 3D tools.

![BevelPal Interactive Demo](assets/bevelpal-demo.gif)

---

## Key Features (v1.0.0)

- **Smart Per-Corner Clamping (`SMART`):** Computes the maximum safe bevel width independently for every corner and vertex instead of freezing the entire mesh on the single tightest edge.
- **Interactive 3D Viewport Handle:** Drag the on-screen 3D width handle directly in the viewport with live HUD feedback (`Ctrl+Drag` to snap, `E` to toggle Edge selection mode, `W` to cycle wear in Pro).
- **108 Semantic Bevel Profiles (All Free!):** 9 curated categories × 12 custom-curve profiles each—**Architectural**, **Classical**, **Industrial**, **Furniture**, **Sci-Fi**, **Trim**, **Ornamental**, **Joinery**, and **Tactical**—with live 64×64 preview icons.
- **Object Mode Non-Destructive Modifier Sync:** Click any profile or wear preset in Object Mode to create or update a non-destructive `BevelPal` modifier on your active mesh (`Apply` or `Remove` in one click).
- **Built-in Updater:** Check for new GitHub releases directly from **Edit → Preferences → Add-ons → BevelPal → Check for Updates**.

---

## BevelPal Free vs. BevelPal Pro

![BevelPal Pro Banner](assets/bevelpal-pro-banner.jpg)

| Feature | BevelPal Free | BevelPal Pro |
| :--- | :---: | :---: |
| **Smart Per-Corner Clamping (`SMART`)** | ✅ Included | ✅ Included |
| **Interactive 3D Viewport Width Handle + `Ctrl+Drag` Snap** | ✅ Included | ✅ Included |
| **108 Semantic Profiles (9 Categories × 12)** | ✅ All 108 Included | ✅ All 108 Included |
| **Object Mode Non-Destructive `BevelPal` Modifier Sync** | ✅ Included | ✅ Included |
| **7 Stackable 3D Edge Wear Modifiers** *(Light, Medium, Heavy, Damaged, Chipped, Corroded + Strength)* | Fresh Only | ✅ All 7 + Strength |
| **Custom Profile Editor & Unlimited User Presets** *(Curve Editor, Live Preview, Save/Delete)* | — | ✅ Included |
| **Price** | **Free** (`$0+` PWYW on [Gumroad](https://pkrisppy.gumroad.com/l/rpchz) / GitHub) | **`$5+` PWYW** on [Gumroad](https://pkrisppy.gumroad.com/l/mmqgw) |

👉 **[Get BevelPal Pro ($5+ PWYW)](https://pkrisppy.gumroad.com/l/mmqgw)** · **[Get BevelPal Free ($0+ PWYW) on Gumroad](https://pkrisppy.gumroad.com/l/rpchz)**

---

## Installation

1. Download **`bevelpal-v1.0.0.zip`** from the [GitHub Releases](https://github.com/krisppy/BevelPal/releases) page (or via [Gumroad](https://pkrisppy.gumroad.com/l/rpchz)).
2. In **Blender 4.2+** (tested on Blender 5.3), open **Edit → Preferences → Get Extensions** (or **Add-ons → Install from Disk...**) and select the `.zip` file.
3. Enable **BevelPal** in the add-ons list.

---

## Quick Start

1. Open the **3D Viewport Sidebar (`N`) → BevelPal** tab.
2. **Edit Mode:** Select edges, click **Bevel (Interactive)** or pick any of the **108 Semantic Profiles**, then drag the **3D handle** in the viewport (`Ctrl+Drag` to snap, `E` to add/remove edges, `Enter`/`LMB` to confirm, `RMB`/`Esc` to cancel).
3. **Object Mode:** Click a profile to preview it live via a non-destructive `BevelPal` modifier, adjust Width/Segments, and click **Apply** when ready.

---

## License

MIT License — see [LICENSE](LICENSE) if present, or the extension manifest `SPDX:MIT`.
