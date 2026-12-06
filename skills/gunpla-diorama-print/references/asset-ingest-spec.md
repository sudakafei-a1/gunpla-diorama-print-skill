# Cold-to-Hot Asset Library & Ingest Specification

## 1. Storage Separation & Deletion Safety

- **Cold Archive (Read-Only, Optional)**: Configured via `$GUNPLA_COLD_ARCHIVE` or `--root` / `--cold-root`. Never modify it, never write temp files inside it, and never store paths referencing the cold archive inside final projects or `_library/catalog.json`.
- **Hot Self-Contained Library**: `<WORKSPACE>/_library/` (default `~/GunplaDiorama/_library/`, customizable via `GUNPLA_WORKSPACE`)
  - `models/<asset_id>/` — normalized, watertight, `mm`-scaled mesh (`.stl` and/or `.forma`)
  - `thumbs/<asset_id>.png` — preview render (`f3d` or `forma render`)
  - `catalog.json` — self-contained metadata index (zero external cold-archive paths)
  - **Guarantee**: Once an asset is ingested into `<WORKSPACE>/_library/`, you can safely archive or delete the source cold folder with zero broken links.

---

## 2. Deduplication & Filtering Rules

When scanning (`scan-cold`) or extracting (`ingest`):

1. **Extension Priority (Highest Wins per Model Stem)**:
   `1. .stl  >  2. .glb  >  3. .obj  >  4. .blend  >  5. .fbx`
2. **Ignored Extensions (Never Index or Copy)**:
   `.max`, `.c4d`, `.skp`, `.dwg`, `.dxf`, `.3ds`, `.dae`, `.usdz`, `.mtl`, `.skb`, `.txt`
3. **Ad / Promo Junk Filter (Ignore Automatically)**:
   Skip any file or subfolder matching common promo patterns or `__MACOSX` junk.
4. **Archive Handling**:
   - `.zip` packs: extracted via Python `zipfile` into temporary scratch, deduplicated, cleaned, then scratch deleted.
   - `.rar` packs: extracted via `7z` (`7-Zip`) into temporary scratch, deduplicated, cleaned, then scratch deleted.

---

## 3. Normalization Pipeline on `ingest`

Every ingested mesh undergoes:
1. Convert `.blend` / `.fbx` / `.obj` / `.glb` to binary `.stl` (via `trimesh` or headless Blender if `.blend`/`.fbx`).
2. Scale to **millimeters (`mm`)** and target Gunpla scale (`--scale 1/144` etc., or explicit `--target-height-mm`).
3. Run `mesh_postprocess.py`: ground bottom at `Z = 0`, center XY at `(0, 0)`, drop tiny floating fragments, verify `watertight` via `manifold3d` (voxel-heal in Blender if non-manifold CG kitbash), compute volume & weight.
4. Render thumbnail to `<WORKSPACE>/_library/thumbs/<id>.png` via `f3d` (fallback: `forma render`).
5. Register entry in `<WORKSPACE>/_library/catalog.json` with `id`, `name`, `category`, `process` (`fdm` / `sla`), `scale`, `size_mm`, `watertight`, `mesh_relpath`, `thumb_relpath`.
