"""Unified CLI orchestrator for the gunpla-diorama-print workflow.

Coordinates:
  - Forma (`forma.exe`)
  - forma-print (`forma-print.exe`)
  - Headless Blender (`blender.exe`) + `mesh_postprocess.py` (`trimesh` + `manifold3d`)
  - F3D (`f3d.exe`) for SSAO previews
  - UVtools (`UVtoolsCmd.exe` / `UVtools.exe`) for SLA slice QA
  - 7-Zip (`7z.exe`) for cold-archive `.rar` extraction from an optional read-only archive directory
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from detect_tools import CONFIG_PATH, WORKSPACE_ROOT, COLD_ARCHIVE_ROOT, HOT_LIBRARY_ROOT, detect_all

SKILL_DIR = Path(__file__).resolve().parent.parent
LIBRARY_DIR = SKILL_DIR / "library"
PROJECTS_DIR = WORKSPACE_ROOT / "projects"
CALIB_DIR = WORKSPACE_ROOT / "calibration"

EXT_PRIORITY = [".stl", ".glb", ".obj", ".blend", ".fbx"]
IGNORED_EXTS = {
    ".max", ".c4d", ".skp", ".dwg", ".dxf", ".3ds", ".dae", ".usdz", ".mtl", ".skb", ".txt"
}
PROMO_PATTERNS = ("promo", "advertisement", "ad_banner")


def load_config():
    if not CONFIG_PATH.is_file():
        return detect_all()
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def run_cmd(cmd, cwd=None, check=True):
    proc = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(str(c) for c in cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def parse_scale(scale_str: str) -> float:
    s = scale_str.strip()
    if "/" in s:
        a, b = s.split("/", 1)
        return float(a) / float(b)
    if ":" in s:
        a, b = s.split(":", 1)
        return float(a) / float(b)
    return float(s)


def parse_size(size_str: str):
    parts = [float(x) for x in size_str.lower().replace("*", "x").split("x")]
    if len(parts) != 3:
        raise ValueError(f"Expected WxDxH in mm (e.g. 220x220x180), got {size_str}")
    return parts


def render_f3d(cfg, mesh_path: Path, out_png: Path):
    f3d = cfg["tools"].get("f3d")
    if not f3d or not Path(f3d).is_file():
        return False, "f3d not installed"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        f3d,
        str(mesh_path),
        "--output", str(out_png),
        "--resolution", "1024,768",
        "--ambient-occlusion",
        "--grid=false",
        "--axis=false",
        "--no-background",
    ]
    proc = run_cmd(cmd, check=False)
    if proc.returncode == 0 and out_png.is_file():
        return True, str(out_png)
    return False, proc.stderr.strip() or proc.stdout.strip()


def run_postprocess(cfg, mesh_path: Path, **kwargs):
    venv_py = cfg["tools"].get("venv_python")
    if not venv_py or not Path(venv_py).is_file():
        return None
    script = Path(__file__).resolve().parent / "mesh_postprocess.py"
    cmd = [venv_py, str(script), str(mesh_path), "--json"]
    if kwargs.get("out"):
        cmd += ["--out", str(kwargs["out"])]
    if kwargs.get("scale") is not None:
        cmd += ["--scale", str(kwargs["scale"])]
    if kwargs.get("target_height_mm") is not None:
        cmd += ["--target-height-mm", str(kwargs["target_height_mm"])]
    if kwargs.get("ground_z0"):
        cmd.append("--ground-z0")
    if kwargs.get("center_xy"):
        cmd.append("--center-xy")
    if kwargs.get("drop_floating") is not None:
        cmd += ["--drop-floating", str(kwargs["drop_floating"])]
    if kwargs.get("ensure_manifold"):
        cmd.append("--ensure-manifold")
    proc = run_cmd(cmd, check=True)
    return json.loads(proc.stdout)


def cmd_detect(args):
    cfg = detect_all()
    print(f"=== Toolchain Detection ({CONFIG_PATH}) ===")
    for k, v in cfg["tools"].items():
        status = "OK" if v else "MISSING"
        print(f"  {k:<12} [{status}] {v or '-'}")


def cmd_calib(args):
    cfg = load_config()
    forma = cfg["tools"]["forma"]
    forma_print = cfg["tools"].get("forma_print")
    CALIB_DIR.mkdir(parents=True, exist_ok=True)
    src = LIBRARY_DIR / "connectors" / "tolerance_card.forma"
    out_stl = CALIB_DIR / "tolerance_card.stl"
    out_3mf = CALIB_DIR / "tolerance_card.3mf"
    out_png = CALIB_DIR / "tolerance_card.png"

    run_cmd([forma, "eval", "--strict", "--scene", "--out", out_stl, "--render", out_png, src])
    run_cmd([forma, "eval", "--strict", "--scene", "--out", out_3mf, src])

    if forma_print:
        preset_id = cfg["printer_presets"]["fdm"]["large_256"]["forma_print_id"]
        proc = run_cmd(
            [forma_print, "check", str(src), "--printer", preset_id, "--material", "PLA", "--unit", "mm", "--json"],
            check=False,
        )
        (CALIB_DIR / "tolerance_card_dfm.json").write_text(proc.stdout or proc.stderr, encoding="utf-8")

    print(f"Calibration card ready in {CALIB_DIR}:")
    print(f"  - {out_stl}")
    print(f"  - {out_3mf}")
    print(f"  - {out_png}")


def is_promo_or_ignored(path: Path) -> bool:
    low_str = str(path).lower()
    if any(p.lower() in low_str for p in PROMO_PATTERNS):
        return True
    ext = path.suffix.lower()
    if ext in IGNORED_EXTS:
        return True
    if ext in {".jpg", ".jpeg", ".png"} and re.match(r"^photo_202\d-", path.name.lower()):
        return True
    return False


def cmd_scan_cold(args):
    cfg = load_config()
    cfg_cold = cfg.get("cold_archive_root") or ""
    root = Path(args.root).expanduser() if args.root else (COLD_ARCHIVE_ROOT or (Path(cfg_cold) if cfg_cold else None))
    if not root or not root.is_dir():
        raise FileNotFoundError(
            "Cold archive directory not configured or not found. "
            "Pass --root <path> or set the GUNPLA_COLD_ARCHIVE environment variable."
        )

    candidates_by_stem = {}
    archives = []
    preview_images = []
    skipped_count = 0

    for f in root.rglob("*"):
        if not f.is_file():
            continue
        if is_promo_or_ignored(f):
            skipped_count += 1
            continue
        ext = f.suffix.lower()
        rel = str(f.relative_to(root))
        if ext in {".zip", ".rar"}:
            archives.append({"relpath": rel, "ext": ext, "bytes": f.stat().st_size})
        elif ext in EXT_PRIORITY:
            key = str(f.with_suffix("").relative_to(root))
            rank = EXT_PRIORITY.index(ext)
            prev = candidates_by_stem.get(key)
            if prev is None or rank < prev["rank"]:
                candidates_by_stem[key] = {
                    "stem": key,
                    "ext": ext,
                    "rank": rank,
                    "relpath": rel,
                    "bytes": f.stat().st_size,
                }
        elif ext in {".jpg", ".jpeg", ".png"}:
            preview_images.append({"relpath": rel, "bytes": f.stat().st_size})

    models = sorted(
        [{k: v for k, v in item.items() if k != "rank"} for item in candidates_by_stem.values()],
        key=lambda x: x["relpath"],
    )
    index_data = {
        "schema_version": "1.0",
        "cold_archive_root": str(root),
        "priority_order": EXT_PRIORITY,
        "summary": {
            "deduplicated_loose_models": len(models),
            "archives": len(archives),
            "reference_images": len(preview_images),
            "ignored_or_promo_files": skipped_count,
        },
        "models": models,
        "archives": sorted(archives, key=lambda x: x["relpath"]),
        "reference_images": sorted(preview_images, key=lambda x: x["relpath"]),
    }

    out_path = HOT_LIBRARY_ROOT / "cold_index.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(index_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(index_data["summary"], indent=2, ensure_ascii=False))
    print(f"Cold index written to {out_path}")


def build_starter_forma(project_meta: dict) -> str:
    w, d, h = project_meta["size_mm"]
    ms_h = project_meta["ms_height_mm"]
    ms_w = round(ms_h * 0.56, 1)
    ms_d = round(ms_h * 0.34, 1)
    pin_clear = project_meta["pin_clearance_mm"]
    sock_r = round((6.0 + pin_clear) / 2.0, 3)

    base_h = 14.0
    wall_h = round(max(h, ms_h * 1.18), 1)
    wall_t = 14.0
    # Rule-of-thirds MS offset (~1/6 from center toward front-left or center-right) + 15-deg yaw
    ms_x = round(-w * 0.10, 1)
    ms_y = round(-d * 0.08, 1)

    theme = project_meta["theme"]
    if theme == "catapult":
        return f"""units("mm")

