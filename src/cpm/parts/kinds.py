"""The part kinds (tiny low-poly meshes with pixel atlases) and the instancing that heaps
thousands of them into the bins cheaply.

Each kind has one source object `parts.src.<kind>` (hidden from render, never tagged) and one
Geometry Nodes group `parts.scatter.<kind>` that puts an instance of it on every point of an
instancer mesh, turned by the point attribute `rot` (Euler XYZ) and scaled by `scl`.
`Scatter` gathers points per stall and kind; `Scatter.finish` makes one instancer object per
(stall, kind), `parts.<stall>.heap.<kind>`, tagged `cpm_part=<kind>` and `cpm_instancer`, so
`parts-stalls` counts its instances and `low-poly` leaves it out of the face budgets.

A kind's material varies per instance through the Object Info node's Random output (Cycles
gives each instance its own): a brightness jitter, and for pale atlases a tint picked from a
short list (cable colours, plastics), or for boards a hue turn (green, blue, red, purple,
black solder mask).
"""
import math
from dataclasses import dataclass, field

import bpy
import numpy as np

from cpm.core import materials, palette, scene as cscene
from . import mesh, tex


@dataclass
class Kind:
    """A part kind: its size (x, y, z) in metres (built with its base on z 0), its atlas
    and the atlas's regions, its surface, how it varies, and how it lies in a heap."""
    name: str
    size: tuple
    canvas: object
    regions: dict
    shape: str = "box"
    roughness: float = 0.5
    metallic: float = 0.0
    tint: tuple = ()
    hsv: tuple = ()
    jitter: float = 0.12
    extra: dict = field(default_factory=dict)


def _kinds():
    k = [
        Kind("chip", (0.036, 0.014, 0.006), lambda: tex.chip(), {"+z": (0, 0, 24, 8), "y": (0, 8, 24, 4),
                                                                   "x": (24, 8, 8, 4), "-z": (24, 8, 8, 4)},
             roughness=0.65),
        Kind("qfp", (0.022, 0.022, 0.004), tex.qfp, {"+z": (0, 0, 16, 16), "-z": (0, 0, 16, 16), "*": (0, 16, 16, 4)},
             roughness=0.65),
        Kind("cpu", (0.04, 0.04, 0.005), tex.cpu, {"+z": (0, 0, 32, 32), "-z": (0, 0, 32, 32), "*": (0, 32, 32, 4)},
             roughness=0.3, metallic=0.3),
        Kind("cap", (0.012, 0.012, 0.02), tex.cap, {"+z": (0, 8, 8, 8), "-z": (0, 8, 8, 8), "*": (0, 0, 16, 8)},
             shape="prism", roughness=0.35,
             tint=("#2a4aaa", "#18181c", "#2a7a3a", "#5a2a8a", "#c8a020", "#202a6a")),
        Kind("ram", (0.133, 0.031, 0.003), tex.ram, {"+z": (0, 0, 64, 12), "-z": (0, 0, 64, 12), "*": (0, 12, 64, 4)},
             roughness=0.45),
        Kind("board", (0.10, 0.075, 0.004), lambda: tex.board(5), {"+z": (0, 0, 48, 40), "-z": (0, 0, 48, 40),
                                                                     "*": (48, 0, 16, 4)},
             roughness=0.75, hsv=((0.0, 1.0, 1.0), (0.25, 1.0, 1.0), (-0.38, 1.0, 1.2), (0.42, 1.0, 1.1),
                                 (0.0, 0.15, 0.45), (0.05, 1.0, 1.0))),
        Kind("gpu", (0.22, 0.10, 0.035), tex.gpu, {"+z": (0, 0, 48, 24), "-z": (0, 24, 48, 8), "y": (0, 24, 48, 8),
                                                   "x": (48, 0, 8, 24)},
             roughness=0.4),
        Kind("coil", (0.15, 0.15, 0.024), tex.coil, {"*": (0, 0, 16, 8)}, shape="ring", roughness=0.55,
             tint=("#18181c", "#c81a1a", "#1a3ac8", "#e0c020", "#e8e8e8", "#e06a10", "#1a8a3a", "#7a7a82",
                   "#18181c", "#18181c")),
        Kind("plug", (0.03, 0.016, 0.012), tex.plug, {"+z": (0, 0, 16, 8), "*": (0, 8, 16, 8)}, roughness=0.5),
        Kind("drive", (0.146, 0.102, 0.026), tex.drive, {"+z": (0, 0, 48, 32), "-z": (0, 32, 48, 8), "y": (0, 32, 48, 8),
                                                         "x": (48, 32, 16, 8)},
             roughness=0.6, metallic=0.3),
        Kind("fan", (0.08, 0.08, 0.025), tex.fan, {"z": (0, 0, 32, 32), "*": (0, 32, 32, 8)}, roughness=0.6),
        Kind("keyboard", (0.30, 0.11, 0.022), tex.keyboard, {"+z": (0, 0, 64, 24), "*": (0, 24, 64, 8)},
             roughness=0.6, tint=("#ffffff", "#ffffff", "#40404a", "#d8d0c0", "#9a9aa2")),
        Kind("psu", (0.15, 0.14, 0.086), tex.psu, {"z": (0, 0, 32, 32), "y": (0, 32, 32, 16), "x": (32, 0, 16, 16)},
             roughness=0.4, metallic=0.5),
        Kind("lcd", (0.06, 0.04, 0.005), tex.lcd, {"+z": (0, 0, 32, 24), "-z": (0, 0, 32, 24), "*": (0, 24, 32, 4)},
             roughness=0.6),
        Kind("ictube", (0.30, 0.013, 0.009), tex.ictube, {"x": (64, 0, 8, 8), "*": (0, 0, 64, 8)}, roughness=0.45),
        Kind("handheld", (0.06, 0.1, 0.018), tex.handheld, {"+z": (0, 0, 32, 48), "*": (0, 48, 32, 8)},
             roughness=0.5, tint=("#ffffff", "#e8d870", "#ff8a8a", "#8ab0ff", "#606068")),
    ]
    return {x.name: x for x in k}


