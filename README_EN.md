# Gunpla Diorama 3D-Print Agent Skill (`gunpla-diorama-print`)

[中文版说明](./README.md)

An end-to-end **Agent Skill** for **AI Coding Agents (Antigravity / Claude Code / Cursor)** to design, validate, and export competition-grade **3D-printable Gunpla dioramas**.

Built around a **Frozen Narrative Moment** workflow inspired by **GBWC / ORAZAKU** judging criteria and master modelers (Takuji Yamada, WildRiver Naoto Arakawa, Hajime Katoki, NAOKI), it unifies **Forma + `forma-print` + headless Blender + `trimesh`/`manifold3d` + F3D + UVtools** into one reproducible pipeline.

---

## Showcase (Rendered from Built-in Original Templates)

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/hangar_quad_preview.png" alt="Forma 4-View Hangar Preview" /><br/>
      <sub><b>Forma Zero-GPU Quad Preview</b> (with <code>_proxy</code> MS silhouette &amp; UC colors)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/hangar_f3d_ssao.png" alt="F3D SSAO Hangar Preview" /><br/>
      <sub><b>F3D Headless SSAO Render</b> (check layered armor relief &amp; massing)</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./assets/catapult_quad_preview.png" alt="Catapult Deck Module" /><br/>
      <sub><b>Battleship Catapult Module</b> (half-retracted blast shield narrative pose)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./assets/hangar_fdm_heatmap.png" alt="forma-print DFM Heatmap" /><br/>
      <sub><b><code>forma-print</code> DFM Diagnostic Heatmap</b> (wall thickness, overhangs, bed contact)</sub>
    </td>
  </tr>
</table>

---

## 5-in-1 Integrated Pipeline

1. **Forma (Pure-Rust Parametric Hard-Surface CAD)**: Millisecond watertight armor walls, `1–2 mm` independent layered color-separation plates, `45°` overhang-safe trusses, alignment pins, and default `3.5 mm` underside hidden LED wire channels.
2. **Headless Blender + `trimesh` / `manifold3d`**: Locked `Z=0` base & mating skirts, procedural noise displacement for craters/rock/fractured concrete, anti-spike Voxel Remesh (`0.14–0.18 mm`), parameterized SLA hollowing (`2.0–2.5 mm` wall + bottom `Φ3.5 mm` drain holes), floating-debris cleanup, and filament/resin mass estimation.
3. **F3D + Forma Render**: Instant 4-view PNGs, dimensioned SVG blueprints, and headless SSAO shaded renders.
4. **`forma-print`**: Separate `[FDM]` and `[SLA]` DFM checks, optimal bed orientation, and red/yellow/green diagnostic heatmaps.
5. **UVtools CLI**: Optional post-slice MSLA/DLP QA to detect islands and resin suction cups.

---

## Core Design Principles & Engineering Rules

1. **Narrative Moment First × Six Competition Laws**
   - Four built-in Gunpla narrative motifs: `launch_countdown`, `emergency_repair`, `breach_defense`, and `ruins_standoff`.
   - Rule-of-thirds asymmetric offset, leading-line composition, 60–70% clean angled-armor negative space against 30–40% localized high-density mechanical focus, plus at least two human-scale anchors (e.g. 1.1 m railings, access ladders).
   - **Printability red line**: Use independent `1.0–2.0 mm` layered armor plates instead of fragile micro-engraved lines; leave flat, bordered areas for decals or masking paint; avoid raised relief text smaller than `4 mm`.
2. **Dual-Track FDM + SLA Splitting × Scale-Locked Physical Floors**
   - **`[FDM]`**: Large bases, blast walls, main frames, and catapult decks; supports generic presets such as `compact_180`, `standard_220`, and `large_256`.
   - **`[SLA]`**: Rails, ladders, mechanical arms, pipes, high-realism rock, craters, and exposed-rebar fracture sections.
   - **Joinery rule**: Large structural parts use independent alignment pins (Gate 1 adjustable clearance, built-in 5-minute tolerance calibration card); small detail parts use flat glue faces directly.
3. **Separated Hot Library vs. Cold Archive (`_library/`)**
   - Use `scan-cold` / `ingest` to deduplicate and clean assets from an optional read-only cold archive by `STL > GLB > OBJ > BLEND > FBX`. All assets live in the hot workspace as self-contained `.stl` files plus F3D thumbnails and `catalog.json`, with no dependency on the original cold archive paths.

---

## Quick Installation

