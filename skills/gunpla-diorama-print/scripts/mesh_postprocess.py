"""Mesh cleanup, manifold validation, grounding, and mass estimation via trimesh + manifold3d.

Intended to run inside the workspace Python 3.12 virtual environment (.venv).
"""

import argparse
import json
from pathlib import Path

import manifold3d
import numpy as np
import trimesh


PLA_DENSITY_G_CM3 = 1.24
RESIN_DENSITY_G_CM3 = 1.15


def load_single_mesh(path: Path) -> trimesh.Trimesh:
    loaded = trimesh.load(str(path), force="mesh")
    if isinstance(loaded, trimesh.Scene):
        meshes = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh)]
        if not meshes:
            raise ValueError(f"No triangle geometry found in {path}")
        return trimesh.util.concatenate(meshes)
    if not isinstance(loaded, trimesh.Trimesh):
        raise ValueError(f"Unsupported geometry type in {path}: {type(loaded)}")
    return loaded


def drop_tiny_components(mesh: trimesh.Trimesh, min_ratio: float) -> tuple[trimesh.Trimesh, int]:
    if min_ratio <= 0.0:
        return mesh, 0
    parts = mesh.split(only_watertight=False)
    if len(parts) <= 1:
        return mesh, 0
    scores = [max(abs(float(p.volume)), float(len(p.faces))) for p in parts]
    max_score = max(scores)
    kept = [p for p, s in zip(parts, scores) if s >= max_score * min_ratio]
    removed = len(parts) - len(kept)
    if not kept:
        kept = [parts[int(np.argmax(scores))]]
        removed = len(parts) - 1
    return trimesh.util.concatenate(kept), removed


def repair_with_manifold(mesh: trimesh.Trimesh) -> tuple[trimesh.Trimesh, bool]:
    """Attempt watertight manifold round-trip via manifold3d."""
    try:
        m_mesh = manifold3d.Mesh(
            vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
            tri_verts=np.asarray(mesh.faces, dtype=np.uint32),
        )
        m_mesh.merge()
        man = manifold3d.Manifold(m_mesh)
        if man.is_empty():
            return mesh, False
        out_m = man.to_mesh()
        repaired = trimesh.Trimesh(
            vertices=np.asarray(out_m.vert_properties)[:, :3],
            faces=np.asarray(out_m.tri_verts),
            process=True,
        )
        return repaired, bool(repaired.is_watertight)
    except Exception:
        trimesh.repair.fill_holes(mesh)
        trimesh.repair.fix_normals(mesh)
        return mesh, bool(mesh.is_watertight)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("--out", type=Path, default=None)
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--target-height-mm", type=float, default=None)
    p.add_argument("--ground-z0", action="store_true")
    p.add_argument("--center-xy", action="store_true")
    p.add_argument("--drop-floating", type=float, default=0.01)
    p.add_argument("--ensure-manifold", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    mesh = load_single_mesh(args.input)
    if args.scale != 1.0:
        mesh.apply_scale(args.scale)

    if args.target_height_mm is not None and args.target_height_mm > 0:
        bounds = mesh.bounds
        cur_h = float(bounds[1][2] - bounds[0][2])
        if cur_h > 1e-6:
            mesh.apply_scale(args.target_height_mm / cur_h)

    mesh, removed_islands = drop_tiny_components(mesh, args.drop_floating)

    manifold_healed = False
    if args.ensure_manifold and not mesh.is_watertight:
        mesh, manifold_healed = repair_with_manifold(mesh)

    if args.center_xy or args.ground_z0:
        bmin, bmax = mesh.bounds
        dx = -0.5 * (bmin[0] + bmax[0]) if args.center_xy else 0.0
        dy = -0.5 * (bmin[1] + bmax[1]) if args.center_xy else 0.0
        dz = -bmin[2] if args.ground_z0 else 0.0
        mesh.apply_translation([dx, dy, dz])

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        mesh.export(str(args.out))

    bmin, bmax = mesh.bounds
    size = (bmax - bmin).tolist()
    vol_mm3 = abs(float(mesh.volume)) if mesh.is_watertight else 0.0
    vol_cm3 = vol_mm3 / 1000.0

    report = {
        "input": str(args.input),
        "out": str(args.out) if args.out else None,
        "faces": int(len(mesh.faces)),
        "vertices": int(len(mesh.vertices)),
        "watertight": bool(mesh.is_watertight),
        "manifold_healed": manifold_healed,
        "removed_floating_islands": int(removed_islands),
        "bbox_min_mm": [round(float(x), 3) for x in bmin],
        "bbox_max_mm": [round(float(x), 3) for x in bmax],
        "size_mm": [round(float(x), 3) for x in size],
        "volume_cm3": round(vol_cm3, 3),
        "est_pla_grams": round(vol_cm3 * PLA_DENSITY_G_CM3, 2),
        "est_resin_grams": round(vol_cm3 * RESIN_DENSITY_G_CM3, 2),
    }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"faces={report['faces']} watertight={report['watertight']} "
            f"size_mm={report['size_mm']} vol_cm3={report['volume_cm3']} "
            f"PLA={report['est_pla_grams']}g Resin={report['est_resin_grams']}g"
        )


if __name__ == "__main__":
    main()
