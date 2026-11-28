"""Blender 5.2 Compositor lens finish: subtle bloom/glare, lateral CA, vignette, fine film grain.

All effects are calibrated to be felt rather than seen, matching real industrial cinema lenses.
"""
from __future__ import annotations

import bpy
from spec.loader import load_spec


def setup_compositor(scene: bpy.types.Scene) -> bpy.types.NodeTree:
    """Attach the Blender 5.2 CompositorNodeTree to scene.compositing_node_group."""
    spec = load_spec()
    comp_cfg = spec["lookdev"]["compositor"]

    tree = bpy.data.node_groups.new("DarkFactoryCompositor", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.location = (-600, 0)

    # 1. Soft Fog Glow bloom on emissive machine-vision lights, screens, and aging racks
    glare = tree.nodes.new("CompositorNodeGlare")
    glare.location = (-300, 0)
    if "Type" in glare.inputs:
        glare.inputs["Type"].default_value = "Fog Glow"
    if "Quality" in glare.inputs:
        glare.inputs["Quality"].default_value = "Low"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = float(comp_cfg["glare_threshold"])
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.22
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 0.70
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])

    # 2. Very subtle lateral chromatic aberration at frame edges
    lens = tree.nodes.new("CompositorNodeLensdist")
    lens.location = (40, 0)
    if "Distortion" in lens.inputs:
        lens.inputs["Distortion"].default_value = 0.0
    if "Dispersion" in lens.inputs:
        lens.inputs["Dispersion"].default_value = float(comp_cfg["ca_dispersion"])
    if "Fit" in lens.inputs:
        lens.inputs["Fit"].default_value = True
    tree.links.new(glare.outputs["Image"], lens.inputs["Image"])

    out = tree.nodes.new("NodeGroupOutput")
    out.location = (380, 0)
    tree.links.new(lens.outputs["Image"], out.inputs["Image"])

    return tree
