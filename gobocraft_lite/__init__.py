# SPDX-License-Identifier: GPL-3.0-or-later

if "bpy" in locals():
    import importlib

    importlib.reload(presets)
    importlib.reload(projector)
else:
    from . import presets, projector

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

bl_info = {
    "name": "GoboCraft Lite",
    "author": "PolyForgeWorks",
    "version": (2, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > GoboCraft",
    "description": "Free Multi-Rig Studio Light Gobos with 3D Aim Target, Physical Kelvin & Live Wind Animation (EEVEE Next & Cycles)",
    "category": "Lighting",
}

_UPDATING = False


def _on_gobo_update(self, context):
    if _UPDATING:
        return
    if context and context.scene and projector.get_active_rig_id(context):
        projector.create_or_update_gobo_rig(context, self, create_new=False)


class GoboCraftLiteProps(PropertyGroup):
    gobo_preset: EnumProperty(name="Gobo Pattern", items=presets.GOBO_ITEMS, default="VENETIAN_BLINDS")
    light_energy: FloatProperty(name="Light Power (W)", default=2800.0, min=50.0, max=50000.0, update=_on_gobo_update)
    use_kelvin: BoolProperty(name="Use Color Temperature (K)", default=False, update=_on_gobo_update)
    color_kelvin: IntProperty(name="Temperature (K)", default=4200, min=1800, max=10000, update=_on_gobo_update)
    light_color: FloatVectorProperty(name="Light Color", subtype="COLOR", size=3, min=0.0, max=1.0, default=(1.0, 0.86, 0.68), update=_on_gobo_update)
    spot_angle: FloatProperty(name="Cone Angle", default=62.0, min=12.0, max=140.0, update=_on_gobo_update)
    shadow_softness: FloatProperty(name="Optical Focus / Softness", default=0.024, min=0.002, max=0.25, precision=3, update=_on_gobo_update)

    pattern_scale: FloatProperty(name="Pattern Scale", default=8.0, min=0.5, max=30.0, update=_on_gobo_update)
    pattern_density: FloatProperty(name="Openness / Density", default=0.48, min=0.05, max=0.95, update=_on_gobo_update)
    pattern_sharpness: FloatProperty(name="Edge Sharpness", default=0.92, min=0.1, max=0.99, update=_on_gobo_update)
    pattern_rotation: FloatProperty(name="Rotation (deg)", default=0.0, min=-180.0, max=180.0, update=_on_gobo_update)

    animate_gobo: BoolProperty(name="Animate Gobo (Wind Sway)", default=False, update=_on_gobo_update)
    anim_speed: FloatProperty(name="Animation Speed", default=0.35, min=0.0, max=3.0, update=_on_gobo_update)
    status_text: StringProperty(name="Status", default="Ready")


def apply_preset_values(props, pdata):
    global _UPDATING
    _UPDATING = True
    try:
        props.pattern_scale = pdata["scale"]
        props.pattern_density = pdata["density"]
        props.pattern_sharpness = pdata["sharpness"]
        props.pattern_rotation = pdata["rotation"]
        props.shadow_softness = pdata["softness"]
        props.light_energy = pdata["energy"]
        props.light_color = pdata["color"]
        props.color_kelvin = pdata.get("kelvin", 5200)
        props.animate_gobo = pdata["animate"]
        props.anim_speed = pdata["speed"]
    finally:
        _UPDATING = False


class GOBOCRAFTLITE_OT_apply(Operator):
    bl_idname = "gobocraftlite.apply"
    bl_label = "Spawn / Apply Gobo"
    bl_options = {"REGISTER", "UNDO"}

    preset_key: StringProperty(name="Preset Key", default="")
    create_new: BoolProperty(name="Create New Rig", default=False)

    def execute(self, context):
        props = context.scene.gobocraft_lite
        key = self.preset_key or props.gobo_preset
        if key not in presets.GOBO_PRESETS:
            return {"CANCELLED"}
        props.gobo_preset = key
        pdata = presets.GOBO_PRESETS[key]
        apply_preset_values(props, pdata)
        rig_id, spot, _, _ = projector.create_or_update_gobo_rig(context, props, create_new=self.create_new)
        bpy.ops.object.select_all(action="DESELECT")
        spot.select_set(True)
        context.view_layer.objects.active = spot
        props.status_text = f"{rig_id}: {pdata['label']}"
        return {"FINISHED"}


class GOBOCRAFTLITE_OT_aim(Operator):
    bl_idname = "gobocraftlite.aim_at_selected"
    bl_label = "Aim at Object / Cursor"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        rig_id = projector.get_active_rig_id(context)
        if not rig_id:
            self.report({"WARNING"}, "Spawn a Gobo rig first")
            return {"CANCELLED"}
        act = context.active_object
        loc = act.matrix_world.translation.copy() if (act and not act.get(projector.RIG_TAG)) else context.scene.cursor.location.copy()
        projector.aim_rig_at_location(rig_id, loc)
        context.scene.gobocraft_lite.status_text = f"Aimed {rig_id}"
        return {"FINISHED"}


class GOBOCRAFTLITE_OT_select_target(Operator):
    bl_idname = "gobocraftlite.select_aim_target"
    bl_label = "Grab Aim Target"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        rig_id = projector.get_active_rig_id(context)
        if not rig_id:
            return {"CANCELLED"}
        _, _, target = projector.find_rig_objects(rig_id)
        if not target:
            return {"CANCELLED"}
        bpy.ops.object.select_all(action="DESELECT")
        target.select_set(True)
        context.view_layer.objects.active = target
        return {"FINISHED"}


class GOBOCRAFTLITE_OT_remove(Operator):
    bl_idname = "gobocraftlite.remove"
    bl_label = "Remove Gobo Rig"
    bl_options = {"REGISTER", "UNDO"}

    remove_all: BoolProperty(name="Remove All", default=False)

    def execute(self, context):
        if self.remove_all:
            projector.remove_gobo_rig(rig_id=None)
        else:
            projector.remove_gobo_rig(rig_id=projector.get_active_rig_id(context))
        context.scene.gobocraft_lite.status_text = "Gobo rig removed"
        return {"FINISHED"}


class GOBOCRAFTLITE_PT_main(Panel):
    bl_label = "GoboCraft Lite v2.0"
    bl_idname = "GOBOCRAFTLITE_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "GoboCraft"

    def draw(self, context):
        layout = self.layout
        props = context.scene.gobocraft_lite
        rigs = projector.list_all_rigs()
        active_rig = projector.get_active_rig_id(context)

        box = layout.box()
        box.label(text=f"1. Free Gobos ({len(rigs)} rig(s) | {active_rig or 'None'})", icon="LIGHT_SPOT")
        box.prop(props, "gobo_preset", text="")
        row = box.row(align=True)
        row.scale_y = 1.3
        op = row.operator("gobocraftlite.apply", text="Apply to Active", icon="OUTLINER_OB_LIGHT")
        op.preset_key = ""
        op.create_new = False
        op2 = row.operator("gobocraftlite.apply", text="+ New Rig", icon="ADD")
        op2.preset_key = ""
        op2.create_new = True

        grid = box.grid_flow(columns=3, align=True)
        for key, pdata in presets.GOBO_PRESETS.items():
            b = grid.operator("gobocraftlite.apply", text=pdata["short"], depress=(props.gobo_preset == key))
            b.preset_key = key
            b.create_new = False

        abox = layout.box()
        abox.label(text="2. 3D Aim-Target Control", icon="TRACKER")
        arow = abox.row(align=True)
        arow.operator("gobocraftlite.aim_at_selected", icon="PIVOT_CURSOR")
        arow.operator("gobocraftlite.select_aim_target", icon="EMPTY_AXIS")

        pbox = layout.box()
        pbox.label(text="3. Lamp, Kelvin & Focus", icon="LIGHT_SUN")
        col = pbox.column(align=True)
        col.prop(props, "light_energy")
        col.prop(props, "use_kelvin")
        if props.use_kelvin:
            col.prop(props, "color_kelvin", slider=True)
        else:
            col.prop(props, "light_color")
        col.prop(props, "spot_angle")
        col.prop(props, "shadow_softness")
        col.separator()
        col.prop(props, "pattern_scale")
        col.prop(props, "pattern_density")
        col.prop(props, "pattern_sharpness")
        col.prop(props, "pattern_rotation")
        col.prop(props, "animate_gobo")
        if props.animate_gobo:
            col.prop(props, "anim_speed")

        rrow = layout.row(align=True)
        r1 = rrow.operator("gobocraftlite.remove", text="Remove Active", icon="TRASH")
        r1.remove_all = False
        r2 = rrow.operator("gobocraftlite.remove", text="Clear All", icon="X")
        r2.remove_all = True

        if props.status_text:
            layout.label(text=props.status_text, icon="INFO")

        ubox = layout.box()
        ubox.label(text="GoboCraft Pro v2.0 Unlocks:", icon="SOLO_ON")
        ubox.label(text="• 12 Gobos (+Full-Color Stained Glass & Prism)")
        ubox.label(text="• Custom PNG / Logo & Looping MP4 Video Gobos")
        ubox.label(text="• X/Y Stretch + 1-Click Volumetric God-Rays")
        urow = ubox.row()
        urow.scale_y = 1.25
        op = urow.operator("wm.url_open", text="Unlock Pro v2.0 — $14.25 (25% OFF)", icon="URL")
        op.url = "https://polyforgeworks.gumroad.com/l/gobocraft-pro/GOBO25"

        fbox = layout.box()
        fbox.label(text="Need Help or Feature Request?", icon="HELP")
        fbox.label(text="Email: codesummer369@gmail.com")
        frow = fbox.row(align=True)
        eop = frow.operator("wm.url_open", text="Email Support", icon="GREASEPENCIL")
        eop.url = "mailto:codesummer369@gmail.com?subject=GoboCraft%20Lite%20v2.0%20Feedback"
        gop = frow.operator("wm.url_open", text="GitHub Issues", icon="URL")
        gop.url = "https://github.com/PolyForgeWorks/GoboCraft-Lite/issues"


CLASSES = (
    GoboCraftLiteProps,
    GOBOCRAFTLITE_OT_apply,
    GOBOCRAFTLITE_OT_aim,
    GOBOCRAFTLITE_OT_select_target,
    GOBOCRAFTLITE_OT_remove,
    GOBOCRAFTLITE_PT_main,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.gobocraft_lite = bpy.props.PointerProperty(type=GoboCraftLiteProps)


def unregister():
    if hasattr(bpy.types.Scene, "gobocraft_lite"):
        del bpy.types.Scene.gobocraft_lite
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
