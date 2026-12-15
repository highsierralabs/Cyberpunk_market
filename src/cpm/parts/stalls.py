"""The parts stalls: a table at the aisle with a riser, a steel rack (or a wall of monitors)
against the building face, a tarp or a sheet-metal awning on poles, lamps, and the dressing
of each stall type (chips, boards, cables, screens, repair, drives): bins and trays heaped
with parts, stacked monitors, hanging cables, spools, drawer cabinets, a repair bench, price
tags and a cardboard placard.

Every stall keeps its `work` box (layout.Stall.work) clear: the table and what stands on it
begin at d 1.3 from the face, the rack ends at d 0.45, lamps and cables hang over the table.
The only thing of this module in a work box is the repair merchant's stool, at the anchor
the layout gives (`support == "parts"`).
"""
import math

import bpy
import numpy as np

from cpm.core import geom, layout, materials, palette, scene as cscene
from . import kinds, mesh, screens, tex

WALL = 0.012


class Mats:
    """The stalls' shared materials and the sizes of their images."""

    def __init__(self, ctx):
        n = ctx.name

        def img(c, name):
            return c.to_image(n(name)), (c.w, c.h)

        self.ctx = ctx
        i, _ = img(tex.plywood(), "plywood")
        self.plywood = materials.pixel_surface(n("plywood"), i, roughness=0.7)
        i, _ = img(tex.steel(), "steel")
        self.steel = materials.pixel_surface(n("steel"), i, roughness=0.45, metallic=0.6)
        i, _ = img(tex.mat_top(), "mat")
        self.mat_top = materials.pixel_surface(n("mat"), i, roughness=0.8)
        i, self.crate_size = img(tex.crate(), "crate")
        self.crate = kinds.part_material(ctx, kinds.Kind(
            "crate", (1, 1, 1), None, {}, roughness=0.6,
            tint=("#2a5ad8", "#d83a2a", "#e0c030", "#3a9a4a", "#8a8a92", "#2a5ad8", "#e06a20", "#202024")), i)
        i, self.tray_size = img(tex.tray(), "tray")
        self.tray = materials.pixel_surface(n("tray"), i, roughness=0.6)
        self.cardboard, self.card_size = [], (32, 32)
        for k, lab in enumerate(("RAM", "JUNK", "", "IC", "PCB", "")):
            i, _ = img(tex.cardboard(k, lab), "cardboard.%d" % k)
            self.cardboard.append(materials.pixel_surface(n("cardboard.%d" % k), i, roughness=0.9))
        i, self.junk_size = img(tex.junk(1), "junk")
        self.junk = materials.pixel_surface(n("junk"), i, roughness=0.55, metallic=0.2)
        i, self.drawers_size = img(tex.drawers(), "drawers")
        self.drawers = materials.pixel_surface(n("drawers"), i, roughness=0.5)
        self.tarps = []
        for k, col in enumerate(("#1f4aa8", "#2f7a5a", "#b8501a", "#5a5a64", "#1a6a8a")):
            i, _ = img(tex.tarp(col, k), "tarp.%d" % k)
            m = materials.pixel_surface(n("tarp.%d" % k), i, roughness=0.35)
            self.tarps.append(m)
        i, _ = img(tex.corrugated(), "corrugated")
        self.corrugated = materials.pixel_surface(n("corrugated"), i, roughness=0.4, metallic=0.7)
        i, _ = img(tex.pegboard(), "pegboard")
        self.pegboard = materials.pixel_surface(n("pegboard"), i, roughness=0.8)
        self.cloth = []
        for k, col in enumerate(("#1a1a2a", "#3a1a2a", "#1a2a2a")):
            i, _ = img(tex.cloth(col, k), "cloth.%d" % k)
            self.cloth.append(materials.pixel_surface(n("cloth.%d" % k), i, roughness=0.9))
        self.tags_img = tex.tags().to_image(n("tags"))
        self.tags = materials.pixel_surface(n("tags"), self.tags_img, roughness=0.8)
        self.placards = {}
        cols = {"chips": "neon_red", "boards": "#1f6a3a", "cables": "#1a3ac8", "screens": "#8a1aa8",
                "repair": "#c83a1a", "drives": "#1a5a8a"}
        for sub in layout.PARTS_SUBS:
            i, _ = img(tex.placard(sub, cols[sub]), "placard.%s" % sub)
            self.placards[sub] = materials.pixel_surface(n("placard.%s" % sub), i, roughness=0.9)
        i, self.case_size = img(tex.metal_case(), "case")
        self.case = materials.pixel_surface(n("case"), i, roughness=0.4, metallic=0.5)
        self.bodies = []
        for k, col in enumerate(("#c8bfa6", "#8a8a90", "#2a2a30", "#b8b4a8")):
            cv = _body_canvas(col, k)
            i, self.body_size = img(cv, "monitor.%d" % k)
            self.bodies.append(materials.pixel_surface(n("monitor.%d" % k), i, roughness=0.55))
        self.cables = [materials.plain(n("cable.%s" % c[1:]), c, roughness=0.5)
                       for c in ("#18181c", "#c81a1a", "#1a3ac8", "#e0c020", "#e8e8e8", "#e06a10", "#1a8a3a")]
        self.black = materials.plain(n("black"), "#141418", roughness=0.5)
        self.chrome = materials.metal(n("chrome"), "#b8bcc4", roughness=0.2)
        self.lamps = {
            "cool": materials.neon("#d8f0ff", 3.0, name=n("lamp.cool")),
            "cyan": materials.neon("#7affe8", 3.0, name=n("lamp.cyan")),
            "green": materials.neon("#b8ffb0", 3.0, name=n("lamp.green")),
            "warm": materials.neon("warm_lamp", 4.0, name=n("lamp.warm")),
            "violet": materials.neon("#c8a0ff", 3.0, name=n("lamp.violet")),
        }
        self.spool = materials.pixel_surface(n("spool"), tex.plywood().to_image(n("spool")), roughness=0.8)


