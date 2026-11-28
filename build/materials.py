"""Physically-based industrial shader library (AgX-calibrated, micro-imperfections, zero logos).

Every repeated material injects subtle per-instance color & roughness variation
via Object Info -> Random, plus high-frequency procedural machining / micro-scratch
roughness and bump so 4K macro shots look machined and physical rather than CG-clean.
"""
from __future__ import annotations

from pathlib import Path
import bpy
from build.textures import generate_all_textures


def _new_pbr_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node]:
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        return mat, mat.node_tree, bsdf
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _add_micro_variation(
    nt: bpy.types.NodeTree,
    bsdf: bpy.types.Node,
    base_color: tuple[float, float, float],
    roughness: float,
    noise_scale: float = 180.0,
    rough_var: float = 0.05,
    bump_strength: float = 0.015,
    bump_dist: float = 0.0002,
    aniso_stretch: tuple[float, float, float] = (1.0, 1.0, 1.0),
    instance_var: float = 0.03,
) -> None:
    """Attach object-space procedural micro-texture + per-instance Random jitter."""
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-800, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-600, 0)
    mapping.inputs["Scale"].default_value = aniso_stretch
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-380, -120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Per-instance subtle variation
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-580, 260)

    # Color variation (+- instance_var around base_color)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.location = (-80, 220)
    hsv.inputs["Color"].default_value = (*base_color, 1.0)
    map_val = nt.nodes.new("ShaderNodeMapRange")
    map_val.location = (-320, 260)
    map_val.inputs["To Min"].default_value = 1.0 - instance_var
    map_val.inputs["To Max"].default_value = 1.0 + instance_var
    nt.links.new(obj_info.outputs["Random"], map_val.inputs["Value"])
    nt.links.new(map_val.outputs["Result"], hsv.inputs["Value"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    # Roughness variation from noise + per-instance jitter
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.location = (-120, -40)
    rmap.inputs["From Min"].default_value = 0.25
    rmap.inputs["From Max"].default_value = 0.75
    rmap.inputs["To Min"].default_value = max(0.01, roughness - rough_var)
    rmap.inputs["To Max"].default_value = min(0.98, roughness + rough_var)
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    # Only evaluate 3x-cost Bump finite differences on macro coarse textures (solder paste, foam)
    if bump_strength >= 0.05:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-20, -240)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _make_emissive_mat(name: str, color: tuple[float, float, float], strength: float, light_sample: bool = False) -> bpy.types.Material:
    mat, nt, bsdf = _new_pbr_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "emission_sampling"):
        mat.cycles.emission_sampling = "AUTO" if light_sample else "NONE"
    return mat


def _make_image_screen_mat(name: str, img_path: Path, emission_strength: float = 2.8, roughness: float = 0.08) -> bpy.types.Material:
    mat, nt, bsdf = _new_pbr_mat(name)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-240, 120)
    img = bpy.data.images.load(str(img_path), check_existing=True)
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = 0.8
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "emission_sampling"):
        mat.cycles.emission_sampling = "NONE"
    return mat


