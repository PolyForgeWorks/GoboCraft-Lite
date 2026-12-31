# SPDX-License-Identifier: GPL-3.0-or-later

"""GoboCraft Lite v2.0 Multi-Rig Studio Projector (3D Aim Target + Kelvin + EEVEE Next & Cycles)."""

import math
import bpy
from mathutils import Vector

COL_NAME = "GCL_GoboCraft_Rigs"
RIG_TAG = "gcl_rig_id"


def kelvin_to_rgb(kelvin):
    temp = max(1800.0, min(10000.0, float(kelvin))) / 100.0
    if temp <= 66.0:
        r = 1.0
        g = max(0.0, min(1.0, (99.4708025861 * math.log(temp) - 161.1195681661) / 255.0))
        b = 0.0 if temp <= 19.0 else max(0.0, min(1.0, (138.5177312231 * math.log(temp - 10.0) - 305.0447927307) / 255.0))
    else:
        r = max(0.0, min(1.0, (329.698727446 * ((temp - 60.0) ** -0.1332047592)) / 255.0))
        g = max(0.0, min(1.0, (288.1221695283 * ((temp - 60.0) ** -0.0755148492)) / 255.0))
        b = 1.0
    return (r ** 2.2, g ** 2.2, b ** 2.2)


def ensure_collection(scene):
    col = bpy.data.collections.get(COL_NAME)
    if col is None:
        col = bpy.data.collections.new(COL_NAME)
        scene.collection.children.link(col)
    return col


def find_rig_objects(rig_id):
    spot = stencil = target = None
    for obj in bpy.data.objects:
        if obj.get(RIG_TAG) != rig_id:
            continue
        role = obj.get("gcl_role", "")
        if role == "SPOT":
            spot = obj
        elif role == "STENCIL":
            stencil = obj
        elif role == "TARGET":
            target = obj
    return spot, stencil, target


def get_active_rig_id(context):
    act = context.active_object if context else None
    if act and act.get(RIG_TAG):
        return act.get(RIG_TAG)
    for obj in bpy.data.objects:
        if obj.get(RIG_TAG) and obj.get("gcl_role") == "SPOT":
            return obj.get(RIG_TAG)
    return None


def list_all_rigs():
    return [o for o in bpy.data.objects if o.get(RIG_TAG) and o.get("gcl_role") == "SPOT"]


def _build_mask(nt, pattern_key, scale, density, sharpness, rot_deg, animate, speed):
    nodes, links = nt.nodes, nt.links
    tc = nodes.new("ShaderNodeTexCoord")
    sub = nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    links.new(tc.outputs["UV"], sub.inputs[0])

    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_deg))
    links.new(sub.outputs["Vector"], mp.inputs["Vector"])

    if animate and speed > 0.001:
        drv = mp.inputs["Location"].driver_add("default_value", 1).driver
        drv.type = "SCRIPTED"
        drv.expression = f"frame * {speed * 0.015:.5f}"

    vec_sock = mp.outputs["Vector"]

    if pattern_key == "VENETIAN_BLINDS":
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Y"
        wave.wave_profile = "SAW"
        wave.inputs["Scale"].default_value = scale
        wave.inputs["Distortion"].default_value = 0.0
        links.new(vec_sock, wave.inputs["Vector"])
        raw_sock = wave.outputs["Fac"]
    elif pattern_key == "WINDOW_MULLIONS":
        brick = nodes.new("ShaderNodeTexBrick")
        brick.offset = 0.0
        brick.inputs["Scale"].default_value = scale
        brick.inputs["Mortar Size"].default_value = max(0.015, density * 0.25)
        brick.inputs["Mortar Smooth"].default_value = 0.02
        brick.inputs["Brick Width"].default_value = 0.5
        brick.inputs["Row Height"].default_value = 0.5
        brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
        brick.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
        brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
        links.new(vec_sock, brick.inputs["Vector"])
        inv = nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.use_clamp = True
        inv.inputs[0].default_value = 1.0
        links.new(brick.outputs["Fac"], inv.inputs[1])
        return inv.outputs[0]
    else:  # DAPPLED_FOLIAGE
        n1 = nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale
        n1.inputs["Detail"].default_value = 4.5
        n1.inputs["Roughness"].default_value = 0.55
        n1.inputs["Distortion"].default_value = 0.45
        links.new(vec_sock, n1.inputs["Vector"])
        n2 = nodes.new("ShaderNodeTexVoronoi")
        n2.feature = "F1"
        n2.inputs["Scale"].default_value = scale * 1.65
        links.new(vec_sock, n2.inputs["Vector"])
        comb = nodes.new("ShaderNodeMath")
        comb.operation = "MULTIPLY"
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


