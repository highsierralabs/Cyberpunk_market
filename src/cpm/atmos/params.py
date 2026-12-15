"""The atmosphere's numbers in one place, and a fast mesh maker for the scattered parts.

Everything animated is moved by Geometry Nodes on the loop clock (`gn.loop_time`), so it
repeats exactly over `core.anim.LOOP_FRAMES` and carries on through the film's 2,160 frames.

Rain falls through a column RAIN_H metres tall starting at RAIN_Z0; in one loop it falls
RAIN_WRAPS column heights (RAIN_SPEED m/s). It covers the whole alley (`RAIN_ALLEY`) and the
cross street with the buildings' feet across it (`RAIN_STREET`), the places a film camera goes.
"""
import numpy as np

import bpy

from cpm.core import anim, geom, layout

# ----------------------------------------------------------------------------- rain
RAIN_Z0 = -0.2
"""The column's foot: just under the road (z -0.15); a streak below the floor is hidden by it."""
RAIN_H = 24.0
RAIN_WRAPS = 4
"""4 columns of 24 m in 12 s: 8 m/s, a light rain's drops."""
RAIN_SPEED = RAIN_WRAPS * RAIN_H / (anim.LOOP_FRAMES / anim.FPS)
RAIN_WIND = 0.08
"""Metres along +X per metre fallen: a slight slant (none across the alley, so no gap opens at
a wall)."""
RAIN_DENSITY = 1.1
"""Streaks per cubic metre. The neighbour used 1.5 over a street, the prototype 6.5 near its
camera; 2.0 read as a curtain in the siblings' renders against the street's lights; decided by
eye (plan, Decision log D1, D8)."""
RAIN_ALLEY = layout.Box(layout.ALLEY_X0, layout.ALLEY_X1 - 0.1, -layout.ALLEY_Y + 0.05, layout.ALLEY_Y - 0.05,
                        RAIN_Z0, RAIN_Z0 + RAIN_H)
RAIN_STREET = layout.Box(layout.STREET_END.far_face_x, layout.ALLEY_X0, -16.0, 16.0, RAIN_Z0, RAIN_Z0 + RAIN_H)
"""The cross street from the far buildings' face to the alley's mouth, 32 m of it: what the
`mouth` still, the `ends` view and the hero see of the street."""
RAIN_NEAR = 1.4
"""Metres: streaks nearer the active camera than this are hidden (no blurred bars on the lens)."""
RAIN_LEN = (0.28, 0.52)
RAIN_WIDTH = 0.009

# ----------------------------------------------------------------------------- splashes and drips
SPLASH_PERIODS = (32, 48, 96)
"""Frames; each divides the loop."""
SPLASH_DENSITY = 1.6
"""Splash crowns per square metre of open floor."""
DRIP_PERIODS = (32, 48, 96)
"""As SPLASH_PERIODS; each longer than a drop's fall from an awning (about 18 frames)."""
DRIP_SPACING = (0.22, 0.55)
G = 9.81

# ----------------------------------------------------------------------------- steam
STEAM_NEAR = (0.6, 1.8)
"""Metres from the active camera over which a steam puff fades in (none on the lens)."""

# ----------------------------------------------------------------------------- fog
HAZE_BOX = layout.Box(-34.0, 114.0, -40.0, 40.0, -0.5, 52.0)
"""One box round everything: the camera is always inside it (Cycles finds that itself)."""
HAZE_DENSITY = 0.011
GROUND_FOG_BOX = layout.Box(-18.0, 96.0, -22.0, 22.0, -0.3, 3.2)
GROUND_FOG_DENSITY = 0.05
GROUND_FOG_TOP = 1.8


def scatter_mesh(ctx, name, verts, faces, attrs=None, material=None, uvs=None, location=(0.0, 0.0, 0.0)):
    """A mesh object from numpy arrays: verts (n, 3) local, faces (m, k) of vertex indices (all
    faces the same size), point attributes {name: (n,) or (n, 3) array}, optional per-loop uvs
    (m * k, 2). Flat shaded, linked into ctx's collection, at location."""
    nm = ctx.name(name)
    me = bpy.data.meshes.new(nm)
    verts = np.ascontiguousarray(verts, dtype=np.float32)
    faces = np.ascontiguousarray(faces, dtype=np.int32)
    nv, (nf, k) = len(verts), faces.shape
    me.vertices.add(nv)
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(nf * k)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(0, nf * k, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    geom.set_flat(me)
    for an, arr in (attrs or {}).items():
        arr = np.asarray(arr, dtype=np.float32)
        if arr.ndim == 1:
            a = me.attributes.new(an, "FLOAT", "POINT")
            a.data.foreach_set("value", arr)
        else:
            a = me.attributes.new(an, "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", arr.ravel())
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.ascontiguousarray(uvs, dtype=np.float32).ravel())
    if material is not None:
        me.materials.append(material)
    obj = bpy.data.objects.new(nm, me)
    obj.location = location
    ctx.link(obj)
    return obj


def periods(rng, n, choices):
    """(period, phase) arrays of n random periods from choices and whole-frame phases."""
    per = rng.choice(np.array(choices, dtype=np.float64), n)
    ph = np.floor(rng.uniform(0, 1, n) * per)
    return per, ph
