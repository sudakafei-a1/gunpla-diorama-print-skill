# Competition Aesthetics & Narrative Design Rules (GBWC / ORAZAKU)

Synthesized from GBWC / ORAZAKU championship judging criteria and four master philosophies:
- **Takuji Yamada (山田卓司)**: Gunpla as an actor on a stage — freeze the moment 1 second before/after action.
- **WildRiver Naoto Arakawa (荒川直人)**: 360° Circular Theater — no dead backside, continuous visual flow.
- **Hajime Katoki (角木肇 / Ver.Ka)**: Functional engineering logic — every panel, vent, and lock exists for a mechanical reason.
- **NAOKI**: High-impact silhouette, stepped armor layering, bold color-separation blocks.

---

## 1. The 6 Executable Design Laws

1. **Frozen Narrative Moment + Engineering Logic**
   - Every project starts with a 1-sentence story in `project.json` (`narrative_moment`).
   - Functional causality: ladders must reach catwalks, cables must terminate at junction boxes, catapult rails must include blast-shield/foot-lock mechanics. Zero random meaningless greeble.
2. **Asymmetrical Rule-of-Thirds + Vector Leading Lines**
   - Never place the MS dead-center facing straight forward (`0°`).
   - Offset the `_proxy` MS onto a 1/3 intersection rotated `10°–20°`. Orient catapult tracks, gantry booms, trusses, or ruined walls as diagonal sightlines pointing toward the MS chest/head.
3. **3-Layer Depth + Framing Backdrop**
   - **Foreground**: low hazard bollards, floor grates, or crater lip debris (keep low so lower legs stay readable).
   - **Midground**: MS stance footprint integrated into rails/rubble for physical weight.
   - **Background**: L-shaped staggered hangar walls/pillars at `1.15–1.30×` MS height to frame and amplify towering scale.
4. **Mandatory Human-Scale Anchors (≥ 2 per Hangar/Deck)**
   - Scale human eyes visually with real-world 1.8m/1.1m architectural references converted to target scale:
     - `1/144`: `1.1 m` handrail = `7.6 mm` high; `2.1 m` personnel door = `14.6 mm` high; crew figure ≈ `12.5 mm`.
     - `1/100`: `1.1 m` handrail = `11.0 mm` high; `2.1 m` personnel door = `21.0 mm` high; crew figure ≈ `17.5 mm`.
     - `1/60`: `1.1 m` handrail = `18.3 mm` high; `2.1 m` personnel door = `35.0 mm` high; crew figure ≈ `29.2 mm`.
   - Route fine rails/ladders/crew figures to `[SLA]`.
5. **60–70% Negative Space vs. 30–40% Mechanical Focus (Primary / Secondary / Tertiary)**
   - **Primary**: Clean 45° beveled armor slabs and stepped terraces (naturally printable overhang angle, clean silhouette).
   - **Secondary**: `1.0–2.0 mm` **independent layered armor plates** for crisp paintable color separation (replaces fragile micro-panel lines that vanish under primer).
   - **Tertiary**: Dense `[SLA]` mechanical clusters (bays, louver vents, hydraulic manifolds, crane arms) confined to 30–40% focal zones.
   - **Decal Zones**: Leave flat, bordered rectangular/trapezoidal pads on armor panels for water-slide decals or masking tape — **never** print tiny `< 4 mm` embossed 3D text.
6. **360° Integrity & Concealed Lighting Readiness**
   - Back walls carry clean structural ribs and flush edges (zero rough hollow backs).
   - Overhead gantries/beams and floor trenches include recessed light-baffle lips so future cool-white overhead + warm-amber floor LEDs never expose raw bulbs.

---

## 2. Four Built-in Narrative Archetypes

| Archetype | Frozen Moment | Key Architectural & Prop Cues |
| :--- | :--- | :--- |
| **`launch_countdown`** | T-10s before catapult launch | Half-retracted blast shield, engaged foot clamps, gantry arm swung `30°` aside, strong forward rail perspective |
| **`emergency_repair`** | Post-sortie field maintenance | Open floor maintenance pit grate, gantry crane / service arm hovering at chest/shoulder height, spare armor panel rack |
| **`breach_defense`** | Base perimeter breached under fire | Clean Federation hangar wall intersected by Blender high-realism crater + exposed rebar concrete fracture (`[SLA]`) |
| **`ruins_standoff`** | Silent vigilance in rubble | Displaced rocky slope / collapsed concrete barrier framing the MS from the front-side; asymmetrical rubble clusters |

---

## 3. Gate 2 UC Color-Separation Preview Palette (sRGB for Forma `mat()`)

Use these standard preview colors in `src/scene.forma` so Gate 2 quad renders immediately validate color rhythm:
- **Primary Armor Cool Gray**: `(0.76, 0.78, 0.81)` (`roughness=0.55`)
- **Secondary Armor Slate**: `(0.42, 0.46, 0.52)` (`roughness=0.50`)
- **Inner Frame / Truss Gunmetal**: `(0.24, 0.26, 0.29)` (`metallic=0.75, roughness=0.38`)
- **Hazard Industrial Yellow**: `(0.88, 0.66, 0.14)` (`roughness=0.42`)
- **Caution Red Accent**: `(0.74, 0.20, 0.18)` (`roughness=0.45`)
- **Terrain Concrete / Rock**: `(0.48, 0.46, 0.43)` (`roughness=0.88`)
- **MS `_proxy` Silhouette**: `alpha=0.28, color=(0.25, 0.72, 0.95)` (excluded from all print exports)