# Narrative: {project_meta['narrative_moment']}
# Scale: {project_meta['scale']} | Size: {w}x{d}x{h} mm | Theme: catapult

_wire_x = box({round(w - 28.0, 1)}, 6.0, 3.6, at=(0, 0, 1.7))
_wire_y = box(6.0, {round(d / 2 + 2.0, 1)}, 3.6, at=(0, {round(d / 4 + 0.5, 1)}, 1.7))
_rail_l = box({round(w - 18.0, 1)}, 8.0, 3.0, at=(0, -24.0, {base_h - 1.0}))
_rail_r = box({round(w - 18.0, 1)}, 8.0, 3.0, at=(0, 24.0, {base_h - 1.0}))
_sock = cyl({sock_r}, 10.0, segs=32, axis=x)

catapult_base_fdm = box({w}, {d}, {base_h}, z0=0)
  | bevel(vertical, 3.0, segs=1)
  | cut(_wire_x)
  | cut(_wire_y)
  | cut(_rail_l)
  | cut(_rail_r)
  | cut(_sock, at=[({round(w / 2 - 4.5, 2)}, -40.0, {base_h / 2}), ({round(w / 2 - 4.5, 2)}, 40.0, {base_h / 2})])
  | mat("uc_deck_slate", color=(0.42, 0.46, 0.52), roughness=0.52)