def _body_canvas(col, seed):
    from cpm.core import pixel
    c = pixel.Canvas(32, 32, col).noise(0.06, seed=seed)
    c.rect(0, 0, 32, 2, (1.0, 1.0, 1.0, 0.15)).rect(0, 30, 32, 2, (0.0, 0.0, 0.0, 0.25))
    for y in range(6, 26, 3):
        c.rect(24, y, 6, 1, (0.0, 0.0, 0.0, 0.4))
    c.rect(3, 27, 2, 2, "neon_green")
    return c


LAMP_COLORS = {"cool": "#d8f0ff", "cyan": "#7affe8", "green": "#b8ffb0", "warm": "#ffb36b", "violet": "#c8a0ff"}


class StallBuilder:
    """Builds one parts stall; see the module docstring."""

    def __init__(self, ctx, s, lib, scat, scr, mats):
        self.ctx, self.s, self.lib, self.scat, self.scr, self.m = ctx, s, lib, scat, scr, mats
        self.F = mesh.Frame(s)
        self.rng = ctx.child_rng(s.name)
        self.nr = np.random.default_rng(abs(hash_name(s.name)))
        self.n = 0
        self.bins = []
        self.x0, self.x1 = s.x0, s.x1

    # -- naming and tagging
    def nm(self, what):
        self.n += 1
        return "%s.%s.%03d" % (self.s.name, what, self.n)

    def body(self, o):
        return cscene.tag(o, "cpm_stall", self.s.name)

    def prop(self, o, kind):
        return cscene.tag(o, "cpm_prop", kind)

    # -- primitives
    def box(self, what, x, d, z0, sx, sd, sz, mat, rz=None):
        """A box from x, d (centre) and z0 (bottom), sizes along x, d and z."""
        F = self.F
        return geom.box(self.ctx, self.nm(what), (sx, sd, sz), F.p(x, d, z0 + sz / 2), mat,
                        rotation=(0.0, 0.0, F.rz if rz is None else rz))

    # -- the bin
    def bin(self, x, d, z, w, dp, h, style="crate", recipe=None, n=None, mode="heap", kind=None, tag=True,
            mound=None, card=None):
        """A bin, tray or box at (x, d) standing on z, w along x and dp along d, holding parts.
        style: crate, tray or box. mode: heap (recipe [(kind, weight)], n parts), grid or file
        (kind). Returns the bin object."""
        F, rng = self.F, self.rng
        yaw = F.rz + rng.uniform(-0.05, 0.05)
        v, f = mesh.open_box_vf(w, dp, h, WALL)
        mats = {"crate": [self.m.crate], "tray": [self.m.tray],
                "box": [self.m.cardboard[card if card is not None else rng.randrange(len(self.m.cardboard))]]}[style]
        size = {"crate": self.m.crate_size, "tray": self.m.tray_size, "box": self.m.card_size}[style]
        fm = [0] * len(f)
        iw, idp = w - 2 * WALL, dp - 2 * WALL
        if mode == "heap":
            fill = h * rng.uniform(0.55, 0.85)
            peak = h * rng.uniform(0.35, 0.75)
            bumps = [(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0.3, 0.6), h * rng.uniform(0.05, 0.2))
                     for _ in range(rng.randint(1, 3))]
            mound = (fill, peak, bumps)
            mv, mf = mesh.mound_vf(iw, idp, WALL, fill, peak, bumps)
            v, f = mesh.merge((v, f), (mv, mf))
            fm += [1] * len(mf)
            mats = mats + [self.m.junk]
        # a price tag on the front face
        tag_i = rng.randrange(len(tex.TAG_TEXTS))
        tw, th = 0.055, 0.036
        tx = rng.uniform(-w / 2 + tw, w / 2 - tw)
        ty = dp / 2 + 0.003
        tz = h * 0.35
        tv = [(tx - tw / 2, ty, tz), (tx + tw / 2, ty, tz), (tx + tw / 2, ty, tz + th), (tx - tw / 2, ty, tz + th)]
        v, f = mesh.merge((v, f), (tv, [(1, 0, 3, 2)]))
        mats = mats + [self.m.tags]
        fm += [len(mats) - 1]
        fr = [None] * (len(f) - 1) + [tex.tag_region(tag_i) + (64, 64)]
        o = mesh.atlas_mesh(self.ctx, self.nm("bin"), v, f, mats, {"*": "fit"}, size, F.p(x, d, z), (0.0, 0.0, yaw),
                            face_materials=fm, face_regions=fr)
        if mode == "heap":
            # the junk faces: their own projection over the inner floor
            pass
        if tag:
            cscene.tag(o, "cpm_bin", self.s.name)
        self.prop(o, "bin")
        cx, cy, _ = F.p(x, d, z)
        floor = z + WALL
        if mode == "heap":
            if n is None:
                # about 3.5 layers of parts over the inner floor, by the recipe's mean footprint
                tot = float(sum(wt for _, wt in recipe))
                foot = sum(wt / tot * kinds.KINDS[k].size[0] * kinds.KINDS[k].size[1] for k, wt in recipe)
                n = min(420, int(3.5 * iw * idp / foot))
            kinds.fill_heap(self.scat, self.s.name, self.nr, (cx, cy), yaw, (iw, idp), floor, recipe, max(n, 12), mound)
        elif mode == "grid":
            kinds.fill_grid(self.scat, self.s.name, self.nr, (cx, cy), yaw, (iw, idp), floor, kind)
        elif mode == "file":
            kinds.fill_file(self.scat, self.s.name, self.nr, (cx, cy), yaw, (iw, idp), floor, kind)
        self.bins.append(o)
        return o

    # -- furniture
    def table(self, top_mat=None, skirt=True, riser=True):
        """The table in the counter band (d 1.3 .. 2.0, top at COUNTER_Z) with legs, an
        optional cloth skirt and a riser along its back half."""
        F, s = self.F, self.s
        x0, x1 = s.x0 + 0.05, s.x1 - 0.05
        cx, w = (x0 + x1) / 2, x1 - x0
        z = layout.COUNTER_Z
        self.body(self.box("table", cx, 1.65, z - 0.035, w, 0.7, 0.035, top_mat or self.m.plywood))
        for lx in (x0 + 0.04, x1 - 0.04):
            for ld in (1.34, 1.96):
                self.box("leg", lx, ld, 0.0, 0.04, 0.04, z - 0.035, self.m.steel)
        if skirt:
            mat = self.m.cloth[self.rng.randrange(len(self.m.cloth))]
            o = geom.panel(self.ctx, self.nm("skirt"), (w, z - 0.12), F.p(cx, 2.005, (z - 0.12) / 2 + 0.1),
                           normal=(0.0, s.sign * -1.0, 0.0), material=mat, uv="box")
            self.body(o)
        if riser:
            self.body(self.box("riser", cx, 1.47, z, w - 0.04, 0.3, 0.14, self.m.plywood))
        return z

    def rack(self, shelves=(0.32, 0.78, 1.24, 1.7, 2.1), x0=None, x1=None):
        """A steel rack in the back band (d 0.03 .. 0.43). Returns the shelves' top z."""
        s = self.s
        x0 = s.x0 + 0.06 if x0 is None else x0
        x1 = s.x1 - 0.06 if x1 is None else x1
        w, cx = x1 - x0, (x0 + x1) / 2
        posts = [x0 + 0.02, x1 - 0.02] + ([cx] if w > 2.2 else [])
        V, Fc = [], []
        for px in posts:
            for pd in (0.05, 0.41):
                v, f = mesh.box_vf(0.035, 0.035, shelves[-1] + 0.02, px - cx, pd - 0.23, 0.0)
                V, Fc = mesh.merge((V, Fc), (v, f))
        tops = []
        for z in shelves:
            v, f = mesh.box_vf(w, 0.4, 0.025, 0.0, 0.0, z - 0.025)
            V, Fc = mesh.merge((V, Fc), (v, f))
            tops.append(z)
        # local y here runs along d; north turns by pi, which flips d: build symmetric in d
        o = geom.mesh_object(self.ctx, self.nm("rack"), V, Fc, self.m.steel, location=self.F.p(cx, 0.23, 0.0),
                             rotation=(0.0, 0.0, self.F.rz))
        self.body(o)
        self.prop(o, "shelf")
        return tops

    def cover(self):
        """The awning: a sagging tarp or a sheet-metal roof from the wall (awning_z + 0.25) to
        the awning edge (awning_z, d = 2.35), on two poles and a front bar."""
        F, s, rng = self.F, self.s, self.rng
        az = s.awning_z
        x0, x1 = s.x0 - 0.1, s.x1 + 0.1
        dmax = layout.STALL_DEPTH + layout.AWNING_OVERHANG
        tarp = rng.random() < 0.65
        nx, nd = 6, 3
        V, Fc = [], []
        for j in range(nd + 1):
            for i in range(nx + 1):
                x = x0 + (x1 - x0) * i / nx
                d = dmax * j / nd
                z = az + 0.25 * (1 - d / dmax)
                if tarp and 0 < i < nx and 0 < j < nd:
                    z -= 0.07 * math.sin(math.pi * i / nx) * math.sin(math.pi * j / nd) + rng.uniform(0, 0.02)
                V.append((x, F.y(d), z))
        for j in range(nd):
            for i in range(nx):
                a = j * (nx + 1) + i
                q = (a, a + 1, a + nx + 2, a + nx + 1)
                Fc.append(q if s.side == "south" else tuple(reversed(q)))
        mat = self.m.tarps[rng.randrange(len(self.m.tarps))] if tarp else self.m.corrugated
        o = geom.mesh_object(self.ctx, self.nm("awning"), V, Fc, mat, uv="box")
        self.body(o)
        self.prop(o, "tarp" if tarp else "awning")
        # poles at the stall's front corners and a bar under the awning's edge
        for px in (s.x0 + 0.04, s.x1 - 0.04):
            self.body(self.box("pole", px, 1.98, 0.0, 0.04, 0.04, az + 0.04, self.m.steel))
        self.body(self.box("bar", (s.x0 + s.x1) / 2, 2.0, az - 0.05, s.x1 - s.x0, 0.035, 0.035, self.m.steel))
        return az

    def lamp(self, x, kind="cool", style="tube", power=None):
        """A lamp over the table: a fluorescent tube (with a downward area light) or a bare bulb
        on a cord (with a point light), tagged `cpm_module_light=stall`."""
        F, s = self.F, self.s
        az = s.awning_z
        col = LAMP_COLORS[kind]
        mat = self.m.lamps[kind]
        if style == "tube":
            z = az - 0.12
            o = self.box("tube", x, 1.75, z, 0.7, 0.04, 0.035, mat)
            self.box("tube_hood", x, 1.75, z + 0.035, 0.74, 0.08, 0.02, self.m.steel)
            ld = bpy.data.lights.new(self.ctx.name(self.nm("light")), "AREA")
            ld.shape = "RECTANGLE"
            ld.size, ld.size_y = 0.7, 0.1
            ld.energy = power or 45.0
            ld.color = palette.linear(col)
            lo = bpy.data.objects.new(ld.name, ld)
            self.ctx.link(lo)
            lo.location = F.p(x, 1.75, z - 0.01)
            lo.rotation_euler = (0.0, 0.0, F.rz)
            if hasattr(lo, "visible_volume_scatter"):
                lo.visible_volume_scatter = False
        else:
            z = az - 0.35
            o = geom.prism(self.ctx, self.nm("bulb"), 0.03, 0.07, F.p(x, 1.7, z), mat, sides=6)
            geom.tube(self.ctx, self.nm("cord"), [F.p(x, 1.7, z + 0.07), F.p(x, 1.7, az + 0.05)], 0.004,
                      self.m.black, sides=4)
            ld = bpy.data.lights.new(self.ctx.name(self.nm("light")), "POINT")
            ld.energy = power or 22.0
            ld.shadow_soft_size = 0.04
            ld.color = palette.linear(col)
            lo = bpy.data.objects.new(ld.name, ld)
            self.ctx.link(lo)
            lo.location = F.p(x, 1.7, z - 0.03)
        cscene.tag(lo, "cpm_module_light", "stall")
        self.prop(o, "lamp")
        return lo

    def placard(self):
        """The stall's cardboard placard hung on the table front, a little off centre."""
        F, s = self.F, self.s
        x = s.cx + self.rng.uniform(-0.3, 0.3) * s.width / 3
        o = geom.panel(self.ctx, self.nm("placard"), (0.56, 0.28), F.p(x, 2.012, 0.68),
                       normal=(0.0, -s.sign, 0.0), material=self.m.placards[s.sub], uv="fit")
        self.prop(o, "sign")
        return o

    def monitor(self, x, d, z, prefer=None, size=None, flat=False, rz_jit=0.08):
        """A monitor at (x, d) on z, facing the aisle."""
        rng = self.rng
        w, h, dp = size or rng.choice(((0.36, 0.3, 0.36), (0.3, 0.26, 0.32), (0.4, 0.33, 0.38), (0.26, 0.22, 0.26)))
        body = self.m.bodies[rng.randrange(len(self.m.bodies))]
        mat = self.scr.pick(rng, prefer)
        o = screens.monitor(self.ctx, self.nm("monitor"), body, self.m.body_size, mat, self.F.p(x, d, z),
                            self.F.rz + rng.uniform(-rz_jit, rz_jit), w=w, h=h, depth=dp, flat=flat)
        return o, (w, h, dp)

    def hanging_cable(self, x, d, z_top, drop, width, mat):
        """A loop of cable hanging from the bar: down, round and up."""
        F = self.F
        pts = []
        for k in range(9):
            t = k / 8.0
            xx = x - width / 2 + width * t
            zz = z_top - drop * math.sin(math.pi * t) ** 0.8
            pts.append(F.p(xx, d + 0.01 * math.sin(7 * t), zz))
        o = geom.tube(self.ctx, self.nm("cable"), pts, 0.007, mat, sides=4)
        self.prop(o, "cable")
        return o

    def spool(self, x, d, z, r=0.22, wdt=0.2, mat=None):
        """A cable drum standing on its rim, axis along x."""
        F = self.F
        cable = mat or self.m.cables[self.rng.randrange(len(self.m.cables))]
        for k, off in enumerate((-wdt / 2, wdt / 2 - 0.02)):
            geom.prism(self.ctx, self.nm("spool"), r, 0.02, F.p(x + off, d, z + r), self.m.spool, sides=8,
                       rotation=(0.0, math.pi / 2, 0.0))
        o = geom.prism(self.ctx, self.nm("spool"), r * 0.8, wdt - 0.04, F.p(x - wdt / 2 + 0.02, d, z + r), cable,
                       sides=8, rotation=(0.0, math.pi / 2, 0.0))
        self.prop(o, "spool")
        return o

    def drawers(self, x, d, z, w=0.34, h=0.3, dp=0.3):
        """A small-parts drawer cabinet."""
        v, f = mesh.box_vf(w, dp, h)
        o = mesh.atlas_mesh(self.ctx, self.nm("drawers"), v, f, self.m.drawers, {"+y": "fit", "*": (0, 0, 4, 4)},
                            self.m.drawers_size, self.F.p(x, d, z), (0.0, 0.0, self.F.rz))
        self.prop(o, "drawers")
        return o

    def part(self, kind, x, d, z, rot=(0.0, 0.0, 0.0), scale=1.0):
        """One loose part (an instance) at (x, d, z) in the stall's frame; rot in the stall's
        frame (z turned by the frame)."""
        p = self.F.p(x, d, z)
        self.scat.add(self.s.name, kind, p, (rot[0], rot[1], rot[2] + self.F.rz), scale)

    # -- the stall
    def build(self):
        """The whole stall."""
        s, rng = self.s, self.rng
        self.cover()
        getattr(self, "_" + s.sub)()
        self.placard()
        if s.sub != "cables":
            # a few stray cables looped over the front bar
            for k in range(rng.randint(1, 3)):
                self.hanging_cable(rng.uniform(s.x0 + 0.2, s.x1 - 0.2), 2.0, s.awning_z - 0.05,
                                   rng.uniform(0.15, 0.4), rng.uniform(0.1, 0.2),
                                   self.m.cables[rng.randrange(len(self.m.cables))])
        return self.bins

    # -- sub-kinds ---------------------------------------------------------------------------

    def _table_rows(self, back, front, z, riser_z):
        """Bins along the riser (back row, d 1.47) and the table's front row (d 1.81, 0.3 deep):
        back and front are lists of (width, bin kwargs), cycled left to right until the row is
        full, the leftover spread as gaps."""
        for row, d, zz, dp in ((back, 1.47, riser_z, None), (front, 1.81, z, 0.3)):
            if row:
                self._fill_row(row, d, zz, dp)

    def _fill_row(self, choices, d, z, dp=None):
        s, rng = self.s, self.rng
        room = s.width - 0.12
        picks, used = [], 0.0
        i = rng.randrange(len(choices))
        while True:
            w, kw = choices[i % len(choices)]
            w = w * rng.uniform(0.92, 1.08)
            if used + w + 0.015 * len(picks) > room:
                break
            picks.append((w, kw))
            used += w
            i += 1
        gap = (room - used) / max(1, len(picks))
        x = s.x0 + 0.06 + gap / 2
        for w, kw in picks:
            kw = dict(kw)
            if dp is not None:
                kw["dp"] = dp
            self.bin(x + w / 2, d, z, w, **kw)
            x += w + gap

    def _shelf_items(self, tops, fillers):
        """Fill each rack shelf left to right with items from fillers (callables taking x, d,
        z, w and returning the width used)."""
        s = self.s
        for k, z in enumerate(tops[:-1]):
            x = s.x0 + 0.1
            i = 0
            while x < s.x1 - 0.3:
                fn = fillers[(k + i) % len(fillers)]
                used = fn(x, 0.23, z)
                x += used + 0.03
                i += 1

    def _crate_on_shelf(self, recipe, h=0.16):
        def fn(x, d, z):
            w = self.rng.choice((0.36, 0.4, 0.3))
            if x + w > self.s.x1 - 0.08:
                return 0.4
            self.bin(x + w / 2, d, z, w, 0.34, h, style=self.rng.choice(("crate", "crate", "box")), recipe=recipe)
            return w
        return fn

    def _shelf_monitor(self, prefer):
        def fn(x, d, z):
            if x + 0.3 > self.s.x1 - 0.08:
                return 0.4
            self.monitor(x + 0.15, d, z, prefer=prefer, size=(0.26, 0.22, 0.26))
            return 0.3
        return fn

    def _chips(self):
        z = self.table()
        rz = z + 0.14
        chips = [("chip", 6), ("qfp", 2), ("cap", 3), ("cpu", 1)]
        caps = [("cap", 5), ("chip", 2)]
        back = [(0.34, dict(dp=0.26, h=0.11, recipe=chips)), (0.3, dict(dp=0.26, h=0.11, style="box", recipe=[("ictube", 1)], n=40)),
                (0.34, dict(dp=0.26, h=0.11, recipe=caps)), (0.34, dict(dp=0.26, h=0.11, recipe=chips))]
        front = [(0.3, dict(dp=0.24, h=0.035, style="tray", mode="grid", kind="chip")),
                 (0.3, dict(dp=0.24, h=0.08, recipe=chips)),
                 (0.3, dict(dp=0.24, h=0.035, style="tray", mode="grid", kind="cpu")),
                 (0.3, dict(dp=0.24, h=0.035, style="tray", mode="grid", kind="qfp")),
                 (0.3, dict(dp=0.24, h=0.08, recipe=caps))]
        self._fit(back, front, z, rz)
        tops = self.rack()

        def drawers(x, d, zz):
            if x + 0.34 > self.s.x1 - 0.08:
                return 0.4
            self.drawers(x + 0.17, d, zz)
            if self.rng.random() < 0.5:
                self.drawers(x + 0.17, d, zz + 0.3, h=0.12)
            return 0.34
        self._shelf_items(tops, [drawers, self._crate_on_shelf(chips), self._shelf_monitor(("hex", "ad")),
                                 drawers, self._crate_on_shelf(caps)])
        self._lamps(("cool", "cyan"))

    def _boards(self):
        z = self.table()
        rz = z + 0.14
        boards = [("board", 6), ("ram", 3), ("lcd", 2)]
        back = [(0.42, dict(dp=0.28, h=0.05, mode="file", kind="board")),
                (0.36, dict(dp=0.26, h=0.12, recipe=boards)),
                (0.36, dict(dp=0.26, h=0.12, recipe=[("ram", 3), ("board", 1)])),
                (0.36, dict(dp=0.26, h=0.12, recipe=boards))]
        front = [(0.36, dict(dp=0.26, h=0.09, recipe=boards)),
                 (0.32, dict(dp=0.24, h=0.03, style="tray", mode="grid", kind="ram")),
                 (0.4, dict(dp=0.26, h=0.1, recipe=[("board", 3), ("gpu", 1)], n=40)),
                 (0.3, dict(dp=0.24, h=0.035, style="tray", mode="grid", kind="lcd"))]
        self._fit(back, front, z, rz)
        tops = self.rack(shelves=(0.32, 0.78, 1.24, 1.7))
        self._shelf_items(tops, [self._crate_on_shelf([("gpu", 1), ("board", 2)], 0.18),
                                 self._crate_on_shelf(boards)])
        # boards hung on the pegboard above the rack
        s = self.s
        peg = self.box("pegboard", s.cx, 0.02, 1.72, s.width - 0.15, 0.02, 0.5, self.m.pegboard)
        self.prop(peg, "pegboard")
        x = s.x0 + 0.15
        while x < s.x1 - 0.15:
            k = self.rng.choice(("board", "board", "ram", "gpu", "lcd"))
            self.part(k, x, 0.05, 1.78 + self.rng.uniform(0, 0.25), (math.pi / 2, 0.0, self.rng.uniform(-0.15, 0.15)))
            x += kinds.KINDS[k].size[0] + 0.05
        self._lamps(("green", "cool"))

    def _cables(self):
        z = self.table(riser=True)
        rz = z + 0.14
        coils = [("coil", 5), ("plug", 1)]
        back = [(0.4, dict(dp=0.28, h=0.14, recipe=coils, n=26)), (0.4, dict(dp=0.28, h=0.14, recipe=coils, n=26)),
                (0.4, dict(dp=0.28, h=0.14, recipe=coils, n=26))]
        front = [(0.3, dict(dp=0.24, h=0.035, style="tray", mode="grid", kind="plug")),
                 (0.4, dict(dp=0.26, h=0.1, recipe=coils, n=22)),
                 (0.34, dict(dp=0.24, h=0.08, recipe=[("plug", 4), ("coil", 1)])),
                 (0.4, dict(dp=0.26, h=0.1, recipe=coils, n=22))]
        self._fit(back, front, z, rz)
        s, rng = self.s, self.rng
        # coils hung on the wall and on the bar
        x = s.x0 + 0.2
        while x < s.x1 - 0.15:
            for zz in (1.1, 1.55, 2.0):
                if rng.random() < 0.8:
                    self.part("coil", x, 0.06, zz - 0.07, (math.pi / 2 + rng.uniform(-0.2, 0.2), 0.0, 0.0),
                              rng.uniform(0.9, 1.5))
            x += 0.2 + rng.uniform(0, 0.05)
        hook = self.box("hookrail", s.cx, 0.03, 0.9, s.width - 0.2, 0.03, 1.2, self.m.pegboard)
        self.prop(hook, "pegboard")
        for k in range(int(s.width / 0.22)):
            xx = s.x0 + 0.15 + k * 0.22
            self.hanging_cable(xx, 2.0, s.awning_z - 0.05, rng.uniform(0.25, 0.6), rng.uniform(0.12, 0.2),
                               self.m.cables[rng.randrange(len(self.m.cables))])
        # spools under the table and at its ends
        for k in range(max(2, int(s.width / 0.8))):
            self.spool(s.x0 + 0.35 + k * 0.7, 1.68, 0.0, r=rng.uniform(0.16, 0.24))
        self._lamps(("warm",), style="bulb")

    def _screens(self):
        z = self.table(skirt=False)
        rz = z + 0.14
        s, rng = self.s, self.rng
        small = [("handheld", 2), ("lcd", 3)]
        back = []
        front = [(0.4, dict(dp=0.26, h=0.1, recipe=small, n=30)),
                 (0.42, dict(dp=0.28, h=0.075, mode="file", kind="keyboard")),
                 (0.36, dict(dp=0.26, h=0.1, recipe=small, n=30))]
        self._fit(back, front, z, rz)
        # monitors along the riser
        x = s.x0 + 0.25
        while x < s.x1 - 0.25:
            _, (w, h, dp) = self.monitor(x, 1.47, rz, size=rng.choice(((0.3, 0.26, 0.3), (0.36, 0.3, 0.3))),
                                         flat=rng.random() < 0.25)
            x += w + 0.06
        # the wall of monitors in the back band
        base = self.box("pallet", s.cx, 0.23, 0.0, s.width - 0.1, 0.42, 0.22, self.m.plywood)
        self.prop(base, "pallet")
        self.body(base)
        for row in range(5):
            x = s.x0 + 0.1 + rng.uniform(0, 0.08)
            zz = 0.22 + row * 0.33
            while x < s.x1 - 0.3:
                size = rng.choice(((0.36, 0.3, 0.36), (0.3, 0.26, 0.32), (0.4, 0.31, 0.38)))
                if x + size[0] > s.x1 - 0.05:
                    break
                if row == 4 and rng.random() < 0.3:
                    x += size[0]
                    continue
                self.monitor(x + size[0] / 2, 0.24, zz, size=size, rz_jit=0.12)
                x += size[0] + 0.02
        # bins of small screens under the table
        self.bin(s.x0 + 0.35, 1.68, 0.0, 0.44, 0.34, 0.08, style="crate", mode="file", kind="keyboard")
        self.bin(s.x1 - 0.35, 1.68, 0.0, 0.4, 0.34, 0.18, style="box", recipe=small, n=40)
        self._lamps(("violet",), power=25.0)

    def _repair(self):
        z = self.table(top_mat=self.m.mat_top, skirt=False, riser=False)
        s, rng, F = self.s, self.rng, self.F
        small = [("chip", 3), ("cap", 3), ("qfp", 1), ("plug", 1), ("lcd", 1)]
        # parts trays at the bench's ends
        self.bin(s.x0 + 0.25, 1.5, z, 0.3, 0.22, 0.06, style="tray", recipe=small, n=60)
        self.bin(s.x0 + 0.25, 1.82, z, 0.3, 0.22, 0.06, style="tray", recipe=small, n=60)
        self.bin(s.x1 - 0.25, 1.5, z, 0.3, 0.22, 0.06, style="crate", recipe=[("board", 2), ("drive", 1)], n=14)
        self.bin(s.x1 - 0.25, 1.82, z, 0.28, 0.2, 0.035, style="tray", mode="grid", kind="chip")
        # the opened machine: a case lying open with its board showing
        mx = s.cx - 0.25
        v, f = mesh.open_box_vf(0.42, 0.36, 0.12, 0.01)
        case = mesh.atlas_mesh(self.ctx, self.nm("machine"), v, f, self.m.case, {"+z": (0, 0, 32, 32), "*": (32, 32, 32, 32)},
                               self.m.case_size, F.p(mx, 1.62, z), (0.0, 0.0, F.rz + 0.2))
        self.prop(case, "machine")
        lid = self.box("lid", mx + 0.32, 1.62, z, 0.02, 0.36, 0.3, self.m.case, rz=F.rz + 0.2)
        self.prop(lid, "machine")
        for k in range(3):
            self.part("ram", mx - 0.1 + k * 0.03, 1.62, z + 0.03, (math.pi / 2, 0.0, math.pi / 2))
        # the oscilloscope and a small monitor
        self.monitor(s.cx + 0.25, 1.48, z, prefer=("scope",), size=(0.26, 0.2, 0.28))
        self.monitor(s.x1 - 0.6, 1.48, z, prefer=("boot_g", "bars"), size=(0.3, 0.26, 0.3))
        # soldering station and iron
        st = self.box("station", s.cx + 0.25, 1.85, z, 0.14, 0.1, 0.08, self.m.black)
        self.prop(st, "solder_station")
        geom.tube(self.ctx, self.nm("iron"), [F.p(s.cx + 0.12, 1.88, z + 0.03), F.p(s.cx + 0.0, 1.92, z + 0.09)], 0.008,
                  self.m.chrome, sides=4)
        geom.tube(self.ctx, self.nm("iron_lead"), [F.p(s.cx + 0.2, 1.85, z + 0.04), F.p(s.cx + 0.1, 1.82, z + 0.02),
                                                   F.p(s.cx + 0.12, 1.88, z + 0.03)], 0.004, self.m.black, sides=4)
        # the magnifier lamp: a post, an arm and a ring that glows, a spot light under it
        bx, bd = s.cx - 0.05, 1.92
        geom.tube(self.ctx, self.nm("lamp_arm"), [F.p(bx, bd, z), F.p(bx, bd, z + 0.45), F.p(bx - 0.15, bd - 0.25, z + 0.55),
                                                  F.p(bx - 0.2, bd - 0.3, z + 0.42)], 0.012, self.m.steel, sides=4)
        ring = geom.prism(self.ctx, self.nm("magnifier"), 0.08, 0.025, F.p(bx - 0.2, bd - 0.3, z + 0.38),
                          self.m.lamps["cool"], sides=8)
        self.prop(ring, "lamp")
        ld = bpy.data.lights.new(self.ctx.name(self.nm("light")), "SPOT")
        ld.energy = 30.0
        ld.spot_size = math.radians(70)
        ld.shadow_soft_size = 0.05
        ld.color = palette.linear("#e8f4ff")
        lo = bpy.data.objects.new(ld.name, ld)
        self.ctx.link(lo)
        lo.location = F.p(bx - 0.2, bd - 0.3, z + 0.36)
        cscene.tag(lo, "cpm_module_light", "stall")
        # the back: pegboard with tools, drawers and crates of machines waiting
        peg = self.box("pegboard", s.cx, 0.02, 0.9, s.width - 0.15, 0.02, 1.2, self.m.pegboard)
        self.prop(peg, "pegboard")
        for k in range(int(s.width / 0.25)):
            xx = s.x0 + 0.2 + k * 0.25
            geom.tube(self.ctx, self.nm("tool"), [F.p(xx, 0.04, 1.6), F.p(xx + rng.uniform(-0.03, 0.03), 0.05, 1.6 - rng.uniform(0.15, 0.3))],
                      0.01, rng.choice((self.m.steel, self.m.chrome, self.m.cables[1], self.m.cables[3])), sides=4)
        tops = self.rack(shelves=(0.3, 0.75), x0=s.x0 + 0.06, x1=s.x1 - 0.06)
        x = s.x0 + 0.1
        while x < s.x1 - 0.4:
            self.drawers(x + 0.17, 0.23, tops[1], h=0.3)
            x += 0.4
        self._shelf_items(tops[:1] + [0.75], [self._crate_on_shelf([("drive", 1), ("board", 2), ("psu", 1)], 0.2)])
        # the merchant's stool at the anchor (layout: support "parts")
        for a in layout.anchors_supported_by("parts").values():
            if a.stall == s.name:
                self.stool(a)
        self._lamps(("warm",), style="bulb", power=14.0)

    def _drives(self):
        z = self.table()
        rz = z + 0.14
        s, rng = self.s, self.rng
        back = [(0.46, dict(dp=0.28, h=0.07, mode="file", kind="drive")),
                (0.4, dict(dp=0.28, h=0.12, recipe=[("fan", 3), ("drive", 1)], n=30)),
                (0.46, dict(dp=0.28, h=0.07, style="box", mode="file", kind="drive"))]
        front = [(0.4, dict(dp=0.26, h=0.1, recipe=[("drive", 3), ("fan", 1)], n=24)),
                 (0.34, dict(dp=0.24, h=0.08, recipe=[("fan", 2), ("plug", 1)], n=28)),
                 (0.4, dict(dp=0.26, h=0.1, recipe=[("drive", 3), ("lcd", 1)], n=24))]
        self._fit(back, front, z, rz)
        tops = self.rack()
        # stacks of power supplies and drives on the shelves
        for k, zz in enumerate(tops[:-1]):
            x = s.x0 + 0.15
            while x < s.x1 - 0.2:
                kind = rng.choice(("psu", "drive", "drive"))
                kd = kinds.KINDS[kind]
                for j in range(rng.randint(2, 4 if kind == "psu" else 8)):
                    if zz + (j + 1) * kd.size[2] > (tops[k + 1] - 0.05):
                        break
                    self.part(kind, x + rng.uniform(-0.01, 0.01), 0.23, zz + j * kd.size[2],
                              (0.0, 0.0, rng.uniform(-0.08, 0.08)))
                x += kd.size[0] + 0.05
        self.monitor(s.x1 - 0.3, 0.23, tops[-1], prefer=("disk",), size=(0.3, 0.26, 0.3))
        self.bin(s.cx, 1.68, 0.0, 0.44, 0.34, 0.08, style="crate", mode="file", kind="keyboard")
        self._lamps(("cool",))

    # -- helpers
    def _fit(self, back, front, z, rz):
        """Lay both rows of bins on the table (see `_table_rows`)."""
        self._table_rows(back, front, z, rz)

    def _lamps(self, colors, style="tube", power=None):
        s = self.s
        n = 2 if s.width > 2.7 else 1
        for k in range(n):
            x = s.x0 + s.width * (k + 0.5) / n
            self.lamp(x, colors[k % len(colors)], style=style, power=power)

    def stool(self, a):
        """A merchant's stool under a seated anchor: a seat at a.seat_height on a post and a
        cross foot."""
        top = a.seat_height
        seat = geom.prism(self.ctx, self.nm("stool"), 0.17, 0.05, (a.x, a.y, top - 0.05), self.m.black, sides=8)
        geom.prism(self.ctx, self.nm("stool_post"), 0.025, top - 0.05, (a.x, a.y, 0.0), self.m.chrome, sides=6)
        geom.box(self.ctx, self.nm("stool_foot"), (0.4, 0.04, 0.03), (a.x, a.y, 0.015), self.m.steel)
        geom.box(self.ctx, self.nm("stool_foot"), (0.04, 0.4, 0.03), (a.x, a.y, 0.015), self.m.steel)
        self.prop(seat, "stool")
        return seat


def hash_name(name):
    """A stable integer from a name (Python's hash() is salted per process)."""
    import zlib
    return zlib.crc32(name.encode("utf-8"))
