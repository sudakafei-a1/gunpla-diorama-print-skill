"""Headless Blender high-realism 3D-printable terrain & crater generator.

Generates a rock/crater/fractured-concrete SLA-ready block with:
  - Locked flat Z=0 bottom & outer mating skirt (clean edge alignment)
  - Procedural noise displacement on top/visible surface only
  - Anti-spike Voxel Remesh (0.12-0.18 mm) to eliminate fragile thin blades
  - Optional SLA hollowing (2.0-2.5 mm wall) + hidden bottom drain holes (Phi 3.5 mm)
  - Decimation to target triangle budget (80k-200k faces)

Run headless:
  blender --background --python blender_terrain_template.py -- --width 120 --depth 120 --height 26 --hollow --out terrain.stl
"""

import argparse
import math
import sys
import bpy
import bmesh


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--width", type=float, default=120.0)
    p.add_argument("--depth", type=float, default=120.0)
    p.add_argument("--height", type=float, default=24.0)
    p.add_argument("--crater-depth", type=float, default=10.0)
    p.add_argument("--crater-radius", type=float, default=28.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--voxel-mm", type=float, default=0.16)
    p.add_argument("--hollow", action="store_true")
    p.add_argument("--wall", type=float, default=2.2)
    p.add_argument("--drain-d", type=float, default=3.5)
    p.add_argument("--target-faces", type=int, default=150000)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_mm_scene():
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.001


def create_base_block(w, d, h, sub_x=96, sub_y=96):
    bm = bmesh.new()
    # Grid top + extruded solid down to Z=0 so bottom and outer rim remain locked
    bmesh.ops.create_grid(bm, x_segments=sub_x, y_segments=sub_y, size=0.5)
    for v in bm.verts:
        v.co.x *= w
        v.co.y *= d
        v.co.z = h

    top_verts = list(bm.verts)
    boundary_edges = [e for e in bm.edges if e.is_boundary]
    ret = bmesh.ops.extrude_edge_only(bm, edges=boundary_edges)
    skirt_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in skirt_verts:
        v.co.z = 0.0
    skirt_edges = [
        e for e in bm.edges
        if all(v in skirt_verts for v in e.verts)
    ]
    bmesh.ops.contextual_create(bm, geom=skirt_edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("TerrainBase")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Terrain", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj, len(top_verts)


def sculpt_crater_and_mask(obj, w, d, h, crater_depth, crater_r, seed):
    # Deterministic crater depression + raised ejecta rim + locked outer border mask
    vg = obj.vertex_groups.new(name="TopSculpt")
    cx = 0.08 * w * math.sin(seed * 1.7)
    cy = 0.08 * d * math.cos(seed * 2.3)
    margin = min(w, d) * 0.06

    for idx, v in enumerate(obj.data.vertices):
        if v.co.z < h * 0.5:
            continue
        dx = min(abs(v.co.x + w * 0.5), abs(w * 0.5 - v.co.x))
        dy = min(abs(v.co.y + d * 0.5), abs(d * 0.5 - v.co.y))
        edge_dist = min(dx, dy)
        border_w = max(0.0, min(1.0, (edge_dist - 1.5) / max(margin, 2.0)))

        r = math.hypot(v.co.x - cx, v.co.y - cy)
        if r < crater_r:
            t = r / max(crater_r, 1e-3)
            bowl = -crater_depth * (1.0 - t * t)
            v.co.z = max(4.0, v.co.z + bowl * border_w)
        elif r < crater_r * 1.55:
            t = (r - crater_r) / (crater_r * 0.55)
            rim = crater_depth * 0.35 * math.sin(t * math.pi)
            v.co.z += rim * border_w

        if border_w > 0.0:
            vg.add([idx], border_w, "REPLACE")


def apply_displacement(obj, seed):
    tex1 = bpy.data.textures.new("RockMacro", type="VORONOI")
    tex1.noise_scale = 14.0
    tex1.distance_metric = "DISTANCE_SQUARED"
    mod1 = obj.modifiers.new("DisplaceMacro", type="DISPLACE")
    mod1.texture = tex1
    mod1.vertex_group = "TopSculpt"
    mod1.strength = 6.5
    mod1.mid_level = 0.35

    tex2 = bpy.data.textures.new("RockDetail", type="CLOUDS")
    tex2.noise_scale = 3.8 + (seed % 5) * 0.3
    tex2.noise_depth = 4
    mod2 = obj.modifiers.new("DisplaceDetail", type="DISPLACE")
    mod2.texture = tex2
    mod2.vertex_group = "TopSculpt"
    mod2.strength = 2.4
    mod2.mid_level = 0.5

    for mod in (mod1, mod2):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def voxel_remesh_and_flatten_bottom(obj, voxel_mm):
    # Use a reasonable floor so memory stays bounded on large tiles while preventing thin spikes
    safe_voxel = max(0.14, min(voxel_mm, 0.35))
    rem = obj.modifiers.new("VoxelRemesh", type="REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = safe_voxel
    rem.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier=rem.name)

    # Ensure strictly flat Z=0 bottom
    for v in obj.data.vertices:
        if v.co.z < 0.15:
            v.co.z = 0.0


def hollow_and_drain(obj, w, d, wall, drain_d):
    # Inner offset duplicate + boolean difference for clean SLA shell + 2 bottom drain holes
    inner = obj.copy()
    inner.data = obj.data.copy()
    bpy.context.collection.objects.link(inner)

    bpy.context.view_layer.objects.active = inner
    solid = inner.modifiers.new("ShrinkOffset", type="DISPLACE")
    solid.strength = -abs(wall)
    solid.mid_level = 0.0
    bpy.ops.object.modifier_apply(modifier=solid.name)

    # Raise bottom of inner cavity so base plate has full wall thickness >= wall mm
    for v in inner.data.vertices:
        if v.co.z < wall:
            v.co.z = wall

    bool_mod = obj.modifiers.new("HollowCut", type="BOOLEAN")
    bool_mod.operation = "DIFFERENCE"
    bool_mod.solver = "MANIFOLD" if hasattr(bool_mod, "solver") else "EXACT"
    bool_mod.object = inner
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bool_mod.name)
    bpy.data.objects.remove(inner, do_unlink=True)

    # Punch 2 bottom drain holes on Z=0
    for sx in (-w * 0.22, w * 0.22):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=24, radius=drain_d * 0.5, depth=wall * 3.0, location=(sx, 0.0, wall * 0.5)
        )
        cutter = bpy.context.active_object
        b_drain = obj.modifiers.new("DrainCut", type="BOOLEAN")
        b_drain.operation = "DIFFERENCE"
        b_drain.object = cutter
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=b_drain.name)
        bpy.data.objects.remove(cutter, do_unlink=True)