_shield_panel = box(8.0, {round(min(d * 0.52, 84.0), 1)}, 42.0, z0=0)
  | bevel(top_rim, 1.5, segs=1)
  | rot(0, -32, 0)
  | move({round(-w * 0.28, 1)}, 0, {base_h - 1.0})
_shield_base = box(14.0, {round(min(d * 0.52, 84.0), 1)}, 4.0, at=({round(-w * 0.28, 1)}, 0, {base_h + 1.5}))
blast_shield_fdm = _shield_base
  | add(_shield_panel)
  | cut(box(30.0, {round(min(d * 0.58, 92.0), 1)}, 18.0, at=({round(-w * 0.28, 1)}, 0, {base_h - 9.0})))
  | mat("uc_armor_gray", color=(0.76, 0.78, 0.81), roughness=0.55)

# SLA human-scale handrail & foot clamps (pure flat glue bottoms)
_clamp = box(18.0, 7.4, 6.0, z0={base_h - 2.5}) | bevel(top_rim, 1.2, segs=1)
foot_clamp_l_sla = _clamp | move({ms_x}, -24.0, 0) | mat("hazard_yellow", color=(0.88, 0.66, 0.14), roughness=0.42)
foot_clamp_r_sla = _clamp | move({ms_x}, 24.0, 0) | mat("hazard_yellow", color=(0.88, 0.66, 0.14), roughness=0.42)

_post = cyl(0.55, 7.6, segs=12, z0={base_h})
_top_rail = box(60.0, 0.95, 0.95, at=(0, {round(-d * 0.42, 1)}, {base_h + 7.1}))
_mid_rail = box(60.0, 0.95, 0.95, at=(0, {round(-d * 0.42, 1)}, {base_h + 3.8}))
handrail_sla = _top_rail
  | add(_mid_rail)
  | add(_post, at=[(-26.0, {round(-d * 0.42, 1)}, 0), (-9.0, {round(-d * 0.42, 1)}, 0), (9.0, {round(-d * 0.42, 1)}, 0), (26.0, {round(-d * 0.42, 1)}, 0)])
  | mat("hazard_yellow", color=(0.88, 0.66, 0.14), roughness=0.42)

# Gate 2 MS silhouette proxy (excluded from print exports via '_' prefix)
_proxy_ms = box({ms_w}, {ms_d}, {ms_h}, z0={base_h})
  | rot(0, 0, -15)
  | move({ms_x}, {ms_y}, 0)
  | mat("ms_proxy", color=(0.25, 0.72, 0.95), alpha=0.28)
"""

    # Default hangar / breach / ruins architectural starter
    return f"""units("mm")

# Narrative: {project_meta['narrative_moment']}
# Scale: {project_meta['scale']} | Size: {w}x{d}x{h} mm | Theme: {theme}

_wire_x = box({round(w - 28.0, 1)}, 6.0, 3.6, at=(0, 0, 1.7))
_wire_y = box(6.0, {round(d / 2 + 2.0, 1)}, 3.6, at=(0, {round(d / 4 + 0.5, 1)}, 1.7))
_trench = box({round(w * 0.55, 1)}, 22.0, 3.2, at=(0, {round(-d * 0.15, 1)}, {base_h - 1.2}))
_sock = cyl({sock_r}, 10.0, segs=32, axis=y)

hangar_base_fdm = box({w}, {d}, {base_h}, z0=0)
  | bevel(vertical, 3.0, segs=1)
  | cut(_wire_x)
  | cut(_wire_y)
  | cut(_trench)
  | cut(_sock, at=[({round(-w * 0.25, 1)}, {round(d / 2 - 4.5, 2)}, {base_h / 2}), ({round(w * 0.25, 1)}, {round(d / 2 - 4.5, 2)}, {base_h / 2})])
  | mat("uc_armor_gray", color=(0.76, 0.78, 0.81), roughness=0.55)

_rib = box(10.0, 6.0, {round(wall_h - base_h - 14.0, 1)}) | bevel(vertical, 2.0, segs=1)
_back_rib = box(8.0, 4.0, {round(wall_h - base_h - 16.0, 1)})
back_wall_fdm = box({round(w * 0.78, 1)}, {wall_t}, {round(wall_h - base_h, 1)}, z0={base_h})
  | move(0, {round(d / 2 - wall_t / 2 - 4.0, 1)}, 0)
  | bevel(top_rim, 2.0, segs=1)
  | add(_rib, at=[({round(-w * 0.30, 1)}, {round(d / 2 - wall_t - 6.0, 1)}, {round((wall_h + base_h) / 2, 1)}), ({round(w * 0.30, 1)}, {round(d / 2 - wall_t - 6.0, 1)}, {round((wall_h + base_h) / 2, 1)})])
  | add(_back_rib, at=[({round(-w * 0.22, 1)}, {round(d / 2 - 2.5, 1)}, {round((wall_h + base_h) / 2, 1)}), ({round(w * 0.22, 1)}, {round(d / 2 - 2.5, 1)}, {round((wall_h + base_h) / 2, 1)})])
  | mat("uc_armor_gray", color=(0.76, 0.78, 0.81), roughness=0.55)

