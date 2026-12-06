---
name: gunpla-diorama-print
description: >-
  End-to-end 3D-printable Gunpla (高达) diorama design, modeling, DFM validation, and dual-track FDM/SLA export workflow.
  Combines Forma (parametric hard-surface CAD), headless Blender + trimesh/manifold3d (high-realism displaced terrain/battle damage),
  F3D (SSAO preview), forma-print (DFM & heatmaps), and UVtools (SLA slice QA). Use whenever the user asks to design,
  iterate, split, check printability, ingest cold-archive assets, or export a Gunpla hangar, catapult, or terrain diorama.
---

# Gunpla Diorama 3D-Print Workflow (`gunpla-diorama-print`)

A narrative-first, competition-grade (GBWC / ORAZAKU) 3D-printing pipeline for Gunpla dioramas, defaulting to `$GUNPLA_WORKSPACE` (`~/GunplaDiorama`) with a self-contained reusable asset library (`<WORKSPACE>/_library`) and built-in parametric templates (`library/`).

## Core Principles (Non-Negotiable)

1. **Frozen Narrative Moment First**: Before any modeling, define the 1-sentence story ("what happened 1 second ago / what happens next") and apply the 6 competition design laws in [aesthetics-and-narrative.md](./references/aesthetics-and-narrative.md).
2. **Physical 3D Printing Only**:
   - Dual-track split: **`[FDM]`** for large bases, walls, frames, catapult decks; **`[SLA]`** for fine rails, ladders, cranes, pipes, battle debris, and high-realism displaced terrain.
   - Multi-scale rule: User specifies scene `L × W × H (mm)` and scale (`1/144`, `1/100`, `1/60`, etc.). Scale macro geometry, **never** shrink wall thickness, grooves, or pin clearances below physical print floors ([print-engineering-spec.md](./references/print-engineering-spec.md)).
   - **Joinery rule**: Large structural blocks use **independent alignment pins**; small detail parts use **pure flat glue faces** (NO shallow alignment grooves).
   - **FDM bases**: Include a default `3.5 mm` deep underside hidden LED wire channel + rear cable exit.
   - **SLA thick parts**: Prompt & enable parameterized hollowing (`2.0–2.5 mm` wall) + hidden bottom `Φ3–4 mm` drain holes.
3. **Self-Contained Hot Library vs. Cold Archive**:
   - `$GUNPLA_COLD_ARCHIVE` (optional read-only raw archive) is kept strictly separated. Any asset brought into `<WORKSPACE>/_library/` via `ingest` MUST be 100% self-contained in the workspace (zero symlinks/references back to the cold archive). Deduplicate by `STL > GLB > OBJ > BLEND > FBX`.

## Mandatory 3-Gate Interactive Workflow

Always run the unified CLI via `python <SKILL_DIR>/scripts/diorama_cli.py ...` (or `<WORKSPACE>/.venv/Scripts/python.exe` on Windows / `<WORKSPACE>/.venv/bin/python` on POSIX for mesh post-processing).

### Gate 1 — Narrative & Engineering Setup (`init` / `calib`)
1. Collect from user: **Theme & Frozen Narrative Moment**, **Scale** (`1/144`, `1/100`, `1/60`, etc.), **Scene dimensions (`L × W × H mm`)**, optional rough MS height for `_proxy` placement, **FDM & SLA printer volume presets**, and **pin clearance preference** (default / custom / generate 5-min calibration card via `calib`).
2. Present:
   - Narrative framing plan (Rule-of-Thirds offset, leading lines, foreground/midground/background depth, ≥2 human-scale anchors).
   - `[FDM]` / `[SLA]` part breakdown & paint-friendly color-separation plan.
3. **Wait for user approval** before writing full scene geometry.

### Gate 2 — Composition & Texture Review (`preview` / `terrain`)
1. Author parametric `Forma-Pipe` script in `projects/<name>/src/scene.forma` reusing `library/` modules where helpful, placing a semi-transparent `_proxy` MS bounding silhouette (`_` prefix excludes it from print exports) and UC preview colors.
2. If high-realism terrain / battle damage is requested, run headless Blender + `trimesh`/`manifold3d` (`terrain` command) per [blender-terrain-spec.md](./references/blender-terrain-spec.md).
3. Run `diorama_cli.py preview <project>` to emit Forma 4-view PNG, dimensioned SVG blueprint, and (if `F3D` is available) an SSAO shaded PNG.
4. **Wait for user approval** on silhouette, 60–70% negative space vs 30–40% detail density, and surface texture before final splitting/pinning.

### Gate 3 — DFM Audit & Dual-Format Delivery (`dfm` → `export` → `check-resin`)
1. Run `diorama_cli.py dfm <project>` to execute `forma-print check --heatmap` & `orient` separately for `[FDM]` and `[SLA]` against the chosen printer presets.
   - If any part exceeds build volume, split cleanly with `bisect()` + add independent alignment pins.
2. Present DFM summary + red/yellow/green heatmap PNG paths. **Wait for user approval.**
3. Run `diorama_cli.py export <project>` to output:
   - `export/fdm/` (`combined_fdm.3mf` + per-part `*.stl`)
   - `export/sla/` (`combined_sla.3mf` + per-part `*.stl`)
   - `BOM.md` (part list, process tags, pin pairing table, estimated PLA/resin grams, assembly order).
4. Optional post-slice QA: after the user slices SLA parts (`.ctb`/`.goo`/`.pwmb`), run `diorama_cli.py check-resin <slice_file>` if `UVtools` is installed.

## Command Quick Reference

```bash
# Detect local tools & refresh <WORKSPACE>/config/tools.json
python <SKILL_DIR>/scripts/diorama_cli.py detect

# Generate 5-minute pin tolerance calibration card
python <SKILL_DIR>/scripts/diorama_cli.py calib

# Index optional cold archive (read-only, deduplicated, ad-filtered)
python <SKILL_DIR>/scripts/diorama_cli.py scan-cold --root <COLD_ARCHIVE_DIR>

# Ingest an asset or pack into <WORKSPACE>/_library/ (100% self-contained)
python <SKILL_DIR>/scripts/diorama_cli.py ingest "<query_or_path>" --cold-root <COLD_ARCHIVE_DIR> --scale 1/144 --process sla

# Project lifecycle
python <SKILL_DIR>/scripts/diorama_cli.py init <slug> --scale 1/144 --size 220x220x180 --theme hangar
python <SKILL_DIR>/scripts/diorama_cli.py preview <slug>
python <SKILL_DIR>/scripts/diorama_cli.py terrain <slug> --width 120 --depth 120 --height 24 --hollow
python <SKILL_DIR>/scripts/diorama_cli.py dfm <slug>
python <SKILL_DIR>/scripts/diorama_cli.py export <slug>
python <SKILL_DIR>/scripts/diorama_cli.py promote-part <slug> <part_name> --process sla
```

## References & Assets
- Aesthetics & GBWC/ORAZAKU Laws: [aesthetics-and-narrative.md](./references/aesthetics-and-narrative.md)
- 3D Print & Joinery Engineering Spec: [print-engineering-spec.md](./references/print-engineering-spec.md)
- Blender High-Realism Terrain Spec: [blender-terrain-spec.md](./references/blender-terrain-spec.md)
- Cold-to-Hot Asset Ingest Spec: [asset-ingest-spec.md](./references/asset-ingest-spec.md)
- Built-in Parametric Library Index: [catalog.json](./library/catalog.json)
