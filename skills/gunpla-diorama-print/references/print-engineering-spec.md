# 3D Printing & Joinery Engineering Specification

All models target physical 3D printing (`units("mm")`, Z-up, grounded at `Z = 0`).

---

## 1. Dual-Track Process Allocation (`[FDM]` vs. `[SLA]`)

| Process | Assigned Parts | Default `forma-print` Preset Mapping |
| :--- | :--- | :--- |
| **`[FDM]`** | Large diorama bases, floor tiles, blast-wall slabs, primary gantry frames, catapult decks | `compact_180` → `bambu_a1_mini` (180×180×180 mm)<br>`standard_220` → `creality_k1c` (220×220×250 mm)<br>`large_256` → `bambu_p1s` (256×256×256 mm) |
| **`[SLA]`** | Handrails, maintenance ladders, crane hooks/arms, pipes, armor layered detail panels, battle debris, displaced high-realism terrain | `resin_7in` → `elegoo_mars_5_ultra` (153×77×165 mm)<br>`resin_10in` → `elegoo_saturn_4_ultra` (218×122×220 mm) |

> Do not lock the user to a specific machine; let them pick or override presets at Gate 1.

---

## 2. Multi-Scale Rule (Lock Physical Print Floors)

Macro dimensions (`L × W × H`, floor tile grid, door/handrail architectural height) scale by `1/144`, `1/100`, `1/60`, etc.  
**Minimum physical feature floors NEVER shrink below printable limits:**

| Feature | `[FDM]` (0.4 mm nozzle, PLA/PETG) | `[SLA]` (MSLA Resin) |
| :--- | :--- | :--- |
| **Minimum structural wall thickness** | `>= 1.6 mm` (recommended `>= 2.4 mm`) | `>= 1.0 mm` (shell walls `2.0–2.5 mm`) |
| **Free-standing beam / strut thickness** | `>= 2.0 mm` | `>= 0.8 mm` (railings/rebar `>= 0.8–1.0 mm`) |
| **Engraved panel groove (width × depth)** | `>= 0.9 mm × 0.6 mm` | `>= 0.4 mm × 0.35 mm` |
| **Stepped layered armor plate thickness** | `>= 1.5 mm` | `>= 1.0 mm` |
| **Maximum unsupported overhang from vertical** | `<= 45°` (design 45° chamfers/ribs) | `<= 45°` self-supporting; else support-friendly flat base |

---

## 3. Joinery & Pin Clearance Rules

1. **Large Structural Blocks (`[FDM]` bases, walls, split plates)**
   - Use **independent alignment pins** (`library/connectors/alignment_pin.forma`).
   - Standard pin nominal sizes: `Φ5.0 mm` or `Φ6.0 mm` (hex or round with `0.5 mm` end chamfers for easy insertion).
   - Default socket radial/diametral clearance:
     - **FDM**: `+0.25 mm` per side (`+0.50 mm` hole OD over pin OD, configurable in Gate 1).
     - **SLA**: `+0.12 mm` per side (`+0.24 mm` hole OD over pin OD, configurable in Gate 1).
   - Always offer the user at Gate 1: **use default clearance / enter custom measured clearance / generate the 5-minute tolerance calibration card (`diorama_cli.py calib`)**.
2. **Small Detail Parts (`[SLA]` railings, armor plates, pipes, debris)**
   - Use **pure flat glue mounting faces** (`Z = 0` or flush mating plane) for direct CA glue assembly after painting.
   - **DO NOT** add tiny pin holes or shallow alignment grooves on small parts (explicitly prohibited to avoid fragile breaks and primer clogging).

---

## 4. Built-in Functional Features

- **FDM Base Underside Hidden Wire Channel (Default ON)**:
  - Cut a `6.0 mm` wide × `3.5 mm` deep routing channel across the underside (`Z = 0..3.5`) of primary FDM base tiles, terminating at a rear exit notch.
  - Invisible when sitting flat on a shelf; ready for future `5V` LED strips without reprinting.
- **SLA Thick Solid Hollowing & Drain Holes**:
  - Any `[SLA]` part thicker than `12 mm` or exceeding `25 cm³` solid volume MUST trigger a hollowing check:
    - Shell wall thickness: **`2.0–2.5 mm`**
    - Bottom hidden drain holes: **at least two `Φ3.0–4.0 mm` holes** on `Z = 0` to prevent resin suction cups (`UVtools` verified).

---

## 5. Dual-Format Export & DFM Gate

- Every project exports BOTH **multi-object `.3mf`** (preserving part separation for Bambu Studio / OrcaSlicer / ChiTuBox) AND **per-part individual `.stl`** files under:
  - `export/fdm/combined_fdm.3mf` + `export/fdm/<part>.stl`
  - `export/sla/combined_sla.3mf` + `export/sla/<part>.stl`
- Every export must pass `forma eval --strict` (`WT=ok NM=0 B=0`) and `forma-print check` before delivery.
- If a single `[FDM]` or `[SLA]` part exceeds the selected printer's build volume, split cleanly using Forma `bisect()` along panel lines and insert independent alignment pins.
