# Kinetic Motion & Apple Design Inspiration Library (`/animation`)

Organized motion-design knowledge base for AI agents. When using `/animation`, read **[`motion_catalog.json`](./motion_catalog.json)** first to pick the exact study, showcase, or asset that matches the style you want to build.

---

## Directory Structure

```text
animtion-skill/
├── motion_catalog.json                 # Master AI index (video_to_html vs html_to_video, inSkill flags, asset paths, useWhen)
├── SKILL.md                            # Web Animation Master Suite router
├── README.md                           # This inspiration guide
├── references/                         # Core motion theory manuals (camera, typography, 3D scroll, UI morphing, audio)
├── apple-skill/                        # Apple HIG & design system library (131 specs)
├── assets/
│   ├── metric-cards/                   # Dark-mode editorial KPI/metric card references (open-mograph)
│   └── media/                          # Shared visual assets
├── studies/                            # VIDEO-TO-HTML studies (EACH has HTML + frame_by_frame_tracking.json + frames/)
│   ├── pipiu-motion-study/             # 810f @ 30fps — Layout pushes, 6-state UI morph, Bell handoff, 2D spatial radar, pill->logo collapse
│   ├── open-mograph-launch/            # 450f @ 30fps — Dark+Lime iris wipes, 3D trefoil knot, prompt bar, kinetic marquee, ribbon EQ, area chart
│   └── church-pro-playback/            # 540f @ 30fps — Countdown pullback, 3D icon flip, 3D passthrough of square screen divs, Deck+Phone, Bento spotlight
└── showcases/                          # HTML-TO-VIDEO / interactive benchmarks (trackingJson: null)
    ├── higgsfield_katana_kinetic_typography_promo (2).html
    ├── opus_5_5_3d_scrolling_showcase.html
    ├── motion_study_02_ui_morphing_showcase.html
    ├── urban_markers_showcase (1).html
    ├── 100_animation.html
    ├── omegalex_2026_bar_review_mentorship.html
    └── docs/                           # Wireframes & motion handoff breakdowns
```

---

## Quick Inspiration Picker (For `/animation` AI Routing)

| If you want to build... | Open this study / showcase | Key Techniques Inside |
| :--- | :--- | :--- |
| **Clean minimalist SaaS / UI morph launch** | `studies/pipiu-motion-study/` | Layout-push hierarchy, 6-state single-surface morph, Bell icon cross-scene handoff, radial grid bloom, pill-to-logo collapse |
| **High-contrast AI / DevTool launch reel** | `studies/open-mograph-launch/` | Circle iris wipes, 3D rotating trefoil knot, prompt-bar typing over topo waves, hollow-stroke marquee, `Publish → Spinner → Check` morph, 3D ribbon EQ, animated area chart |
| **3D passthrough of floating screen/square divs & Bento wall** | `studies/church-pro-playback/` | Oversized countdown pullback, 3D `rotateY` icon flip, giant search typing → kinetic text, **3D Z-axis passthrough of square screen divs** synced by 1 button, 8-card Bento golden spotlight |
| **Dark-mode launch stats / KPI graphics** | `assets/metric-cards/` | Tight neo-grotesque scale jumps (`175 → 86 → 6`), single lime accent + radial vignette glow, zero boxed divs (only `1px` hairlines) |
| **Brutalist kinetic typography & katana cuts** | `showcases/higgsfield_katana_kinetic_typography_promo (2).html` | 44-shot virtual camera rig, polygon shear slicing, velocity motion blur |
| **3D tilted plane scrolling** | `showcases/opus_5_5_3d_scrolling_showcase.html` | `rotateX(48deg)` slab, sinusoidal Z-pop, DOF blur masks |
| **9-state continuous single-div morph** | `showcases/motion_study_02_ui_morphing_showcase.html` | Exact `height / 2` pixel radius invariant, decoupled `.state-layer` cross-blur |
