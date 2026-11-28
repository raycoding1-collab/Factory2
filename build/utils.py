"""Blender mesh & scene utility primitives (all dimensions in metres, beveled edges)."""
from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def reset_scene() -> bpy.types.Scene:
    """Clear all objects, meshes, materials, and node groups for a clean procedural rebuild."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    return scene


def get_or_create_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_object(obj: bpy.types.Object, collection: bpy.types.Collection) -> bpy.types.Object:
    if obj.name not in collection.objects:
        collection.objects.link(obj)
    return obj


def set_material(obj: bpy.types.Object, mat: bpy.types.Material | None) -> None:
    if mat is None or obj.type != "MESH":
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def shade_auto_smooth(mesh: bpy.types.Mesh, smooth: bool = True) -> None:
    """Apply smooth shading cleanly across all polygons (Blender 5.x compatible)."""
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * n)
    mesh.update()


def make_beveled_box(
    name: str,
    size: tuple[float, float, float],
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.002,
    segments: int = 2,
    material: bpy.types.Material | None = None,
    collection: bpy.types.Collection | None = None,
    center_z: bool = True,
) -> bpy.types.Object:
    """Create a real-world beveled box mesh (no razor-sharp CG corners)."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if not center_z:
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.5 * sz), verts=bm.verts)

    max_bevel = min(sx, sy, sz) * 0.35
    b_amt = min(bevel, max_bevel)
    if b_amt > 1e-6 and segments > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=b_amt,
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    shade_auto_smooth(mesh, smooth=(segments >= 2))

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    set_material(obj, material)
    if collection is not None:
        link_object(obj, collection)
    return obj


def make_rounded_plate(
    name: str,
    length_x: float,
    width_y: float,
    thickness_z: float,
    corner_r: float,
    bevel_z: float = 0.0004,
    corner_segs: int = 8,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    material: bpy.types.Material | None = None,
    collection: bpy.types.Collection | None = None,
    center_z: bool = True,
) -> bpy.types.Object:
    """Create a rounded-rectangle plate (phone body, glass back, camera island, display)."""
    hx = 0.5 * length_x
    hy = 0.5 * width_y
    r = min(corner_r, hx * 0.95, hy * 0.95)
    bm = bmesh.new()

    pts = []
    corners = [
        (hx - r, hy - r, 0.0, math.pi * 0.5),
        (-hx + r, hy - r, math.pi * 0.5, math.pi),
        (-hx + r, -hy + r, math.pi, math.pi * 1.5),
        (hx - r, -hy + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cy, a0, a1 in corners:
        for k in range(corner_segs + 1):
            a = a0 + (a1 - a0) * (k / corner_segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    z0 = -0.5 * thickness_z if center_z else 0.0
    bottom_verts = [bm.verts.new((px, py, z0)) for px, py in pts]
    bm.faces.new(bottom_verts)
    bm.normal_update()

    ret = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    extruded_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0.0, 0.0, thickness_z), verts=extruded_verts)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    b_amt = min(bevel_z, thickness_z * 0.35)
    if b_amt > 1e-6:
        top_bot_edges = [
            e for e in bm.edges
            if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6
        ]
        if top_bot_edges:
            bmesh.ops.bevel(
                bm,
                geom=top_bot_edges,
                offset=b_amt,
                offset_type="OFFSET",
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    shade_auto_smooth(mesh, smooth=True)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    set_material(obj, material)
    if collection is not None:
        link_object(obj, collection)
    return obj


def make_cylinder(
    name: str,
    radius: float,
    depth: float,
    vertices: int = 24,
    bevel: float = 0.0005,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    material: bpy.types.Material | None = None,
    collection: bpy.types.Collection | None = None,
    center_z: bool = True,
) -> bpy.types.Object:
    """Create a chamfered cylinder mesh."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    if not center_z:
        bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.5 * depth), verts=bm.verts)

    b_amt = min(bevel, radius * 0.3, depth * 0.25)
    if b_amt > 1e-6:
        cap_edges = [
            e for e in bm.edges
            if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6
        ]
        if cap_edges:
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=b_amt,
                offset_type="OFFSET",
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    shade_auto_smooth(mesh, smooth=True)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    set_material(obj, material)
    if collection is not None:
        link_object(obj, collection)
    return obj


def make_tube_curve(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float,
    material: bpy.types.Material | None = None,
    collection: bpy.types.Collection | None = None,
    resolution: int = 10,
) -> bpy.types.Object:
    """Create a smooth 3D Bezier/NURBS tube for pneumatic hoses, cables, or adhesive beads."""
    crv = bpy.data.curves.new(name, type="CURVE")
    crv.dimensions = "3D"
    crv.resolution_u = resolution
    crv.bevel_depth = radius
    crv.bevel_resolution = 4

    spline = crv.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for i, (x, y, z) in enumerate(points):
        spline.points[i].co = (x, y, z, 1.0)
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(points))

    obj = bpy.data.objects.new(name, crv)
    if material is not None:
        crv.materials.append(material)
    if collection is not None:
        link_object(obj, collection)
    return obj


def make_empty(
    name: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.05
    obj.location = location
    obj.rotation_euler = rotation
    if parent is not None:
        obj.parent = parent
    if collection is not None:
        link_object(obj, collection)
    return obj


def make_uv_plane(
    name: str,
    width: float,
    height: float,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    material: bpy.types.Material | None = None,
    collection: bpy.types.Collection | None = None,
) -> bpy.types.Object:
    """Create a UV-mapped quad in the XY plane (useful for HMI screens, OLEDs, AF charts)."""
    bm = bmesh.new()
    hw, hh = 0.5 * width, 0.5 * height
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    face = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    set_material(obj, material)
    if collection is not None:
        link_object(obj, collection)
    return obj
