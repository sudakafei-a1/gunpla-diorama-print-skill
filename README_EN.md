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
python skills/gunpla-diorama-print/scripts/diorama_cli.py detect
python skills/gunpla-diorama-print/scripts/diorama_cli.py calib
python skills/gunpla-diorama-print/scripts/diorama_cli.py init rx78_bay --scale 1/144 --size 220x220x180 --theme hangar
python skills/gunpla-diorama-print/scripts/diorama_cli.py preview rx78_bay
python skills/gunpla-diorama-print/scripts/diorama_cli.py terrain rx78_bay --width 120 --depth 120 --height 24 --hollow
python skills/gunpla-diorama-print/scripts/diorama_cli.py dfm rx78_bay
python skills/gunpla-diorama-print/scripts/diorama_cli.py export rx78_bay
```

---

## License

- **Upstream components**: [`wrong-nebula/forma`](https://github.com/wrong-nebula/forma) (including `forma` and `forma-print`) is licensed under **GPLv3**. Other third-party tools such as Blender, trimesh, manifold, F3D, and UVtools remain under their own original open-source licenses. This repository invokes those upstream programs only as external commands; no upstream source code has been copied, linked, or embedded.
- **This repository**: All Skill documentation, specifications, original `.forma` templates, and Python orchestration scripts in this repository are released under the **[MIT License](./LICENSE)**. The MIT scope covers only these bundled materials; it does not include any third-party or copyrighted mesh assets, and does not change the licensing obligations of the upstream GPLv3 components.
