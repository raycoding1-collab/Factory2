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
        glare.inputs["Quality"].default_value = "High"
    if "Threshold" in glare.inputs:
        glare.inputs["Threshold"].default_value = float(comp_cfg["glare_threshold"])
    if "Strength" in glare.inputs:
        glare.inputs["Strength"].default_value = 0.22
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = 0.72
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])

    # 2. Very subtle lateral chromatic aberration at frame edges
    lens = tree.nodes.new("CompositorNodeLensdist")
    lens.location = (0, 0)
    if "Distortion" in lens.inputs:
        lens.inputs["Distortion"].default_value = 0.0
    if "Dispersion" in lens.inputs:
        lens.inputs["Dispersion"].default_value = float(comp_cfg["ca_dispersion"])
    if "Fit" in lens.inputs:
        lens.inputs["Fit"].default_value = True
    tree.links.new(glare.outputs["Image"], lens.inputs["Image"])

    # 3. Subtle optical vignette (radial falloff at corners)
    ell = tree.nodes.new("CompositorNodeEllipseMask")
    ell.location = (-300, -320)
    if "Size" in ell.inputs:
        ell.inputs["Size"].default_value = (0.88, 0.88)
    elif hasattr(ell, "width"):
        ell.width = 0.88
        ell.height = 0.88

    blur = tree.nodes.new("CompositorNodeBlur")
    blur.location = (-80, -320)
    if "Type" in blur.inputs:
        blur.inputs["Type"].default_value = "Gaussian"
    elif hasattr(blur, "filter_type"):
        blur.filter_type = "GAUSS"
    if "Size" in blur.inputs:
        blur.inputs["Size"].default_value = (260.0, 260.0)
    elif hasattr(blur, "size_x"):
        blur.size_x = 260
        blur.size_y = 260
    tree.links.new(ell.outputs["Mask"], blur.inputs["Image"])

    # Mix original with darkened edges using blurred ellipse mask
    vig_strength = float(comp_cfg["vignette_strength"])
    map_vig = tree.nodes.new("ShaderNodeMapRange")
    map_vig.location = (120, -320)
    map_vig.inputs["To Min"].default_value = 1.0 - vig_strength
    map_vig.inputs["To Max"].default_value = 1.0
    tree.links.new(blur.outputs["Image"], map_vig.inputs["Value"])

    mix_vig = tree.nodes.new("ShaderNodeMix")
    mix_vig.data_type = "RGBA"
    mix_vig.blend_type = "MULTIPLY"
    mix_vig.location = (320, 0)
    mix_vig.inputs["Factor"].default_value = 1.0
    tree.links.new(lens.outputs["Image"], mix_vig.inputs["A"])
    tree.links.new(map_vig.outputs["Result"], mix_vig.inputs["B"])

    out = tree.nodes.new("NodeGroupOutput")
    out.location = (580, 0)
    tree.links.new(mix_vig.outputs["Result"], out.inputs["Image"])

    return tree
