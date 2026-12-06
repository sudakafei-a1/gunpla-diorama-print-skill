# Headless Blender High-Realism Terrain & Battle-Damage Specification

Used when a scene includes organic rock slopes, artillery craters, rubble, or fractured reinforced concrete walls (`breach_defense` / `ruins_standoff` archetypes).

---

## 1. Interface-First Pipeline (Why We Never Freeze Forma)

Never feed 200k+ triangle displaced terrain meshes back into Forma for booleans. Instead, keep interfaces locked and run heavy organic processing inside **headless Blender + `trimesh`/`manifold3d`**:

1. **Forma Side (`[FDM]` Base & Wall Frame)**:
   - Model the crisp hard-surface base and wall framing in Forma with a **recessed step-lip pocket** (`depth = 4–6 mm`) where the organic terrain/breach block will sit.
   - Insert standard alignment pin sockets on the pocket floor/walls if large, or flat glue seating with overlapping perimeter skirt.
2. **Blender Side (`library/terrain/blender_terrain_template.py`)**:
   - Generate the rock/crater/concrete block matching exact `width × depth × height (mm)` from `project.json`.
   - **Mask & Lock**: Protect the bottom (`Z = 0`) and outer mating skirt edges via vertex groups so procedural noise (`Musgrave` / `Voronoi` / `Clouds` + crater falloff) **only displaces visible top and fractured surfaces**.
   - **Anti-Spike Voxel Remesh**: Remesh at `voxel_size = 0.14 mm` (within `0.12–0.18 mm` safe band) so thin jagged spikes `< 0.6 mm` are fused and eliminated before SLA support generation.
   - **Optional SLA Hollowing + Drain Holes**: When `--hollow` is enabled, solidify/boolean-hollow to `2.0–2.5 mm` wall thickness and punch bottom `Φ3.5 mm` drain holes on `Z = 0`.
   - **Controlled Decimate**: Decimate planar/low-detail regions cleanly down to `80k–200k` triangles.
3. **`trimesh` + `manifold3d` Post-Processing (`scripts/mesh_postprocess.py`)**:
   - Drop disconnected floating islands (`< 1%` of main volume).
   - Verify or repair `is_watertight` and `Z = 0` grounding via `manifold3d` ground-plane slice.
   - Compute exact volume (`cm³`) and estimated SLA resin (`1.15 g/cm³`) / FDM PLA (`1.24 g/cm³`) weight.
4. **Seam-Hiding Assembly**:
   - The SLA terrain/rubble edge slightly overhangs the Forma recessed pocket lip by `1.5–2.0 mm` so physical assembly completely hides FDM-to-SLA seam lines after painting.

---

## 2. Exposed Rebar Rule (Concrete Breach)

- For fractured concrete walls, embed exposed rebar rods into the SLA fracture piece with physical diameter `>= 0.9 mm` (for `1/144` or `1/100`) and ensure every bar is anchored at least `3 mm` deep into the concrete core (avoid floating free-hanging loops that trap uncured resin or snap during support removal).