# Secondary 2.0 mm layered armor overlay plate with flat framed decal zone (pure flat glue back)
armor_plate_sla = box({round(w * 0.42, 1)}, 2.0, {round((wall_h - base_h) * 0.44, 1)}, z0={round(base_h + (wall_h - base_h) * 0.30, 1)})
  | move(0, {round(d / 2 - wall_t - 5.0, 1)}, 0)
  | bevel(outer_rim, 0.7, segs=1)
  | mat("uc_slate_plate", color=(0.42, 0.46, 0.52), roughness=0.50)

# Human-scale anchor catwalk + handrail (SLA, pure flat glue base)
_cw_y = {round(d / 2 - wall_t - 13.0, 1)}
_cw_z = {round(base_h + (wall_h - base_h) * 0.22, 1)}
_post = cyl(0.55, 7.6, segs=12, z0=_cw_z + 2.0)
catwalk_sla = box(64.0, 16.0, 2.0, z0=_cw_z)
  | move({round(w * 0.16, 1)}, _cw_y, 0)
  | add(_post, at=[({round(w * 0.16 - 26.0, 1)}, _cw_y - 7.0, 0), ({round(w * 0.16 - 9.0, 1)}, _cw_y - 7.0, 0), ({round(w * 0.16 + 9.0, 1)}, _cw_y - 7.0, 0), ({round(w * 0.16 + 26.0, 1)}, _cw_y - 7.0, 0)])
  | add(box(60.0, 0.95, 0.95, at=({round(w * 0.16, 1)}, _cw_y - 7.0, _cw_z + 9.1)))
  | add(box(60.0, 0.95, 0.95, at=({round(w * 0.16, 1)}, _cw_y - 7.0, _cw_z + 5.8)))
  | mat("hazard_yellow", color=(0.88, 0.66, 0.14), roughness=0.42)

# Gate 2 MS silhouette proxy (excluded from print exports via '_' prefix)
_proxy_ms = box({ms_w}, {ms_d}, {ms_h}, z0={base_h})
  | rot(0, 0, -15)
  | move({ms_x}, {ms_y}, 0)
  | mat("ms_proxy", color=(0.25, 0.72, 0.95), alpha=0.28)
