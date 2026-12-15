"""Mesh helpers of the parts module: meshes whose faces map to regions of a small atlas
image, open bins with a heap inside, rings, CRT bodies, and a stall's local frame.

Atlas UVs: each face is projected along the axis its normal points most along (local
frame), normalised by the mesh's extent, into a region of the atlas given in canvas texels
(x, y, w, h; row 0 the top, as `core.pixel.Canvas` draws). Regions are keyed by the face's
direction: "+z" (top), "-z", "+y" (the front: toward the aisle once placed), "-y", "+x",
"-x"; "z", "y", "x" cover both signs; "*" is the fallback.
"""
import math

from cpm.core import geom, layout

# ----------------------------------------------------------------------------- a stall's frame


class Frame:
    """A stall's local frame: x along the alley (world x), d the distance from the building
    face (0 at the wall, 2.0 at the aisle), z up. `rz` turns a model built with its front
    toward local +Y to face the aisle (0 south, pi north)."""

    def __init__(self, stall):
        self.s = stall
        self.sg = stall.sign
        self.rz = 0.0 if stall.side == "south" else math.pi

    def p(self, x, d, z):
        """The world point at (x, d, z)."""
        return (x, self.sg * (layout.ALLEY_Y - d), z)

    def y(self, d):
        """The world y at distance d from the face."""
        return self.sg * (layout.ALLEY_Y - d)


# ----------------------------------------------------------------------------- atlas UVs


def _region_for(regions, axis, sign):
    key = ("+" if sign > 0 else "-") + "xyz"[axis]
    for k in (key, "xyz"[axis], "*"):
        if k in regions:
            return regions[k]
    return None


def atlas_uv(obj, regions, img_size, face_regions=None):
    """Write UVs for every face of obj: projected along its dominant local axis into the
    atlas region for that direction (canvas texels), normalised by the mesh's extent.
    face_regions: an optional list, per face, of None or (x, y, w, h, W, H): that face alone
    spans region (x, y, w, h) of a W x H image, normalised by its own extent (tags, screens)."""
    me = obj.data
    W0, H0 = float(img_size[0]), float(img_size[1])
    co = [v.co for v in me.vertices]
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    span = [max(hi[i] - lo[i], 1e-9) for i in range(3)]
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    uvs = [0.0] * (len(me.loops) * 2)
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        sign = 1.0 if n[ax] >= 0 else -1.0
        a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        W, H = W0, H0
        flo, fsp = lo, span
        fr = face_regions[p.index] if face_regions is not None and p.index < len(face_regions) else None
        if fr is not None:
            rx, ry, rw, rh, W, H = fr
            pc = [co[i] for i in p.vertices]
            flo = [min(c[i] for c in pc) for i in range(3)]
            fsp = [max(max(c[i] for c in pc) - flo[i], 1e-9) for i in range(3)]
        else:
            reg = _region_for(regions, ax, sign)
            if reg is None or reg == "fit":
                reg = (0, 0, W, H)
            rx, ry, rw, rh = reg
        # u runs to the right of a viewer facing the face: -x on a +y face, +y on a +x face
        flip = (ax == 1 and sign > 0) or (ax == 0 and sign < 0)
        for li in p.loop_indices:
            c = co[me.loops[li].vertex_index]
            u = (c[a] - flo[a]) / fsp[a]
            v = (c[b] - flo[b]) / fsp[b]
            if flip:
                u = 1.0 - u
            uvs[li * 2] = (rx + u * rw) / W
            uvs[li * 2 + 1] = 1.0 - (ry + (1.0 - v) * rh) / H
    layer.data.foreach_set("uv", uvs)
    return obj


def atlas_mesh(ctx, name, verts, faces, materials, regions, img_size, location, rotation=(0.0, 0.0, 0.0),
               face_materials=None, face_regions=None):
    """A flat-shaded mesh object with atlas UVs (see the module docstring and `atlas_uv`)."""
    mats = materials if isinstance(materials, (list, tuple)) else [materials]
    o = geom.mesh_object(ctx, name, verts, faces, location=location, rotation=rotation, uv=None,
                         materials=mats, face_materials=face_materials)
    atlas_uv(o, regions, img_size, face_regions)
    return o


def box_vf(sx, sy, sz, cx=0.0, cy=0.0, z0=0.0, base=0):
    """Vertices and faces of a box (sx, sy, sz) whose bottom centre is (cx, cy, z0); face
    indices offset by base."""
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx - hx, cy - hy, z0 + sz), (cx + hx, cy - hy, z0 + sz), (cx + hx, cy + hy, z0 + sz),
         (cx - hx, cy + hy, z0 + sz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, [tuple(i + base for i in fc) for fc in f]


def merge(*parts):
    """Merge several (verts, faces) pairs into one, offsetting indices."""
    V, F = [], []
    for v, f in parts:
        b = len(V)
        V += list(v)
        F += [tuple(i + b for i in fc) for fc in f]
    return V, F


def prism_vf(r, h, sides=6, z0=0.0, cx=0.0, cy=0.0, rt=None):
    """A prism (low-poly cylinder) standing at (cx, cy, z0)."""
    rt = r if rt is None else rt
    v = [(cx + r * math.cos(2 * math.pi * i / sides), cy + r * math.sin(2 * math.pi * i / sides), z0) for i in range(sides)]
    v += [(cx + rt * math.cos(2 * math.pi * i / sides), cy + rt * math.sin(2 * math.pi * i / sides), z0 + h)
          for i in range(sides)]
    f = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)]
    f.append(tuple(reversed(range(sides))))
    f.append(tuple(range(sides, 2 * sides)))
    return v, f