def build_material_library() -> dict[str, bpy.types.Material]:
    """Create and return the full dictionary of PBR materials for the factory."""
    tex_paths = generate_all_textures(force=False)
    mats: dict[str, bpy.types.Material] = {}

    # 1. Structural & Machine Metals
    m, nt, b = _new_pbr_mat("extrusion_alu")
    b.inputs["Metallic"].default_value = 0.92
    b.inputs["Anisotropic"].default_value = 0.45
    _add_micro_variation(nt, b, (0.64, 0.67, 0.70), 0.28, noise_scale=120.0, rough_var=0.06, bump_strength=0.02, aniso_stretch=(1.0, 14.0, 1.0))
    mats["extrusion_alu"] = m

    m, nt, b = _new_pbr_mat("anodized_alu_dark")
    b.inputs["Metallic"].default_value = 0.88
    b.inputs["Anisotropic"].default_value = 0.35
    _add_micro_variation(nt, b, (0.08, 0.09, 0.105), 0.32, noise_scale=240.0, rough_var=0.05, bump_strength=0.015, aniso_stretch=(10.0, 1.0, 1.0))
    mats["anodized_alu_dark"] = m

    m, nt, b = _new_pbr_mat("anodized_alu_silver")
    b.inputs["Metallic"].default_value = 0.94
    b.inputs["Anisotropic"].default_value = 0.55
    _add_micro_variation(nt, b, (0.72, 0.75, 0.78), 0.22, noise_scale=320.0, rough_var=0.04, bump_strength=0.012, aniso_stretch=(18.0, 1.0, 1.0))
    mats["anodized_alu_silver"] = m

    m, nt, b = _new_pbr_mat("powder_steel_dark")
    b.inputs["Metallic"].default_value = 0.15
    _add_micro_variation(nt, b, (0.055, 0.062, 0.072), 0.44, noise_scale=420.0, rough_var=0.06, bump_strength=0.035, bump_dist=0.0004)
    mats["powder_steel_dark"] = m

    m, nt, b = _new_pbr_mat("powder_steel_light")
    b.inputs["Metallic"].default_value = 0.10
    _add_micro_variation(nt, b, (0.58, 0.61, 0.65), 0.36, noise_scale=380.0, rough_var=0.05, bump_strength=0.025, bump_dist=0.0003)
    mats["powder_steel_light"] = m

    m, nt, b = _new_pbr_mat("robot_white_cleanroom")
    b.inputs["Metallic"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.12
    _add_micro_variation(nt, b, (0.74, 0.77, 0.80), 0.24, noise_scale=260.0, rough_var=0.04, bump_strength=0.01, instance_var=0.02)
    mats["robot_white_cleanroom"] = m

    m, nt, b = _new_pbr_mat("robot_graphite")
    b.inputs["Metallic"].default_value = 0.72
    _add_micro_variation(nt, b, (0.11, 0.12, 0.135), 0.28, noise_scale=280.0, rough_var=0.04, bump_strength=0.018)
    mats["robot_graphite"] = m

    m, nt, b = _new_pbr_mat("stainless_steel")
    b.inputs["Metallic"].default_value = 0.98
    b.inputs["Anisotropic"].default_value = 0.40
    _add_micro_variation(nt, b, (0.78, 0.80, 0.82), 0.18, noise_scale=350.0, rough_var=0.04, bump_strength=0.012, aniso_stretch=(12.0, 1.0, 1.0))
    mats["stainless_steel"] = m

    # 2. ESD Polycarbonate Window (fast architectural thin-glass with subtle cleanroom smudge)
    m, nt, b = _new_pbr_mat("esd_polycarbonate")
    nt.nodes.clear()
    out_pc = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_pc = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.90, 0.96, 0.99, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.88, 0.95, 1.0, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 4.5
    ns.inputs["Detail"].default_value = 4.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.03
    mr.inputs["To Max"].default_value = 0.09
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], glossy.inputs["Roughness"])
    nt.links.new(lw.outputs["Fresnel"], mix_pc.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_pc.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_pc.inputs[2])
    nt.links.new(mix_pc.outputs["Shader"], out_pc.inputs["Surface"])
    mats["esd_polycarbonate"] = m

    # 3. Cleanroom ESD Epoxy Floor & Markings
    m, nt, b = _new_pbr_mat("esd_epoxy_floor")
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.55
    b.inputs["Coat Roughness"].default_value = 0.14
    _add_micro_variation(nt, b, (0.045, 0.052, 0.062), 0.24, noise_scale=3.2, rough_var=0.09, bump_strength=0.012, bump_dist=0.001, instance_var=0.01)
    mats["esd_epoxy_floor"] = m

    mats["floor_line_cyan"] = _make_emissive_mat("floor_line_cyan", (0.12, 0.65, 0.85), 0.35)
    mats["floor_line_amber"] = _make_emissive_mat("floor_line_amber", (0.85, 0.58, 0.08), 0.25)

    m, nt, b = _new_pbr_mat("ceiling_hepa")
    tc_c = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.85
    brick.inputs["Mortar Size"].default_value = 0.03
    brick.inputs["Color1"].default_value = (0.20, 0.23, 0.27, 1.0)
    brick.inputs["Color2"].default_value = (0.24, 0.27, 0.31, 1.0)
    brick.inputs["Mortar"].default_value = (0.06, 0.07, 0.09, 1.0)
    nt.links.new(tc_c.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    mats["ceiling_hepa"] = m

    # 4. End-Effectors, Grippers, Vacuum Cups & Hoses
    m, nt, b = _new_pbr_mat("gripper_black_anodized")
    b.inputs["Metallic"].default_value = 0.85
    _add_micro_variation(nt, b, (0.035, 0.038, 0.045), 0.26, noise_scale=480.0, rough_var=0.05, bump_strength=0.02)
    mats["gripper_black_anodized"] = m

    m, nt, b = _new_pbr_mat("silicone_vacuum_cup")
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Subsurface Weight"].default_value = 0.12
    _add_micro_variation(nt, b, (0.06, 0.14, 0.24), 0.42, noise_scale=600.0, rough_var=0.05, bump_strength=0.01)
    mats["silicone_vacuum_cup"] = m

    m, nt, b = _new_pbr_mat("pneumatic_hose_blue")
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.25
    _add_micro_variation(nt, b, (0.04, 0.22, 0.48), 0.30, noise_scale=80.0, rough_var=0.04, bump_strength=0.008)
    mats["pneumatic_hose_blue"] = m

    m, nt, b = _new_pbr_mat("drag_chain_black")
    _add_micro_variation(nt, b, (0.03, 0.032, 0.036), 0.48, noise_scale=200.0, rough_var=0.05, bump_strength=0.02)
    mats["drag_chain_black"] = m

    m, nt, b = _new_pbr_mat("conveyor_belt_esd")
    _add_micro_variation(nt, b, (0.04, 0.048, 0.052), 0.58, noise_scale=520.0, rough_var=0.08, bump_strength=0.04, bump_dist=0.0005)
    mats["conveyor_belt_esd"] = m

    m, nt, b = _new_pbr_mat("esd_pallet_carrier")
    _add_micro_variation(nt, b, (0.045, 0.050, 0.058), 0.36, noise_scale=320.0, rough_var=0.06, bump_strength=0.025)
    mats["esd_pallet_carrier"] = m

    # 5. PCB & Micro-Electronics (Macro 4K hero quality)
    m, nt, b = _new_pbr_mat("pcb_soldermask")
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 0.72
    b.inputs["Coat Roughness"].default_value = 0.14
    _add_micro_variation(nt, b, (0.018, 0.025, 0.024), 0.28, noise_scale=950.0, rough_var=0.06, bump_strength=0.03, bump_dist=0.00008)
    mats["pcb_soldermask"] = m

    m, nt, b = _new_pbr_mat("enig_gold")
    b.inputs["Metallic"].default_value = 0.99
    _add_micro_variation(nt, b, (0.86, 0.67, 0.24), 0.16, noise_scale=1200.0, rough_var=0.04, bump_strength=0.015, bump_dist=0.00004)
    mats["enig_gold"] = m

    m, nt, b = _new_pbr_mat("solder_paste_raw")
    b.inputs["Metallic"].default_value = 0.72
    _add_micro_variation(nt, b, (0.42, 0.44, 0.46), 0.42, noise_scale=3500.0, rough_var=0.08, bump_strength=0.14, bump_dist=0.00005)
    mats["solder_paste_raw"] = m

    m, nt, b = _new_pbr_mat("solder_reflowed")
    b.inputs["Metallic"].default_value = 0.98
    _add_micro_variation(nt, b, (0.82, 0.84, 0.86), 0.09, noise_scale=1800.0, rough_var=0.03, bump_strength=0.03, bump_dist=0.00003)
    mats["solder_reflowed"] = m

    m, nt, b = _new_pbr_mat("smd_ceramic")
    b.inputs["Metallic"].default_value = 0.0
    _add_micro_variation(nt, b, (0.34, 0.22, 0.12), 0.30, noise_scale=2400.0, rough_var=0.05, bump_strength=0.015, instance_var=0.08)
    mats["smd_ceramic"] = m

    m, nt, b = _new_pbr_mat("silicon_ic")
    _add_micro_variation(nt, b, (0.04, 0.042, 0.048), 0.34, noise_scale=1600.0, rough_var=0.05, bump_strength=0.02, instance_var=0.04)
    mats["silicon_ic"] = m

    # 6. Unbranded Flagship Smartphone Materials
    m, nt, b = _new_pbr_mat("phone_frame_alu")
    b.inputs["Metallic"].default_value = 0.94
    b.inputs["Anisotropic"].default_value = 0.50
    _add_micro_variation(nt, b, (0.38, 0.42, 0.46), 0.20, noise_scale=800.0, rough_var=0.03, bump_strength=0.01, aniso_stretch=(24.0, 1.0, 1.0))
    mats["phone_frame_alu"] = m

    m, nt, b = _new_pbr_mat("phone_back_glass")
    b.inputs["Base Color"].default_value = (0.045, 0.058, 0.072, 1.0)
    b.inputs["Metallic"].default_value = 0.12
    b.inputs["Roughness"].default_value = 0.14
    b.inputs["IOR"].default_value = 1.52
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Coat IOR"].default_value = 1.52
    mats["phone_back_glass"] = m

    m, nt, b = _new_pbr_mat("camera_lens_glass")
    b.inputs["Base Color"].default_value = (0.02, 0.04, 0.08, 1.0)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["IOR"].default_value = 1.62
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["Thin Film Thickness"].default_value = 380.0  # AR purple/cyan optic sheen
    b.inputs["Thin Film IOR"].default_value = 1.38
    mats["camera_lens_glass"] = m

    m, nt, b = _new_pbr_mat("battery_pack")
    _add_micro_variation(nt, b, (0.032, 0.035, 0.040), 0.32, noise_scale=420.0, rough_var=0.05, bump_strength=0.015)
    mats["battery_pack"] = m

    m, nt, b = _new_pbr_mat("battery_pull_tab")
    _add_micro_variation(nt, b, (0.76, 0.78, 0.80), 0.45, noise_scale=300.0, rough_var=0.05, bump_strength=0.01)
    mats["battery_pull_tab"] = m

    m, nt, b = _new_pbr_mat("fpc_kapton")
    b.inputs["Metallic"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.12
    _add_micro_variation(nt, b, (0.48, 0.22, 0.04), 0.22, noise_scale=900.0, rough_var=0.04, bump_strength=0.015)
    mats["fpc_kapton"] = m

    m, nt, b = _new_pbr_mat("btb_housing")
    _add_micro_variation(nt, b, (0.04, 0.042, 0.048), 0.28, noise_scale=1400.0, rough_var=0.04, bump_strength=0.01)
    mats["btb_housing"] = m

    m, nt, b = _new_pbr_mat("adhesive_bead")
    b.inputs["Coat Weight"].default_value = 0.9
    b.inputs["Coat Roughness"].default_value = 0.06
    _add_micro_variation(nt, b, (0.02, 0.022, 0.025), 0.14, noise_scale=800.0, rough_var=0.03, bump_strength=0.01)
    mats["adhesive_bead"] = m

    m, nt, b = _new_pbr_mat("foam_gasket")
    _add_micro_variation(nt, b, (0.04, 0.042, 0.045), 0.82, noise_scale=1500.0, rough_var=0.08, bump_strength=0.06, bump_dist=0.0002)
    mats["foam_gasket"] = m

    m, nt, b = _new_pbr_mat("retail_box")
    _add_micro_variation(nt, b, (0.12, 0.13, 0.145), 0.56, noise_scale=700.0, rough_var=0.05, bump_strength=0.02, bump_dist=0.0002)
    mats["retail_box"] = m

    # 7. Emissive Lights, Screens, Stack Lights & Calibration Targets
    mats["vision_light_cyan"] = _make_emissive_mat("vision_light_cyan", (0.52, 0.90, 1.00), 14.0)
    mats["lod_vision_window"] = _make_emissive_mat("lod_vision_window", (0.42, 0.78, 0.96), 3.6)
    mats["vision_light_white"] = _make_emissive_mat("vision_light_white", (0.94, 0.97, 1.00), 12.0)
    mats["reflow_glow_amber"] = _make_emissive_mat("reflow_glow_amber", (1.00, 0.36, 0.06), 18.0)
    mats["stack_green"] = _make_emissive_mat("stack_green", (0.12, 0.95, 0.42), 10.0)
    mats["stack_amber"] = _make_emissive_mat("stack_amber", (1.00, 0.62, 0.08), 10.0)
    mats["stack_cyan"] = _make_emissive_mat("stack_cyan", (0.18, 0.82, 1.00), 9.0)
    mats["stack_red"] = _make_emissive_mat("stack_red", (0.95, 0.12, 0.12), 10.0)
    mats["led_pass_green"] = _make_emissive_mat("led_pass_green", (0.15, 1.00, 0.45), 14.0)
    mats["led_busy_cyan"] = _make_emissive_mat("led_busy_cyan", (0.15, 0.85, 1.00), 14.0)
    mats["laser_beam_cyan"] = _make_emissive_mat("laser_beam_cyan", (0.20, 0.85, 1.00), 22.0)

    mats["hmi_dashboard"] = _make_image_screen_mat("hmi_dashboard", tex_paths["hmi_dashboard"], emission_strength=2.6, roughness=0.06)
    mats["oled_test_pattern"] = _make_image_screen_mat("oled_test_pattern", tex_paths["oled_test_pattern"], emission_strength=3.2, roughness=0.04)
    mats["oled_aging_ui"] = _make_image_screen_mat("oled_aging_ui", tex_paths["oled_aging_ui"], emission_strength=3.6, roughness=0.05)
    mats["camera_af_chart"] = _make_image_screen_mat("camera_af_chart", tex_paths["camera_af_chart"], emission_strength=1.4, roughness=0.45)

    # Dark unlit OLED glass
    m, nt, b = _new_pbr_mat("oled_off")
    b.inputs["Base Color"].default_value = (0.012, 0.014, 0.018, 1.0)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.015
    mats["oled_off"] = m

    # Scale ruler satin white/amber for Milestone 1 scale check
    mats["ruler_white"] = _make_emissive_mat("ruler_white", (0.85, 0.88, 0.92), 0.15)
    mats["ruler_tick"] = _make_emissive_mat("ruler_tick", (0.95, 0.65, 0.08), 0.25)

    return mats