"""


def cmd_init(args):
    proj_dir = PROJECTS_DIR / args.slug
    for sub in ("src", "preview", "dfm", "export/fdm", "export/sla"):
        (proj_dir / sub).mkdir(parents=True, exist_ok=True)

    w, d, h = parse_size(args.size)
    scale_factor = parse_scale(args.scale)
    ms_h = args.ms_height if args.ms_height else round(18000.0 * scale_factor, 1)

    meta = {
        "schema_version": "1.0",
        "slug": args.slug,
        "theme": args.theme,
        "narrative_moment": args.narrative,
        "scale": args.scale,
        "size_mm": [w, d, h],
        "ms_height_mm": ms_h,
        "fdm_preset": args.fdm_preset,
        "sla_preset": args.sla_preset,
        "pin_clearance_mm": args.pin_clearance,
        "part_overrides": {},
    }
    (proj_dir / "project.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    scene_path = proj_dir / "src" / "scene.forma"
    if not scene_path.is_file() or args.force:
        scene_path.write_text(build_starter_forma(meta), encoding="utf-8")

    print(f"Initialized project at {proj_dir}")
    print(f"  scene: {scene_path}")


def get_scene_parts(forma_exe: str, scene_forma: Path):
    proc = run_cmd([forma_exe, "eval", "--strict", "--scene", "--json", str(scene_forma)])
    data = json.loads(proc.stdout)
    raw_parts = data.get("parts", {})
    if isinstance(raw_parts, dict):
        parts = list(raw_parts.keys())
    else:
        parts = [p["name"] if isinstance(p, dict) else str(p) for p in raw_parts]
    return parts, data


def classify_part(name: str, meta: dict) -> str:
    overrides = meta.get("part_overrides", {})
    if name in overrides:
        return overrides[name]
    low = name.lower()
    if low.endswith("_sla") or low.startswith("sla_"):
        return "sla"
    return "fdm"


def cmd_preview(args):
    cfg = load_config()
    forma = cfg["tools"]["forma"]
    proj_dir = PROJECTS_DIR / args.slug
    scene_forma = proj_dir / "src" / "scene.forma"
    preview_dir = proj_dir / "preview"
    preview_dir.mkdir(parents=True, exist_ok=True)

    quad_png = preview_dir / "quad_preview.png"
    blueprint_svg = preview_dir / "blueprint.svg"
    scene_glb = preview_dir / "scene_preview.glb"

    run_cmd([
        forma, "eval", "--strict", "--critique", "--scene",
        "--out", scene_glb,
        "--render", quad_png,
        "--draw", blueprint_svg,
        scene_forma,
    ])
    print(f"Forma preview: {quad_png}")
    print(f"Blueprint SVG: {blueprint_svg}")

    f3d_png = preview_dir / "f3d_ssao.png"
    ok, msg = render_f3d(cfg, scene_glb, f3d_png)
    if ok:
        print(f"F3D SSAO preview: {f3d_png}")
    else:
        print(f"F3D preview skipped ({msg})")


def cmd_terrain(args):
    cfg = load_config()
    blender = cfg["tools"].get("blender")
    if not blender or not Path(blender).is_file():
        raise RuntimeError("Blender is not configured in tools.json. Install Blender or run detect.")

    proj_dir = PROJECTS_DIR / args.slug
    src_dir = proj_dir / "src"
    preview_dir = proj_dir / "preview"
    export_sla = proj_dir / "export" / "sla"
    src_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)
    export_sla.mkdir(parents=True, exist_ok=True)

    raw_stl = src_dir / "terrain_raw.stl"
    clean_stl = export_sla / "terrain_sla.stl"
    tmpl = LIBRARY_DIR / "terrain" / "blender_terrain_template.py"

    cmd = [
        blender, "--background", "--python", str(tmpl), "--",
        "--width", str(args.width),
        "--depth", str(args.depth),
        "--height", str(args.height),
        "--crater-depth", str(args.crater_depth),
        "--seed", str(args.seed),
        "--wall", str(args.wall),
        "--drain-d", str(args.drain_d),
        "--out", str(raw_stl),
    ]
    if args.hollow:
        cmd.append("--hollow")

    run_cmd(cmd)
    stats = run_postprocess(
        cfg, raw_stl,
        out=clean_stl,
        ground_z0=True,
        center_xy=True,
        drop_floating=0.01,
        ensure_manifold=True,
    )
    (src_dir / "terrain_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    f3d_png = preview_dir / "terrain_f3d.png"
    ok, msg = render_f3d(cfg, clean_stl, f3d_png)
    print(json.dumps(stats, indent=2))
    print(f"Terrain STL: {clean_stl}")
    if ok:
        print(f"Terrain F3D preview: {f3d_png}")
    else:
        print(f"Terrain F3D preview skipped ({msg})")


def build_filtered_forma(src_forma: Path, remove_parts: list) -> str:
    text = src_forma.read_text(encoding="utf-8")
    lines = [text, ""]
    for p in remove_parts:
        lines.append(f'del("{p}")')
    return "\n".join(lines) + "\n"


def cmd_dfm(args):
    cfg = load_config()
    forma = cfg["tools"]["forma"]
    forma_print = cfg["tools"].get("forma_print")
    if not forma_print:
        raise RuntimeError("forma-print is not available. Run detect first.")

    proj_dir = PROJECTS_DIR / args.slug
    meta = json.loads((proj_dir / "project.json").read_text(encoding="utf-8"))
    scene_forma = proj_dir / "src" / "scene.forma"
    dfm_dir = proj_dir / "dfm"
    dfm_dir.mkdir(parents=True, exist_ok=True)

    parts, _ = get_scene_parts(forma, scene_forma)
    groups = {"fdm": [], "sla": []}
    for p in parts:
        groups[classify_part(p, meta)].append(p)

    # Also check any standalone terrain_sla.stl generated by Blender
    terrain_stl = proj_dir / "export" / "sla" / "terrain_sla.stl"

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for proc_name, proc_parts in groups.items():
            if not proc_parts:
                continue
            preset_key = args.fdm_preset or meta.get("fdm_preset", "large_256") if proc_name == "fdm" else (args.sla_preset or meta.get("sla_preset", "resin_10in"))
            printer_id = cfg["printer_presets"][proc_name][preset_key]["forma_print_id"]
            mat_id = cfg["default_materials"][proc_name]

            other = [p for p in parts if p not in proc_parts]
            sub_forma = td_path / f"{proc_name}.forma"
            sub_forma.write_text(build_filtered_forma(scene_forma, other), encoding="utf-8")

            heatmap_png = dfm_dir / f"{proc_name}_heatmap.png"
            chk = run_cmd([
                forma_print, "check", str(sub_forma),
                "--printer", printer_id, "--material", mat_id,
                "--unit", "mm", "--heatmap", str(heatmap_png), "--json",
            ], check=False)
            (dfm_dir / f"{proc_name}_dfm.json").write_text(chk.stdout or chk.stderr, encoding="utf-8")
            print(f"[{proc_name.upper()}] DFM report -> {dfm_dir / f'{proc_name}_dfm.json'} (exit={chk.returncode})")
            if heatmap_png.is_file():
                print(f"[{proc_name.upper()}] Heatmap    -> {heatmap_png}")

            ori = run_cmd([
                forma_print, "orient", str(sub_forma),
                "--printer", printer_id, "--material", mat_id, "--unit", "mm", "--json",
            ], check=False)
            (dfm_dir / f"{proc_name}_orient.json").write_text(ori.stdout or ori.stderr, encoding="utf-8")

        if terrain_stl.is_file():
            sla_preset = args.sla_preset or meta.get("sla_preset", "resin_10in")
            printer_id = cfg["printer_presets"]["sla"][sla_preset]["forma_print_id"]
            hm_t = dfm_dir / "terrain_sla_heatmap.png"
            chk_t = run_cmd([
                forma_print, "check", str(terrain_stl),
                "--printer", printer_id, "--material", "RESIN_TOUGH",
                "--unit", "mm", "--heatmap", str(hm_t), "--json",
            ], check=False)
            (dfm_dir / "terrain_sla_dfm.json").write_text(chk_t.stdout or chk_t.stderr, encoding="utf-8")
            print(f"[SLA TERRAIN] DFM report -> {dfm_dir / 'terrain_sla_dfm.json'} (exit={chk_t.returncode})")


def cmd_export(args):
    cfg = load_config()
    forma = cfg["tools"]["forma"]
    forma_print = cfg["tools"].get("forma_print")

    proj_dir = PROJECTS_DIR / args.slug
    meta = json.loads((proj_dir / "project.json").read_text(encoding="utf-8"))
    scene_forma = proj_dir / "src" / "scene.forma"
    parts, _ = get_scene_parts(forma, scene_forma)

    groups = {"fdm": [], "sla": []}
    for p in parts:
        groups[classify_part(p, meta)].append(p)

    bom_rows = []
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for proc_name, proc_parts in groups.items():
            out_dir = proj_dir / "export" / proc_name
            out_dir.mkdir(parents=True, exist_ok=True)
            if not proc_parts:
                continue

            # Combined multi-object .3mf
            other = [p for p in parts if p not in proc_parts]
            sub_forma = td_path / f"{proc_name}_all.forma"
            sub_forma.write_text(build_filtered_forma(scene_forma, other), encoding="utf-8")
            comb_3mf = out_dir / f"combined_{proc_name}.3mf"

            if forma_print:
                preset_key = meta.get("fdm_preset", "large_256") if proc_name == "fdm" else meta.get("sla_preset", "resin_10in")
                printer_id = cfg["printer_presets"][proc_name][preset_key]["forma_print_id"]
                mat_id = cfg["default_materials"][proc_name]
                run_cmd([forma_print, "export", str(sub_forma), "--out", str(comb_3mf), "--printer", printer_id, "--material", mat_id, "--unit", "mm"])
            else:
                run_cmd([forma, "eval", "--strict", "--scene", "--out", comb_3mf, sub_forma])

            # Per-part individual .stl
            for part_name in proc_parts:
                p_other = [p for p in parts if p != part_name]
                p_forma = td_path / f"{part_name}.forma"
                p_forma.write_text(build_filtered_forma(scene_forma, p_other), encoding="utf-8")
                p_stl = out_dir / f"{part_name}.stl"
                run_cmd([forma, "eval", "--strict", "--scene", "--out", p_stl, p_forma])
                stats = run_postprocess(cfg, p_stl) or {}
                mass = stats.get("est_pla_grams") if proc_name == "fdm" else stats.get("est_resin_grams")
                bom_rows.append({
                    "part": part_name,
                    "process": proc_name.upper(),
                    "size_mm": stats.get("size_mm", []),
                    "watertight": stats.get("watertight", True),
                    "mass_g": mass,
                    "file": f"export/{proc_name}/{part_name}.stl",
                })

    # Include terrain_sla.stl if present
    terrain_stl = proj_dir / "export" / "sla" / "terrain_sla.stl"
    if terrain_stl.is_file():
        stats = run_postprocess(cfg, terrain_stl) or {}
        bom_rows.append({
            "part": "terrain_sla",
            "process": "SLA",
            "size_mm": stats.get("size_mm", []),
            "watertight": stats.get("watertight", True),
            "mass_g": stats.get("est_resin_grams"),
            "file": "export/sla/terrain_sla.stl",
        })

    # Write BOM.md
    bom_lines = [
        f"# Gunpla Diorama BOM — `{meta['slug']}`",
        "",
        f"- **Narrative Moment**: {meta['narrative_moment']}",
        f"- **Scale**: `{meta['scale']}` | **Scene Envelope**: `{meta['size_mm']}` mm",
        f"- **Pin Clearance**: `{meta['pin_clearance_mm']}` mm (standard `Φ6.0 mm` independent alignment pins for large structural parts; pure flat glue faces for small SLA details)",
        "",
        "| Part | Process | Size (mm) | Watertight | Est. Mass (g) | File |",
        "| :--- | :---: | :--- | :---: | :---: | :--- |",
    ]
    for r in bom_rows:
        bom_lines.append(
            f"| `{r['part']}` | **{r['process']}** | `{r['size_mm']}` | `{r['watertight']}` | `{r['mass_g']}` | `{r['file']}` |"
        )
    bom_path = proj_dir / "BOM.md"
    bom_path.write_text("\n".join(bom_lines) + "\n", encoding="utf-8")
    print(f"Export complete. BOM written to {bom_path}")


def cmd_check_resin(args):
    cfg = load_config()
    uvtools = cfg["tools"].get("uvtools")
    if not uvtools or not Path(uvtools).is_file():
        raise RuntimeError("UVtools is not configured in tools.json.")
    slice_path = Path(args.slice_file)
    if not slice_path.is_file():
        raise FileNotFoundError(slice_path)
    out_file = slice_path.with_suffix(".uvtools_checked" + slice_path.suffix)
    proc = run_cmd([uvtools, "run", str(slice_path), "FindIslands", "FindSuctionCups", "--dummy", "-o", str(out_file)], check=False)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr)


def convert_mesh_via_blender(blender: str, src: Path, dst_stl: Path):
    py_code = f"""
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = {repr(src.suffix.lower())}
p = {repr(str(src))}
if ext == '.blend':
    bpy.ops.wm.open_mainfile(filepath=p)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=p)