def ensure_gobo_material(rig_id, props):
    mat_name = f"GCL_Mat_{rig_id}"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
    if bpy.app.version < (5, 0, 0) and not mat.use_nodes:
        mat.use_nodes = True
    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = True

    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    mask = _build_mask(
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
    blocker = nodes.new("ShaderNodeBsdfDiffuse")
    blocker.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)

    mix_gobo = nodes.new("ShaderNodeMixShader")
    links.new(mask, mix_gobo.inputs["Fac"])
    links.new(blocker.outputs["BSDF"], mix_gobo.inputs[1])
    links.new(transp.outputs["BSDF"], mix_gobo.inputs[2])

    lp = nodes.new("ShaderNodeLightPath")
    mix_vis = nodes.new("ShaderNodeMixShader")
    links.new(lp.outputs["Is Shadow Ray"], mix_vis.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
    links.new(mix_gobo.outputs["Shader"], mix_vis.inputs[2])
    links.new(mix_vis.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_or_update_gobo_rig(context, props, *, create_new=False):
    col = ensure_collection(context.scene)
    rig_id = None if create_new else get_active_rig_id(context)
    if rig_id is None:
        existing_ids = {o.get(RIG_TAG) for o in bpy.data.objects if o.get(RIG_TAG)}
        idx = 1
        while f"Rig{idx:02d}" in existing_ids:
            idx += 1
        rig_id = f"Rig{idx:02d}"

    spot, stencil, target = find_rig_objects(rig_id)

    if target is None:
        target = bpy.data.objects.new(f"GCL_{rig_id}_Target", None)
        target.empty_display_type = "PLAIN_AXES"
        target.empty_display_size = 0.35
        target.location = (0.0, 0.0, 0.8)
        target[RIG_TAG] = rig_id
        target["gcl_role"] = "TARGET"
        col.objects.link(target)

    if spot is None or spot.type != "LIGHT":
        ld = bpy.data.lights.new(name=f"GCL_{rig_id}_SpotData", type="SPOT")
        spot = bpy.data.objects.new(name=f"GCL_{rig_id}_Spot", object_data=ld)
        spot.location = (-3.4 + len(list_all_rigs()) * 1.4, -2.8, 3.4)
        spot[RIG_TAG] = rig_id
        spot["gcl_role"] = "SPOT"
        col.objects.link(spot)
        tr = spot.constraints.new(type="TRACK_TO")
        tr.name = "GCL_AimTrack"
        tr.target = target
        tr.track_axis = "TRACK_NEGATIVE_Z"
        tr.up_axis = "UP_Y"

    ld = spot.data
    ld.energy = props.light_energy
    ld.color = kelvin_to_rgb(props.color_kelvin) if props.use_kelvin else tuple(props.light_color[:3])
    ld.spot_size = math.radians(props.spot_angle)
    ld.spot_blend = 0.25
    ld.shadow_soft_size = props.shadow_softness
    if hasattr(ld, "shadow_maximum_resolution"):
        ld.shadow_maximum_resolution = 0.001

    if stencil is None or stencil.type != "MESH":
        mesh = bpy.data.meshes.new(f"GCL_{rig_id}_StencilMesh")
        s = 0.55
        mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        uv_layer = mesh.uv_layers.new(name="UVMap")
        for i, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv_layer.data[i].uv = uv
        mesh.update()
        stencil = bpy.data.objects.new(f"GCL_{rig_id}_Stencil", mesh)
        stencil[RIG_TAG] = rig_id
        stencil["gcl_role"] = "STENCIL"
        col.objects.link(stencil)
        stencil.parent = spot
        stencil.location = (0.0, 0.0, -0.45)
        stencil.visible_camera = False
        stencil.visible_diffuse = False
        stencil.visible_glossy = False
        stencil.visible_transmission = False
        stencil.visible_volume_scatter = False
        stencil.visible_shadow = True

    cone_r = max(0.08, 0.45 * math.tan(math.radians(min(130.0, props.spot_angle)) * 0.5))
    fit_s = (cone_r / 0.55) * 1.04
    stencil.scale = (fit_s, fit_s, 1.0)

    gmat = ensure_gobo_material(rig_id, props)
    if len(stencil.data.materials) == 0:
        stencil.data.materials.append(gmat)
    else:
        stencil.data.materials[0] = gmat
    return rig_id, spot, stencil, target


def aim_rig_at_location(rig_id, world_loc):
    _, _, target = find_rig_objects(rig_id)
    if target is None:
        return False
    target.location = Vector(world_loc)
    return True


def remove_gobo_rig(rig_id=None):
    if rig_id is not None:
        objs = [o for o in bpy.data.objects if o.get(RIG_TAG) == rig_id]
        for obj in objs:
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
        return bool(objs)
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