def ring_vf(R, r, seg=8, sides=4, z0=0.0):
    """A low-poly torus lying flat (a coil of cable): seg segments round, sides round the
    tube."""
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        for k in range(sides):
            b = 2 * math.pi * (k + 0.5) / sides
            rr = R + r * math.cos(b)
            v.append((rr * ca, rr * sa, z0 + r + r * math.sin(b)))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(sides):
            kk = (k + 1) % sides
            f.append((i * sides + k, j * sides + k, j * sides + kk, i * sides + kk))
    return v, f


def open_box_vf(w, dp, h, wall=0.012, floor=0.0):
    """An open-topped box (a crate, bin or tray) with walls of thickness `wall`, its bottom
    centre at the origin: outer sides and bottom, inner sides and floor (at z `floor` +
    wall), and the rim. Returns (verts, faces)."""
    hw, hd = w / 2.0, dp / 2.0
    iw, idp = hw - wall, hd - wall
    fz = floor + wall
    v = [(-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0),
         (-hw, -hd, h), (hw, -hd, h), (hw, hd, h), (-hw, hd, h),
         (-iw, -idp, fz), (iw, -idp, fz), (iw, idp, fz), (-iw, idp, fz),
         (-iw, -idp, h), (iw, -idp, h), (iw, idp, h), (-iw, idp, h)]
    f = [(0, 3, 2, 1),  # bottom
         (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),  # outer sides
         (8, 9, 10, 11),  # inner floor (faces up)
         (9, 8, 12, 13), (10, 9, 13, 14), (11, 10, 14, 15), (8, 11, 15, 12),  # inner sides (face in)
         (4, 5, 13, 12), (5, 6, 14, 13), (6, 7, 15, 14), (7, 4, 12, 15)]  # rim
    return v, f


def mound_height(u, v, fill, peak, bumps):
    """The heap's height (metres above the bin's inner floor) at normalised (u, v) in
    [-1, 1]: `fill` at the walls rising by `peak` in the middle, with bumps (a list of
    (u, v, radius, height))."""
    r2 = min(1.0, (u * u + v * v) / 1.6)
    h = fill + peak * (1.0 - r2)
    for bu, bv, br, bh in bumps:
        d2 = ((u - bu) ** 2 + (v - bv) ** 2) / (br * br)
        if d2 < 1.0:
            h += bh * (1.0 - d2)
    return h


def mound_vf(w, dp, z0, fill, peak, bumps, nx=6, ny=4):
    """A heap's surface over a w x dp rectangle centred at the origin: a grid of nx x ny
    cells at height z0 + mound_height, with skirts down to z0 at its edges."""
    v, f = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, vv = -1.0 + 2.0 * i / nx, -1.0 + 2.0 * j / ny
            v.append((u * w / 2, vv * dp / 2, z0 + mound_height(u, vv, fill, peak, bumps)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
    return v, f


def crt_vf(w, h, depth, bezel=0.03, back=0.75):
    """A CRT monitor standing on the origin, its screen toward local +Y: a front box of
    depth 0.08, a tapered back (scaled by `back`) and a screen quad 2 mm proud of the bezel.
    Returns (verts, faces, face material indices: 0 body, 1 screen)."""
    fd = 0.08
    y0 = depth / 2.0
    v1, f1 = box_vf(w, fd, h, 0.0, y0 - fd / 2, 0.0)
    bw, bh = w * back, h * back
    bz = (h - bh) / 2
    yb = y0 - depth
    v2 = [(-w / 2, y0 - fd, 0.0), (w / 2, y0 - fd, 0.0), (w / 2, y0 - fd, h), (-w / 2, y0 - fd, h),
          (-bw / 2, yb, bz), (bw / 2, yb, bz), (bw / 2, yb, bz + bh), (-bw / 2, yb, bz + bh)]
    f2 = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    sw, sh = w - 2 * bezel, h - 2 * bezel * 1.2
    ys = y0 + 0.002
    v3 = [(-sw / 2, ys, (h - sh) / 2), (sw / 2, ys, (h - sh) / 2), (sw / 2, ys, (h + sh) / 2), (-sw / 2, ys, (h + sh) / 2)]
    f3 = [(1, 0, 3, 2)]  # facing +Y
    V, F = merge((v1, f1), (v2, f2), (v3, f3))
    mats = [0] * (len(f1) + len(f2)) + [1]
    return V, F, mats


def set_screen_uv(obj, face_index):
    """Give one face of obj the UVs 0..1 (a screen panel), corners in face order."""
    me = obj.data
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    p = me.polygons[face_index]
    corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for k, li in enumerate(p.loop_indices):
        layer.data[li].uv = corners[k % 4]
    return obj