KINDS = _kinds()
"""Name to Kind: 16 part kinds."""


def _vf(kind):
    sx, sy, sz = kind.size
    if kind.shape == "prism":
        return mesh.prism_vf(sx / 2.0, sz, sides=6)
    if kind.shape == "ring":
        return mesh.ring_vf(sx / 2.0 - sz / 2.0, sz / 2.0, seg=8, sides=4)
    return mesh.box_vf(sx, sy, sz)


def part_material(ctx, kind, img):
    """The kind's material: its atlas (Closest) with a per-instance jitter and tint or hue."""
    name = ctx.name("part.%s" % kind.name)
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = materials.pixel_surface(name, img, roughness=kind.roughness, metallic=kind.metallic)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    t = N.get(materials.NODE_TEX)
    b = N.get(materials.NODE_BSDF)
    # small glossy parts under a tube lamp a few decimetres away glare white at grazing angles
    b.inputs["Specular IOR Level"].default_value = 0.3
    info = N.new("ShaderNodeObjectInfo")
    col = t.outputs["Color"]
    if kind.tint or kind.hsv:
        ramp = N.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        vals = kind.tint or kind.hsv
        els = ramp.color_ramp.elements
        while len(els) < len(vals):
            els.new(0.5)
        for i, v in enumerate(vals):
            els[i].position = i / float(len(vals))
            if kind.tint:
                els[i].color = palette.rgba(v)
            else:
                els[i].color = (v[0] + 0.5, v[1], v[2], 1.0)
        L.new(info.outputs["Random"], ramp.inputs["Fac"])
        if kind.tint:
            mix = N.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            materials.sock(mix.inputs, "Factor_Float").default_value = 1.0
            L.new(col, materials.sock(mix.inputs, "A_Color"))
            L.new(ramp.outputs["Color"], materials.sock(mix.inputs, "B_Color"))
            col = materials.sock(mix.outputs, "Result_Color")
        else:
            sep = N.new("ShaderNodeSeparateColor")
            L.new(ramp.outputs["Color"], sep.inputs["Color"])
            hsv = N.new("ShaderNodeHueSaturation")
            L.new(sep.outputs[0], hsv.inputs["Hue"])
            L.new(sep.outputs[1], hsv.inputs["Saturation"])
            L.new(sep.outputs[2], hsv.inputs["Value"])
            L.new(col, hsv.inputs["Color"])
            col = hsv.outputs["Color"]
    if kind.jitter:
        # a second random from the instance's location, so tint and brightness do not move together
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 1.0 - kind.jitter
        mr.inputs["To Max"].default_value = 1.0 + kind.jitter
        noise = N.new("ShaderNodeTexWhiteNoise")
        noise.noise_dimensions = "3D"
        L.new(info.outputs["Location"], noise.inputs["Vector"])
        L.new(noise.outputs["Value"], mr.inputs["Value"])
        mix2 = N.new("ShaderNodeMix")
        mix2.data_type = "RGBA"
        mix2.blend_type = "MULTIPLY"
        materials.sock(mix2.inputs, "Factor_Float").default_value = 1.0
        L.new(col, materials.sock(mix2.inputs, "A_Color"))
        L.new(mr.outputs["Result"], materials.sock(mix2.inputs, "B_Color"))
        col = materials.sock(mix2.outputs, "Result_Color")
    L.new(col, b.inputs["Base Color"])
    return m