1. **Install the Skill**:
   - **Antigravity**: Copy `skills/gunpla-diorama-print/` to `~/.gemini/config/skills/gunpla-diorama-print/`.
   - **Claude Code / Cursor**: Copy `skills/gunpla-diorama-print/` to `.agents/skills/gunpla-diorama-print/` (or your global skills folder).
2. **Install Core Engines (`forma` & `forma-print`)**:
   ```bash
   git clone https://github.com/wrong-nebula/forma.git
   cd forma
   cargo install --path crates/forma-cli --locked
   cargo install --path crates/forma-print --locked
   ```
3. **Create Isolated Python 3.12 Environment**:
   ```bash
   uv venv --python 3.12 ~/GunplaDiorama/.venv
   uv pip install --python ~/GunplaDiorama/.venv/Scripts/python.exe trimesh manifold3d numpy networkx
   ```
4. **Optional Tools**: Install `Blender`, `F3D`, `UVtools`, and `7-Zip` (the CLI gracefully degrades if any optional tool is absent).
5. **Environment Variables (Optional)**:
   - `GUNPLA_WORKSPACE` (default: `~/GunplaDiorama`)
   - `GUNPLA_COLD_ARCHIVE` (optional read-only raw model archive path)

---

## Quickstart CLI

```bash
# 1. Detect local tools and refresh config/tools.json
python skills/gunpla-diorama-print/scripts/diorama_cli.py detect

# 2. Generate a 5-minute pin tolerance calibration card (+0.15 / +0.20 / +0.25 / +0.30 mm)
python skills/gunpla-diorama-print/scripts/diorama_cli.py calib

# 3. Index the optional read-only cold archive (deduplicated, ad-filtered)
python skills/gunpla-diorama-print/scripts/diorama_cli.py scan-cold --root <COLD_ARCHIVE_DIR>

# 4. Ingest an asset or pack into the self-contained hot library
python skills/gunpla-diorama-print/scripts/diorama_cli.py ingest "<query_or_path>" \
  --cold-root <COLD_ARCHIVE_DIR> --scale 1/144 --process sla

# 5. Initialize a 1/144 hangar scene (Gate 1)
python skills/gunpla-diorama-print/scripts/diorama_cli.py init rx78_bay \
  --scale 1/144 --size 220x220x180 --theme hangar

# 6. Generate 4-view preview, SVG blueprint, and F3D SSAO review render (Gate 2)
python skills/gunpla-diorama-print/scripts/diorama_cli.py preview rx78_bay

# 7. Optional: generate a hollowed high-realism SLA terrain/crater block
python skills/gunpla-diorama-print/scripts/diorama_cli.py terrain rx78_bay \
  --width 120 --depth 120 --height 24 --hollow

# 8. Run dual-track FDM/SLA DFM audit and heatmaps (Gate 3)
python skills/gunpla-diorama-print/scripts/diorama_cli.py dfm rx78_bay

# 9. Promote a reviewed part into the reusable hot library
python skills/gunpla-diorama-print/scripts/diorama_cli.py promote-part rx78_bay <part_name> --process sla

# 10. Export dual-format FDM/SLA (.3mf + per-part .stl) and BOM.md
python skills/gunpla-diorama-print/scripts/diorama_cli.py export rx78_bay

# 11. Optional post-slice SLA QA with UVtools
python skills/gunpla-diorama-print/scripts/diorama_cli.py check-resin <slice_file>
```

---

## Directory Structure

```text
gunpla-diorama-print-skill/
├── assets/                                  # Original template renders and DFM heatmap examples
├── skills/gunpla-diorama-print/
│   ├── SKILL.md                             # Agent skill entry point and 3-Gate workflow
│   ├── references/                          # Aesthetics, print engineering, terrain, asset ingest specs
│   ├── library/                             # Built-in parametric .forma templates and Blender terrain scripts
│   └── scripts/                             # detect_tools / mesh_postprocess / diorama_cli
├── README.md
├── README_EN.md
└── LICENSE                                  # MIT License
```

---

## License

- **Upstream components**: [`wrong-nebula/forma`](https://github.com/wrong-nebula/forma) (including `forma` and `forma-print`) is licensed under **GPLv3**. Other third-party tools such as Blender, trimesh, manifold, F3D, and UVtools remain under their own original open-source licenses. This repository invokes those upstream programs only as external commands; no upstream source code has been copied, linked, or embedded.
- **This repository**: All Skill documentation, specifications, original `.forma` templates, and Python orchestration scripts in this repository are released under the **[MIT License](./LICENSE)**. The MIT scope covers only these bundled materials; it does not include any third-party or copyrighted mesh assets, and does not change the licensing obligations of the upstream GPLv3 components.