elif ext == '.obj':
    bpy.ops.wm.obj_import(filepath=p)
elif ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=p)
bpy.ops.object.select_all(action='DESELECT')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
    o.select_set(True)
if meshes:
    bpy.context.view_layer.objects.active = meshes[0]
if hasattr(bpy.ops.wm, 'stl_export'):
    bpy.ops.wm.stl_export(filepath={repr(str(dst_stl))}, export_selected_objects=True, ascii_format=False)
else:
    bpy.ops.export_mesh.stl(filepath={repr(str(dst_stl))}, use_selection=True, ascii=False)
"""
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(py_code)
        script_path = Path(tf.name)
    try:
        run_cmd([blender, "--background", "--python", str(script_path)])
    finally:
        script_path.unlink(missing_ok=True)


def register_hot_asset(cfg, asset_id: str, name: str, category: str, process: str, scale_str: str, stl_src: Path, thumb_src: Path = None):
    HOT_LIBRARY_ROOT.mkdir(parents=True, exist_ok=True)
    model_dir = HOT_LIBRARY_ROOT / "models" / asset_id
    thumb_dir = HOT_LIBRARY_ROOT / "thumbs"
    model_dir.mkdir(parents=True, exist_ok=True)
    thumb_dir.mkdir(parents=True, exist_ok=True)

    dst_stl = model_dir / f"{asset_id}.stl"
    shutil.copy2(stl_src, dst_stl)
    stats = run_postprocess(cfg, dst_stl) or {}

    dst_thumb = thumb_dir / f"{asset_id}.png"
    if thumb_src and thumb_src.is_file():
        shutil.copy2(thumb_src, dst_thumb)
    else:
        ok, _ = render_f3d(cfg, dst_stl, dst_thumb)
        if not ok:
            dst_thumb = None

    cat_path = HOT_LIBRARY_ROOT / "catalog.json"
    if cat_path.is_file():
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
    else:
        cat = {"schema_version": "1.0", "items": []}

    entry = {
        "id": asset_id,
        "name": name,
        "category": category,
        "process": process,
        "scale": scale_str,
        "size_mm": stats.get("size_mm", []),
        "watertight": stats.get("watertight", True),
        "mesh_relpath": f"models/{asset_id}/{asset_id}.stl",
        "thumb_relpath": f"thumbs/{asset_id}.png" if dst_thumb else None,
    }
    cat["items"] = [i for i in cat["items"] if i["id"] != asset_id] + [entry]
    cat_path.write_text(json.dumps(cat, indent=2, ensure_ascii=False), encoding="utf-8")
    return entry


def cmd_ingest(args):
    cfg = load_config()
    cfg_cold = cfg.get("cold_archive_root") or ""
    cold_root = (
        Path(args.cold_root).expanduser()
        if getattr(args, "cold_root", None)
        else (COLD_ARCHIVE_ROOT or (Path(cfg_cold) if cfg_cold else None))
    )
    raw_path = Path(args.query)
    selected = []
    if raw_path.is_file():
        selected = [raw_path]
    else:
        if not cold_root:
            raise FileNotFoundError("Pass a local file path or configure --cold-root / GUNPLA_COLD_ARCHIVE.")
        cold_idx_path = HOT_LIBRARY_ROOT / "cold_index.json"
        if not cold_idx_path.is_file():
            cmd_scan_cold(argparse.Namespace(root=str(cold_root)))
        cold_idx = json.loads(cold_idx_path.read_text(encoding="utf-8"))
        q = args.query.lower()
        matches_models = [cold_root / m["relpath"] for m in cold_idx["models"] if q in m["relpath"].lower()]
        matches_archives = [cold_root / a["relpath"] for a in cold_idx["archives"] if q in a["relpath"].lower()]
        selected = (matches_models + matches_archives)[: args.limit]

    if not selected:
        raise FileNotFoundError(f"No matching asset or archive in {cold_root} for query '{args.query}'")

    scale_factor = parse_scale(args.scale)
    blender = cfg["tools"].get("blender")
    sevenzip = cfg["tools"].get("sevenzip")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        extracted_candidates = []
        for item in selected:
            ext = item.suffix.lower()
            if ext == ".zip":
                ex_dir = td_path / item.stem
                with zipfile.ZipFile(item, "r") as zf:
                    zf.extractall(ex_dir)
                extracted_candidates.extend([p for p in ex_dir.rglob("*") if p.is_file() and not is_promo_or_ignored(p)])
            elif ext == ".rar":
                if not sevenzip:
                    raise RuntimeError("7-Zip (7z.exe) is required to extract .rar packs.")
                ex_dir = td_path / item.stem
                ex_dir.mkdir(parents=True, exist_ok=True)
                run_cmd([sevenzip, "x", "-y", f"-o{ex_dir}", str(item)])
                extracted_candidates.extend([p for p in ex_dir.rglob("*") if p.is_file() and not is_promo_or_ignored(p)])
            else:
                extracted_candidates.append(item)

        # Deduplicate extracted files by stem priority STL > GLB > OBJ > BLEND > FBX
        dedup = {}
        for f in extracted_candidates:
            ext = f.suffix.lower()
            if ext not in EXT_PRIORITY:
                continue
            rank = EXT_PRIORITY.index(ext)
            key = f.stem.lower()
            if key not in dedup or rank < dedup[key][0]:
                dedup[key] = (rank, f)

        ingested = []
        for _, (_, src_file) in list(dedup.items())[: args.limit]:
            asset_id = re.sub(r"[^a-zA-Z0-9_-]+", "_", src_file.stem).strip("_").lower()
            work_stl = td_path / f"{asset_id}_raw.stl"
            clean_stl = td_path / f"{asset_id}_clean.stl"

            if src_file.suffix.lower() in {".blend", ".fbx"}:
                if not blender:
                    print(f"Skipping {src_file.name} (Blender required for {src_file.suffix})")
                    continue
                convert_mesh_via_blender(blender, src_file, work_stl)
            else:
                work_stl = src_file

            run_postprocess(
                cfg, work_stl,
                out=clean_stl,
                scale=1.0 if args.target_height_mm else (scale_factor * 1000.0 if args.assume_meters else 1.0),
                target_height_mm=args.target_height_mm,
                ground_z0=True,
                center_xy=True,
                drop_floating=0.01,
                ensure_manifold=True,
            )
            entry = register_hot_asset(cfg, asset_id, src_file.stem, args.category, args.process, args.scale, clean_stl)
            ingested.append(entry)

        print(json.dumps(ingested, indent=2, ensure_ascii=False))


def cmd_promote_part(args):
    cfg = load_config()
    proj_dir = PROJECTS_DIR / args.slug
    stl_path = proj_dir / "export" / args.process / f"{args.part_name}.stl"
    if not stl_path.is_file():
        raise FileNotFoundError(f"Exported part STL not found: {stl_path} (run export first)")
    meta = json.loads((proj_dir / "project.json").read_text(encoding="utf-8"))
    asset_id = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{args.slug}_{args.part_name}").strip("_").lower()
    entry = register_hot_asset(cfg, asset_id, args.part_name, args.category, args.process, meta["scale"], stl_path)
    print(json.dumps(entry, indent=2, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(prog="diorama_cli")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("detect")

    p_scan = sub.add_parser("scan-cold")
    p_scan.add_argument("--root", default=None)

    sub.add_parser("calib")

    p_init = sub.add_parser("init")
    p_init.add_argument("slug")
    p_init.add_argument("--scale", default="1/144")
    p_init.add_argument("--size", default="220x220x180")
    p_init.add_argument("--theme", choices=["hangar", "catapult", "breach", "ruins"], default="hangar")
    p_init.add_argument("--narrative", default="Frozen narrative moment inside a Federation hangar.")
    p_init.add_argument("--ms-height", type=float, default=None)
    p_init.add_argument("--fdm-preset", default="large_256")
    p_init.add_argument("--sla-preset", default="resin_10in")
    p_init.add_argument("--pin-clearance", type=float, default=0.25)
    p_init.add_argument("--force", action="store_true")

    p_prev = sub.add_parser("preview")
    p_prev.add_argument("slug")

    p_ter = sub.add_parser("terrain")
    p_ter.add_argument("slug")
    p_ter.add_argument("--width", type=float, default=120.0)
    p_ter.add_argument("--depth", type=float, default=120.0)
    p_ter.add_argument("--height", type=float, default=24.0)
    p_ter.add_argument("--crater-depth", type=float, default=10.0)
    p_ter.add_argument("--seed", type=int, default=42)
    p_ter.add_argument("--hollow", action="store_true")
    p_ter.add_argument("--wall", type=float, default=2.2)
    p_ter.add_argument("--drain-d", type=float, default=3.5)

    p_dfm = sub.add_parser("dfm")
    p_dfm.add_argument("slug")
    p_dfm.add_argument("--fdm-preset", default=None)
    p_dfm.add_argument("--sla-preset", default=None)

    p_exp = sub.add_parser("export")
    p_exp.add_argument("slug")

    p_uv = sub.add_parser("check-resin")
    p_uv.add_argument("slice_file")

    p_ing = sub.add_parser("ingest")
    p_ing.add_argument("query")
    p_ing.add_argument("--cold-root", default=None)
    p_ing.add_argument("--scale", default="1/144")
    p_ing.add_argument("--target-height-mm", type=float, default=None)
    p_ing.add_argument("--assume-meters", action="store_true")
    p_ing.add_argument("--process", choices=["fdm", "sla"], default="sla")
    p_ing.add_argument("--category", default="props")
    p_ing.add_argument("--limit", type=int, default=5)

    p_pro = sub.add_parser("promote-part")
    p_pro.add_argument("slug")
    p_pro.add_argument("part_name")
    p_pro.add_argument("--process", choices=["fdm", "sla"], default="sla")
    p_pro.add_argument("--category", default="custom")

    args = p.parse_args()
    dispatch = {
        "detect": cmd_detect,
        "scan-cold": cmd_scan_cold,
        "calib": cmd_calib,
        "init": cmd_init,
        "preview": cmd_preview,
        "terrain": cmd_terrain,
        "dfm": cmd_dfm,
        "export": cmd_export,
        "check-resin": cmd_check_resin,
        "ingest": cmd_ingest,
        "promote-part": cmd_promote_part,
    }
    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