def scatter_group(ctx, src):
    """The Geometry Nodes group that instances `src` on every point, turned by the point
    attribute `rot` (Euler XYZ, radians) and scaled by `scl`."""
    name = ctx.name("scatter.%s" % src.name.split(".")[-1])
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    info = N.new("GeometryNodeObjectInfo")
    info.transform_space = "ORIGINAL"
    info.inputs["Object"].default_value = src
    info.inputs["As Instance"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints")
    ra = N.new("GeometryNodeInputNamedAttribute")
    ra.data_type = "FLOAT_VECTOR"
    ra.inputs["Name"].default_value = "rot"
    e2r = N.new("FunctionNodeEulerToRotation")
    sa = N.new("GeometryNodeInputNamedAttribute")
    sa.data_type = "FLOAT"
    sa.inputs["Name"].default_value = "scl"
    L.new(gi.outputs[0], iop.inputs["Points"])
    L.new(info.outputs["Geometry"], iop.inputs["Instance"])
    L.new(ra.outputs["Attribute"], e2r.inputs[0])
    L.new(e2r.outputs[0], iop.inputs["Rotation"])
    L.new(sa.outputs["Attribute"], iop.inputs["Scale"])
    L.new(iop.outputs[0], go.inputs[0])
    return ng


class Library:
    """The made kinds: source objects, materials and scatter groups, by kind name."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.src, self.mat, self.group = {}, {}, {}
        for name, k in KINDS.items():
            c = k.canvas()
            img = c.to_image(ctx.name("part.%s" % name))
            mat = part_material(ctx, k, img)
            v, f = _vf(k)
            o = mesh.atlas_mesh(ctx, "src.%s" % name, v, f, mat, k.regions, (c.w, c.h), (0.0, -30.0 - len(self.src), -5.0))
            o.hide_render = True
            o.hide_viewport = False
            self.src[name], self.mat[name] = o, mat
            self.group[name] = scatter_group(ctx, o)


class Scatter:
    """Points for the instancers, gathered per (stall, kind)."""

    def __init__(self, ctx, lib):
        self.ctx, self.lib = ctx, lib
        self.pts = {}

    def add(self, stall, kind, p, rot, scale):
        """One part of `kind` at world point p, Euler rot, uniform scale."""
        if kind not in KINDS:
            raise KeyError("unknown part kind %r" % kind)
        self.pts.setdefault((stall, kind), []).append((p[0], p[1], p[2], rot[0], rot[1], rot[2], scale))

    def count(self, stall=None):
        """Parts gathered (for one stall or all)."""
        return sum(len(v) for (s, _), v in self.pts.items() if stall is None or s == stall)

    def finish(self, origins):
        """Make one instancer object per (stall, kind) at origins[stall]; returns them."""
        out = []
        for (stall, kind), rows in sorted(self.pts.items()):
            a = np.array(rows, dtype=np.float64)
            ox, oy, oz = origins[stall]
            co = a[:, :3] - np.array([ox, oy, oz])
            name = self.ctx.name("%s.heap.%s" % (stall, kind))
            me = bpy.data.meshes.new(name)
            me.vertices.add(len(a))
            me.vertices.foreach_set("co", co.astype(np.float32).ravel())
            ra = me.attributes.new("rot", "FLOAT_VECTOR", "POINT")
            ra.data.foreach_set("vector", a[:, 3:6].astype(np.float32).ravel())
            sa = me.attributes.new("scl", "FLOAT", "POINT")
            sa.data.foreach_set("value", a[:, 6].astype(np.float32))
            me.update()
            o = bpy.data.objects.new(name, me)
            self.ctx.link(o)
            o.location = (ox, oy, oz)
            mod = o.modifiers.new(self.ctx.name("scatter"), "NODES")
            mod.node_group = self.lib.group[kind]
            cscene.tag(o, "cpm_part", kind)
            cscene.tag(o, "cpm_instancer", True)
            out.append(o)
        return out


# ----------------------------------------------------------------------------- filling a bin


def _rot2(x, y, yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return x * c - y * s, x * s + y * c


def fill_heap(sc, stall, rng, center, yaw, inner, floor_z, recipe, n, mound):
    """Heap n parts into a bin: centre (x, y) of its inner floor, yaw, inner (w, dp), the
    inner floor's z, recipe [(kind, weight)], mound (fill, peak, bumps) as `mesh.mound_height`.
    Parts lie on the mound's surface with random yaw, mostly flat, some tilted steeply,
    stacked a little. Returns n."""
    kinds = [k for k, _ in recipe]
    w = np.array([wt for _, wt in recipe], dtype=np.float64)
    w /= w.sum()
    # a shuffled deck keeps the mix at its weights (AGENTS.md: seeded draws clump)
    deck = []
    for k, wt in zip(kinds, w):
        deck += [k] * int(round(wt * n))
    while len(deck) < n:
        deck.append(kinds[int(np.argmax(w))])
    deck = deck[:n]
    rng.shuffle(deck)
    fill, peak, bumps = mound
    iw, idp = inner
    for i, k in enumerate(deck):
        kd = KINDS[k]
        half = max(kd.size[0], kd.size[1]) * 0.35
        mu = max(0.05, 1.0 - 2 * half / iw)
        mv = max(0.05, 1.0 - 2 * half / idp)
        u, v = rng.uniform(-1, 1), rng.uniform(-1, 1)
        h = mesh.mound_height(u, v, fill, peak, bumps)
        lx, ly = u * iw / 2 * mu, v * idp / 2 * mv
        dx, dy = _rot2(lx, ly, yaw)
        z = floor_z + h + rng.uniform(-0.3, 1.0) * kd.size[2] * 1.5
        steep = rng.random() < 0.18
        tilt = 0.9 if steep else 0.22
        rx = rng.normal(0, tilt)
        ry = rng.normal(0, tilt)
        if kd.shape == "ring":
            rx, ry = rx * 0.6, ry * 0.6
        s = rng.uniform(0.85, 1.15)
        rz = rng.uniform(0, 2 * math.pi)
        if kd.size[0] > 8 * kd.size[1]:
            # T11: a long thin part (an IC tube) lies nearly flat along the bin's long side, as
            # tubes are packed; at random tilts and turns they stood out of the box as a white
            # starburst (same draws, so the other parts keep their places)
            rx, ry = rx * 0.08, ry * 0.08
            rz = yaw + (0.0 if iw >= idp else math.pi / 2) + (rz - math.pi) * 0.04
            z = floor_z + h + abs(z - floor_z - h) * 0.3
        sc.add(stall, k, (center[0] + dx, center[1] + dy, max(floor_z, z)), (rx, ry, rz), s)
    return n


def fill_grid(sc, stall, rng, center, yaw, inner, floor_z, kind, gap=0.004, jitter=0.002):
    """Lay parts of one kind in neat rows in a tray (each turned to the tray). Returns the
    count."""
    kd = KINDS[kind]
    sx, sy = kd.size[0] + gap, kd.size[1] + gap
    nx, ny = max(1, int(inner[0] // sx)), max(1, int(inner[1] // sy))
    n = 0
    for j in range(ny):
        for i in range(nx):
            if rng.random() < 0.08:
                continue
            lx = (i - (nx - 1) / 2) * sx + rng.normal(0, jitter)
            ly = (j - (ny - 1) / 2) * sy + rng.normal(0, jitter)
            dx, dy = _rot2(lx, ly, yaw)
            sc.add(stall, kind, (center[0] + dx, center[1] + dy, floor_z), (0.0, 0.0, yaw + rng.normal(0, 0.04)), 1.0)
            n += 1
    return n


def fill_file(sc, stall, rng, center, yaw, inner, floor_z, kind, lean=0.12, spacing=1.6):
    """Stand parts of one kind on edge in rows along the bin's depth, like records in a crate
    (keyboards, drives, boards). Returns the count."""
    kd = KINDS[kind]
    length, depth, thick = kd.size
    rows = max(1, int(inner[0] // (length * 1.05)))
    step = thick * spacing
    per = max(1, int((inner[1] - 0.01) // step))
    n = 0
    for r in range(rows):
        lx = (r - (rows - 1) / 2) * length * 1.05
        for j in range(per):
            if rng.random() < 0.1:
                continue
            ly = -inner[1] / 2 + 0.005 + (j + 0.5) * step
            dx, dy = _rot2(lx, ly, yaw)
            rx = math.pi / 2 + rng.normal(0, lean)
            sc.add(stall, kind, (center[0] + dx, center[1] + dy, floor_z + depth / 2 * 0.98),
                   (rx, rng.normal(0, 0.03), yaw + rng.normal(0, 0.03)), 1.0)
            n += 1
    return n