def decimate_if_needed(obj, target_faces):
    tri_count = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
    if tri_count > target_faces > 0:
        tri_mod = obj.modifiers.new("Triangulate", type="TRIANGULATE")
        bpy.ops.object.modifier_apply(modifier=tri_mod.name)
        dec = obj.modifiers.new("Decimate", type="DECIMATE")
        dec.ratio = max(0.05, float(target_faces) / float(len(obj.data.polygons)))
        bpy.ops.object.modifier_apply(modifier=dec.name)


def export_stl(obj, out_path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if hasattr(bpy.ops.wm, "stl_export"):
        bpy.ops.wm.stl_export(filepath=out_path, export_selected_objects=True, ascii_format=False)
    else:
        bpy.ops.export_mesh.stl(filepath=out_path, use_selection=True, ascii=False)


def main():
    args = parse_args()
    clear_scene()
    set_mm_scene()
    obj, _ = create_base_block(args.width, args.depth, args.height)
    sculpt_crater_and_mask(obj, args.width, args.depth, args.height, args.crater_depth, args.crater_radius, args.seed)
    apply_displacement(obj, args.seed)
    voxel_remesh_and_flatten_bottom(obj, args.voxel_mm)
    if args.hollow:
        hollow_and_drain(obj, args.width, args.depth, args.wall, args.drain_d)
    decimate_if_needed(obj, args.target_faces)
    export_stl(obj, args.out)
    print(f"BLENDER_TERRAIN_OK faces={len(obj.data.polygons)} out={args.out}")


if __name__ == "__main__":
    main()
