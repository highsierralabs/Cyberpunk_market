"""alley.floor: the alley's floor, wall to wall and end to end (`layout.ALLEY_FLOOR`), in wet
paving whose puddles mirror the neon, and the floor's props (drains along the middle channel,
manholes, power cables taped across the aisle, A-frame menu boards).

The floor is one object, `alley.floor`, with three wet materials (`alley.mats.wet`, each
marked cpm_wet by `core.materials.wet_ground`): the aisle's slabs (with the drainage channel
and the worn lane lines), the older concrete of the two stall bands, and the club's polished
forecourt. Its UVs are the floor's own (see `alley.tex`); the puddle mask is read by world
position, so one map of puddles runs the whole alley without repeating.
"""
from cpm.core import layout as L

from . import kit, mats, plan, props, tex
from .kit import Mesh

FLOOR_NAME = "floor"


def _uv_rect(x0, x1, y0, y1, u_of, v_of):
    return ((u_of(x0, y0), v_of(x0, y0)), (u_of(x1, y0), v_of(x1, y0)), (u_of(x1, y1), v_of(x1, y1)),
            (u_of(x0, y1), v_of(x0, y1)))


def build_floor(ctx):
    """The floor object (z = 0, its top), returned."""
    # T11: puddles a little less mirror-smooth and a shade less dark (0.025 and 0.45 in the aisle):
    # seen from a standing camera they mirrored the dark facades and read as black holes
    # (noodle_bar). Darkening 0.62 lifted the hero's median luminance too near dark-with-accents'
    # limit; 0.52 and 0.55.
    aisle = mats.wet(ctx, "aisle", tex.aisle, rough_dry=0.5, rough_wet=0.06, darken=0.52)
    band = mats.wet(ctx, "band", tex.band, rough_dry=0.62, rough_wet=0.07, darken=0.55)
    fore = mats.wet(ctx, "forecourt", tex.forecourt, rough_dry=0.22, rough_wet=0.02, darken=0.6)
    m = Mesh()
    z = L.FLOOR_Z
    xf = L.FORECOURT.x0
    A, B = tex.AISLE_PX, tex.BAND_PX
    d = 32.0  # texels a metre
    # the aisle: v 0 at y -2.5, 1 at y 2.5
    for x0 in range(0, int(xf), 8):
        x1 = min(xf, x0 + 8.0)
        uv = _uv_rect(x0, x1, -L.AISLE_Y, L.AISLE_Y, lambda x, y: x * d / A[0], lambda x, y: (y + L.AISLE_Y) * d / A[1])
        m.quad([(x0, -L.AISLE_Y, z), (x1, -L.AISLE_Y, z), (x1, L.AISLE_Y, z), (x0, L.AISLE_Y, z)], aisle, uv)
    # the stall bands: v 1 at the aisle edge, 0 at the wall
    for x0 in range(0, int(xf), 8):
        x1 = min(xf, x0 + 8.0)
        uv = _uv_rect(x0, x1, -L.ALLEY_Y, -L.AISLE_Y, lambda x, y: x * d / B[0],
                      lambda x, y: (y + L.ALLEY_Y) * d / B[1])
        m.quad([(x0, -L.ALLEY_Y, z), (x1, -L.ALLEY_Y, z), (x1, -L.AISLE_Y, z), (x0, -L.AISLE_Y, z)], band, uv)
        uv = _uv_rect(x0, x1, L.AISLE_Y, L.ALLEY_Y, lambda x, y: -x * d / B[0],
                      lambda x, y: (L.ALLEY_Y - y) * d / B[1])
        m.quad([(x0, L.AISLE_Y, z), (x1, L.AISLE_Y, z), (x1, L.ALLEY_Y, z), (x0, L.ALLEY_Y, z)], band, uv)
    # the forecourt
    F = tex.FORE_PX
    uv = _uv_rect(xf, L.ALLEY_X1, -L.ALLEY_Y, L.ALLEY_Y, lambda x, y: x * d / F[0], lambda x, y: y * d / F[1])
    m.quad([(xf, -L.ALLEY_Y, z), (L.ALLEY_X1, -L.ALLEY_Y, z), (L.ALLEY_X1, L.ALLEY_Y, z), (xf, L.ALLEY_Y, z)], fore, uv)
    # a lip down to the floor box's bottom at the mouth, so no gap shows at the sidewalk's edge
    m.quad([(0.0, L.ALLEY_Y, z - 0.1), (0.0, -L.ALLEY_Y, z - 0.1), (0.0, -L.ALLEY_Y, z), (0.0, L.ALLEY_Y, z)], band,
           ((0, 0), (9 * d / B[0], 0), (9 * d / B[0], 0.1 * d / B[1]), (0, 0.1 * d / B[1])))
    return m.emit(ctx, FLOOR_NAME)


def build(ctx):
    """The floor and its props. Returns (floor object, [prop objects])."""
    floor = build_floor(ctx)
    pl = plan.floor_items()
    objs = [props.build(ctx, it) for it in pl.items]
    return floor, objs
