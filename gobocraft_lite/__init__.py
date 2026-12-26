# SPDX-License-Identifier: GPL-3.0-or-later

bl_info = {
    "name": "GoboCraft Lite",
    "author": "PolyForgeWorks",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar (N) > GoboCraft",
    "description": "Free 1-Click Procedural Animated Light Gobos (Noir Blinds + Swaying Forest Leaves) for EEVEE & Cycles",
    "category": "Lighting",
}

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

from . import presets, projector

_UPDATING = False


def _on_gobo_update(self, context):
    if _UPDATING:
        return
    if context and context.scene and bpy.data.objects.get(projector.SPOT_NAME):
        projector.create_or_update_gobo_rig(context, self)


class GoboCraftLiteProps(PropertyGroup):
    gobo_preset: EnumProperty(
        name="Gobo Pattern",
        items=presets.GOBO_ITEMS,
        default="VENETIAN_BLINDS",
    )
    light_energy: FloatProperty(name="Light Power (W)", default=2800.0, min=50.0, max=50000.0, update=_on_gobo_update)
    light_color: FloatVectorProperty(name="Light Color", subtype="COLOR", size=3, min=0.0, max=1.0, default=(1.0, 0.86, 0.68), update=_on_gobo_update)
    spot_angle: FloatProperty(name="Cone Angle", default=62.0, min=15.0, max=140.0, update=_on_gobo_update)
    shadow_softness: FloatProperty(name="Shadow Softness", default=0.025, min=0.002, max=0.25, precision=3, update=_on_gobo_update)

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
        props.animate_gobo = pdata["animate"]
        props.anim_speed = pdata["speed"]
    finally:
        _UPDATING = False


class GOBOCRAFTLITE_OT_apply(Operator):
    bl_idname = "gobocraftlite.apply"
    bl_label = "Spawn / Apply Gobo"
    bl_description = "Spawn or update the GoboCraft Lite procedural Gobo projector (EEVEE & Cycles)"
    bl_options = {"REGISTER", "UNDO"}

    preset_key: StringProperty(name="Preset Key", default="")

    def execute(self, context):
        props = context.scene.gobocraft_lite
        key = self.preset_key or props.gobo_preset
        if key not in presets.GOBO_PRESETS:
            self.report({"ERROR"}, f"Unknown gobo: {key}")
            return {"CANCELLED"}

        props.gobo_preset = key
        pdata = presets.GOBO_PRESETS[key]
        apply_preset_values(props, pdata)
        projector.create_or_update_gobo_rig(context, props)

        props.status_text = f"Active Gobo: {pdata['label']}"
        self.report({"INFO"}, props.status_text)
        return {"FINISHED"}


class GOBOCRAFTLITE_OT_remove(Operator):
    bl_idname = "gobocraftlite.remove"
    bl_label = "Remove Gobo Rig"
    bl_description = "Remove GoboCraft Lite light and stencil cleanly"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        projector.remove_gobo_rig()
        context.scene.gobocraft_lite.status_text = "Gobo rig removed"
        return {"FINISHED"}


class GOBOCRAFTLITE_PT_main(Panel):
    bl_label = "GoboCraft Lite"
    bl_idname = "GOBOCRAFTLITE_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "GoboCraft"

    def draw(self, context):
        layout = self.layout
        props = context.scene.gobocraft_lite

        box = layout.box()
        box.label(text="1. Free Procedural Gobos (EEVEE & Cycles)", icon="LIGHT_SPOT")
        box.prop(props, "gobo_preset", text="")

        row = box.row(align=True)
        row.scale_y = 1.3
        op = row.operator("gobocraftlite.apply", text="Spawn / Apply Gobo", icon="OUTLINER_OB_LIGHT")
        op.preset_key = ""

        grid = box.grid_flow(columns=2, align=True)
        for key, pdata in presets.GOBO_PRESETS.items():
            short = "Noir Blinds" if key == "VENETIAN_BLINDS" else "Forest Leaves"
            b = grid.operator("gobocraftlite.apply", text=short, depress=(props.gobo_preset == key))
            b.preset_key = key

        pbox = layout.box()
        pbox.label(text="2. Live Projection & Animation", icon="MODIFIER")
        col = pbox.column(align=True)
        col.prop(props, "light_energy")
        col.prop(props, "light_color")
        col.prop(props, "spot_angle")
        col.prop(props, "shadow_softness")
        col.separator()
        col.prop(props, "pattern_scale")
        col.prop(props, "pattern_density")
        col.prop(props, "pattern_sharpness")
        col.prop(props, "pattern_rotation")
        col.separator()
        col.prop(props, "animate_gobo")
        if props.animate_gobo:
            col.prop(props, "anim_speed")

        layout.operator("gobocraftlite.remove", icon="TRASH")
        if props.status_text:
            layout.label(text=props.status_text, icon="INFO")

        # Direct Lite-user exclusive 25% OFF Pro upgrade link (no nagware/popups)
        ubox = layout.box()
        ubox.label(text="Pro Unlocks 6 More Gobos + God-Rays:", icon="SOLO_ON")
        ubox.label(text="• Pool Caustics  • Rainy Night Glass")
        ubox.label(text="• Loft Window    • Sci-Fi Grate & Palm")
        ubox.label(text="• 1-Click Volumetric God-Rays Box")
        urow = ubox.row()
        urow.scale_y = 1.25
        op = urow.operator("wm.url_open", text="Unlock Pro — $14.25 (25% OFF)", icon="URL")
        op.url = "https://polyforgeworks.gumroad.com/l/gobocraft-pro/GOBO25"


CLASSES = (
    GoboCraftLiteProps,
    GOBOCRAFTLITE_OT_apply,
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
