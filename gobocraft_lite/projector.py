# SPDX-License-Identifier: GPL-3.0-or-later

"""GoboCraft Lite Dual-Engine (EEVEE Next + Cycles) Procedural Gobo Projector."""

import math
import bpy
from mathutils import Vector

COL_NAME = "GCL_GoboCraft_Lite_Rig"
SPOT_NAME = "GCL_Gobo_Spot"
STENCIL_NAME = "GCL_Gobo_Stencil"
MAT_NAME = "GCL_Gobo_Stencil_Mat"


def _ensure_collection(scene):
    col = bpy.data.collections.get(COL_NAME)
    if col is None:
        col = bpy.data.collections.new(COL_NAME)
        scene.collection.children.link(col)
    return col


def _build_gobo_pattern_mask(nt, pattern_key, scale, density, sharpness, rot_deg, animate, speed):
    """Build procedural 2D Gobo transmission mask [0=blocked shadow, 1=open light]."""
    nodes, links = nt.nodes, nt.links

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1100, 0)

    sub = nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    sub.location = (-900, 0)
    links.new(tc.outputs["UV"], sub.inputs[0])

    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-700, 0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_deg))
    links.new(sub.outputs["Vector"], mapping.inputs["Vector"])

    if animate and speed > 0.001:
        drv = mapping.inputs["Location"].driver_add("default_value", 1).driver
        drv.type = "SCRIPTED"
        drv.expression = f"frame * {speed * 0.015:.5f}"

    vec_sock = mapping.outputs["Vector"]

    if pattern_key == "VENETIAN_BLINDS":
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Y"
        wave.wave_profile = "SAW"
        wave.inputs["Scale"].default_value = scale
        wave.inputs["Distortion"].default_value = 0.0
        wave.location = (-440, 0)
        links.new(vec_sock, wave.inputs["Vector"])
        raw_sock = wave.outputs["Fac"]
    else:  # DAPPLED_FOLIAGE
        n1 = nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale
        n1.inputs["Detail"].default_value = 4.5
        n1.inputs["Roughness"].default_value = 0.55
        n1.inputs["Distortion"].default_value = 0.45
        n1.location = (-480, 100)
        links.new(vec_sock, n1.inputs["Vector"])

        n2 = nodes.new("ShaderNodeTexVoronoi")
        n2.feature = "F1"
        n2.inputs["Scale"].default_value = scale * 1.65
        n2.location = (-480, -140)
        links.new(vec_sock, n2.inputs["Vector"])

        comb = nodes.new("ShaderNodeMath")
        comb.operation = "MULTIPLY"
        comb.location = (-260, 0)
        links.new(n1.outputs["Fac"], comb.inputs[0])
        links.new(n2.outputs["Distance"], comb.inputs[1])

        boost = nodes.new("ShaderNodeMath")
        boost.operation = "MULTIPLY"
        boost.use_clamp = True
        boost.inputs[1].default_value = 1.9
        links.new(comb.outputs[0], boost.inputs[0])
        raw_sock = boost.outputs[0]

    half_w = max(0.01, (1.0 - sharpness) * 0.42)
    thresh = 1.0 - density
    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = max(0.0, min(0.98, thresh - half_w))
    mr.inputs["From Max"].default_value = max(mr.inputs["From Min"].default_value + 0.01, min(1.0, thresh + half_w))
    mr.inputs["To Min"].default_value = 0.0
    mr.inputs["To Max"].default_value = 1.0
    links.new(raw_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def ensure_gobo_material(props):
    """Build or update the shadow-only procedural Gobo stencil material (EEVEE + Cycles compatible)."""
    mat = bpy.data.materials.get(MAT_NAME)
    if mat is None:
        mat = bpy.data.materials.new(name=MAT_NAME)
    if not mat.node_tree:
        mat.use_nodes = True

    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    if hasattr(mat, "blend_method"):
        try:
            mat.blend_method = "CLIP"
        except Exception:
            pass

    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (460, 0)

    trans_mask = _build_gobo_pattern_mask(
        nt,
        props.gobo_preset,
        props.pattern_scale,
        props.pattern_density,
        props.pattern_sharpness,
        props.pattern_rotation,
        props.animate_gobo,
        props.anim_speed,
    )

    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (0, 120)
    blocker = nodes.new("ShaderNodeBsdfDiffuse")
    blocker.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    blocker.location = (0, -80)

    # Stencil visibility is already isolated to shadow rays via object ray visibility
    # (visible_camera=False, visible_shadow=True), so connecting mix_gobo directly
    # guarantees crisp gobo shadows in BOTH Blender 4.2-5.3 EEVEE Next AND Cycles!
    mix_gobo = nodes.new("ShaderNodeMixShader")
    mix_gobo.location = (240, 0)
    links.new(trans_mask, mix_gobo.inputs["Fac"])
    links.new(blocker.outputs["BSDF"], mix_gobo.inputs[1])
    links.new(transp.outputs["BSDF"], mix_gobo.inputs[2])
    links.new(mix_gobo.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_or_update_gobo_rig(context, props):
    """Create or update the GoboCraft Lite Spot Light + Shadow-Only Stencil Projector."""
    scene = context.scene
    col = _ensure_collection(scene)

    spot_obj = bpy.data.objects.get(SPOT_NAME)
    if spot_obj is None or spot_obj.type != "LIGHT":
        ld = bpy.data.lights.new(name=f"{SPOT_NAME}_Data", type="SPOT")
        spot_obj = bpy.data.objects.new(name=SPOT_NAME, object_data=ld)
        col.objects.link(spot_obj)
        spot_obj.location = (-3.6, -2.6, 3.4)
        direction = Vector((0.0, 0.5, 1.0)) - spot_obj.location
        spot_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    elif spot_obj.name not in col.objects:
        col.objects.link(spot_obj)

    ld = spot_obj.data
    ld.energy = props.light_energy
    ld.color = tuple(props.light_color[:3])
    ld.spot_size = math.radians(props.spot_angle)
    ld.spot_blend = 0.25
    ld.shadow_soft_size = props.shadow_softness
    if hasattr(ld, "shadow_maximum_resolution"):
        ld.shadow_maximum_resolution = 0.001

    stencil = bpy.data.objects.get(STENCIL_NAME)
    if stencil is None or stencil.type != "MESH":
        mesh = bpy.data.meshes.new(f"{STENCIL_NAME}_Mesh")
        s = 0.55
        mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        uv_layer = mesh.uv_layers.new(name="UVMap")
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        for i, loop in enumerate(mesh.loops):
            uv_layer.data[i].uv = uvs[i]
        mesh.update()
        stencil = bpy.data.objects.new(STENCIL_NAME, mesh)
        col.objects.link(stencil)
        stencil.parent = spot_obj
        stencil.location = (0.0, 0.0, -0.45)
        stencil.rotation_euler = (0.0, 0.0, 0.0)
        stencil.visible_camera = False
        stencil.visible_diffuse = False
        stencil.visible_glossy = False
        stencil.visible_transmission = False
        stencil.visible_volume_scatter = False
        stencil.visible_shadow = True
    elif stencil.name not in col.objects:
        col.objects.link(stencil)

    gmat = ensure_gobo_material(props)
    if len(stencil.data.materials) == 0:
        stencil.data.materials.append(gmat)
    else:
        stencil.data.materials[0] = gmat

    return spot_obj, stencil


def remove_gobo_rig():
    col = bpy.data.collections.get(COL_NAME)
    if col is None:
        return False
    for obj in list(col.objects):
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if data and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Light):
                bpy.data.lights.remove(data)
    bpy.data.collections.remove(col)
    return True
