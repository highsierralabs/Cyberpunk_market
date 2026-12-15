"""Fog: a thin haze through the whole alley and the street end, and a denser ground fog that
thins with height and lies in slowly drifting patches. Both scatter forward (anisotropy), so the
neon and the lamps wear halos when the camera looks toward them while the dark walls stay dark;
the haze gives the alley its depth (at HAZE_DENSITY about a third of the light from the club's
end, 96 m away, gets through).

Objects `atmos.haze` and `atmos.ground_fog`, boxes with a Principled Volume, each tagged
`cpm_fog`. The ground fog's patches drift with the loop: the noise's W is keyed by
`core.anim.wave` (periodic, no driver).
"""
import bpy
from mathutils import Matrix

from cpm.core import anim, geom, palette
from cpm.core.scene import tag

from . import params

HAZE_COLOR = "#7d86ad"
GROUND_COLOR = "#959dc0"
ANISOTROPY = 0.5


def _volume_material(name, color, density, ground=False):
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    L = nt.links
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = palette.rgba(color)
    pv.inputs["Anisotropy"].default_value = ANISOTROPY
    pv.inputs["Density"].default_value = density
    if ground:
        # density = d * (1 - smoothstep(-0.2, top, z)) * patches; world coordinates (the
        # object's origin is the world's)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        L.new(tc.outputs["Object"], sep.inputs["Vector"])
        hz = nt.nodes.new("ShaderNodeMapRange")
        hz.interpolation_type = "SMOOTHSTEP"
        hz.inputs["From Min"].default_value = -0.2
        hz.inputs["From Max"].default_value = params.GROUND_FOG_TOP
        hz.inputs["To Min"].default_value = 1.0
        hz.inputs["To Max"].default_value = 0.0
        L.new(sep.outputs["Z"], hz.inputs["Value"])
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.name = "atmos_patches"
        noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 0.16
        noise.inputs["Detail"].default_value = 2.0
        L.new(tc.outputs["Object"], noise.inputs["Vector"])
        drift = nt.nodes.new("ShaderNodeValue")
        drift.name = "atmos_drift"
        drift.label = "patch drift"
        L.new(drift.outputs[0], noise.inputs["W"])
        pr = nt.nodes.new("ShaderNodeMapRange")
        pr.inputs["From Min"].default_value = 0.38
        pr.inputs["From Max"].default_value = 0.66
        pr.inputs["To Min"].default_value = 0.15
        pr.inputs["To Max"].default_value = 1.0
        L.new(noise.outputs["Fac"], pr.inputs["Value"])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        L.new(hz.outputs["Result"], m1.inputs[0])
        L.new(pr.outputs["Result"], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath")
        m2.operation = "MULTIPLY"
        m2.inputs[1].default_value = density
        L.new(m1.outputs[0], m2.inputs[0])
        L.new(m2.outputs[0], pv.inputs["Density"])
        # the patches drift back and forth once a loop
        anim.wave(drift.outputs[0], "default_value", 0.0, 0.35, cycles=1)
    L.new(pv.outputs["Volume"], out.inputs["Volume"])
    if hasattr(m, "cycles"):
        m.cycles.volume_step_rate = 2.0 if ground else 1.0
    return m


def build(ctx):
    haze_m = _volume_material(ctx.name("haze"), HAZE_COLOR, params.HAZE_DENSITY)
    haze = geom.box_from(ctx, "haze", params.HAZE_BOX, haze_m, uv=None)
    ground_m = _volume_material(ctx.name("ground_fog"), GROUND_COLOR, params.GROUND_FOG_DENSITY, ground=True)
    ground = geom.box_from(ctx, "ground_fog", params.GROUND_FOG_BOX, ground_m, uv=None)
    for o in (haze, ground):
        # the box's walls are not surfaces: nothing to see, nothing to shadow
        tag(o, "cpm_fog", True)
        o.display_type = "WIRE"
        o.hide_select = True
    # the ground fog's material reads Object coordinates as world positions: put its origin
    # at the world's
    loc = ground.location.copy()
    ground.data.transform(Matrix.Translation(loc))
    ground.location = (0.0, 0.0, 0.0)
    return haze, ground
