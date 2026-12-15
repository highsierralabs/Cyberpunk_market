"""The dev harness's neutral stage: a dark ground at the alley's size, a dim moonlight and a
dark world; optionally the pixel test wall, grey ghosts of the building masses (and of the
club's building and the far buildings), and a diagram of the layout (where every part of the
market goes), so one module can be seen alone and in place. Everything is in `CPM_stage`,
named `stage.`; the stage is never part of the delivered build.

Adapted from Cyberpunk_building (MIT), src/cpb/core/stage.py, 2026-12-14 (the test wall and
the ghost materials; the alley's stage and diagram are new).
"""
import math

import bpy

from . import font, geom, layout, materials, palette, pixel, render
from .scene import make_ctx

ROLE_COLORS = {"cook": "neon_orange", "merchant": "neon_cyan", "browser": "neon_green", "seated": "neon_yellow",
               "group": "neon_pink", "queue": "neon_magenta", "bouncer": "neon_red", "passer": "neon_white"}
"""The diagram's colour for each role's markers."""


def test_wall_canvas():
    """The test wall's 128 x 96 picture: one-texel checks, a colour ramp, text in every
    glyph of the font, the invented glyphs, and a frame: hard edges show at once."""
    c = pixel.Canvas(128, 96, "concrete_dark")
    for y in range(0, 16):
        for x in range(0, 128):
            if (x + y) % 2 == 0:
                c.pixel(x, y, "concrete_light")
    for i, name in enumerate(palette.NEON_SET):
        c.rect(2 + i * 13, 18, 12, 8, name)
    c.text("ABCDEFGHIJKLM", 2, 30, "neon_white")
    c.text("NOPQRSTUVWXYZ", 2, 40, "neon_white")
    c.text("0123456789.:!?", 2, 50, "neon_yellow")
    c.text(font.KANA_CHARS[:20], 2, 62, "neon_pink", spacing=1)
    c.text(font.KANA_CHARS[20:], 2, 72, "neon_cyan", spacing=1)
    c.dither("neon_blue", 0.25, region=(2, 84, 60, 10))
    c.dither("neon_green", 0.5, region=(64, 84, 62, 10))
    c.rect(0, 0, 128, 96, "neon_white", outline=True)
    return c


def build(sc=None, ground=True, lights=True, world=True, test_wall=False, ghosts=False, massing=False):
    """Make the stage into CPM_stage. Returns the stage's Ctx.

    ground: the alley's floor level from the far buildings to the club's back (its top just
    under z 0), and the cross street's road level (just under z -0.15). lights: a dim cool
    moonlight from high over the street end. world: a dark blue world. test_wall: the pixel
    test wall against the north face at the mouth (x 0 .. 4). ghosts: grey boxes of the
    building masses, the club's building and the far buildings. massing: the layout's diagram
    (`massing`)."""
    sc = sc or bpy.context.scene
    ctx = make_ctx("stage", sc)
    if ground:
        g = pixel.Canvas(64, 64, "asphalt").noise(0.25, seed=11)
        mat = materials.pixel_surface("stage.ground", g.to_image("stage.ground"), roughness=0.55)
        se = layout.STREET_END
        x0, x1 = se.kerb.x1, layout.CLUB_END.building.x1
        geom.box(ctx, "ground", (x1 - x0, 120.0, 0.2), ((x0 + x1) / 2, 0.0, -0.105), mat)
        x0 = se.far_buildings.x1 - 2.0
        geom.box(ctx, "ground_street", (se.kerb.x1 - x0, 120.0, 0.2), ((se.kerb.x1 + x0) / 2, 0.0, se.road_z - 0.105),
                 mat)
    if world:
        w = bpy.data.worlds.new("stage.world")
        bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value = palette.rgba("#1a2238")
        bg.inputs["Strength"].default_value = 1.0
        sc.world = w
    if lights:
        moon = bpy.data.lights.new("stage.moon", "SUN")
        moon.energy = 1.2
        moon.angle = math.radians(3.0)
        moon.color = palette.linear("#c8d4ff")
        mo = bpy.data.objects.new("stage.moon", moon)
        ctx.link(mo)
        mo.location = (-10.0, -3.0, 60.0)
        render.look_at(mo, (30.0, 0.5, 0.0))
        fill = bpy.data.lights.new("stage.fill", "SUN")
        fill.energy = 0.25
        fill.color = palette.linear("#ffd7b0")
        fo = bpy.data.objects.new("stage.fill", fill)
        ctx.link(fo)
        fo.location = (100.0, 2.0, 30.0)
        render.look_at(fo, (40.0, -1.0, 0.0))
    if test_wall:
        img = test_wall_canvas().to_image("stage.test_wall")
        mat = materials.pixel_surface("stage.test_wall", img, roughness=0.7, emission_image=img,
                                      emission_strength=0.6)
        # 128 x 96 texels at 32 a metre: 4 m x 3 m from x 0 and z 0, so the world-scaled
        # UVs show the picture exactly once on its face toward the aisle (-Y)
        geom.box(ctx, "test_wall", (4.0, 0.2, 3.0), (2.0, 4.3, 1.5), mat)
    if ghosts:
        _ghosts(ctx)
    if massing:
        _massing(ctx)
    return ctx


def _ghost(name, color, alpha=0.35, glow=0.4):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = materials.plain(name, color, roughness=0.9)
    b = m.node_tree.nodes.get(materials.NODE_BSDF)
    b.inputs["Emission Color"].default_value = palette.rgba(color)
    b.inputs["Emission Strength"].default_value = glow
    b.inputs["Alpha"].default_value = alpha
    return m


def _ghosts(ctx):
    """Grey boxes of the buildings: each mass (with its setback), the club's, the far ones."""
    grey = _ghost("stage.g_building", "concrete_light", 1.0, 0.05)
    for m in layout.BUILDING_MASSES:
        b = m.box
        if m.setback:
            s = layout.side_sign(m.side)
            geom.box_from(ctx, "g.%s_low" % m.name, layout.Box(b.x0, b.x1, b.y0, b.y1, 0.0, m.setback_z), grey)
            y0, y1 = (b.y0, b.y1 - m.setback) if s < 0 else (b.y0 + m.setback, b.y1)
            geom.box_from(ctx, "g.%s_top" % m.name, layout.Box(b.x0, b.x1, y0, y1, m.setback_z, m.height), grey)
        else:
            geom.box_from(ctx, "g.%s" % m.name, b, grey)
    geom.box_from(ctx, "g.club", layout.CLUB_END.building, grey)
    geom.box_from(ctx, "g.far", layout.STREET_END.far_buildings, grey)


def _massing(ctx):
    """The layout's diagram: stall footprints (food warm, parts cyan) and their counters,
    cooktops, seats, tables, a marker at every people anchor (a prism coloured by role with a
    nose toward its heading), sign slots, hologram volumes, cable spans and the stills'
    cameras with a line to their targets."""
    L = layout
    food = _ghost("stage.m_food", "warm_amber", 0.5, 0.6)
    parts = _ghost("stage.m_parts", "neon_blue", 0.5, 0.6)
    counter = _ghost("stage.m_counter", "warm_cream", 0.8, 0.5)
    cook = _ghost("stage.m_cooktop", "neon_red", 1.0, 2.0)
    seat = _ghost("stage.m_seat", "neon_yellow", 1.0, 1.5)
    table = _ghost("stage.m_table", "neon_white", 1.0, 1.0)
    slot = _ghost("stage.m_slot", "neon_pink", 0.7, 1.5)
    holo = _ghost("stage.m_holo", "neon_cyan", 0.25, 0.8)
    cable = _ghost("stage.m_cable", "steel", 1.0, 0.3)
    cam = _ghost("stage.m_cam", "neon_green", 1.0, 2.0)
    for k, s in L.STALL_SLOTS.items():
        fp = s.footprint
        geom.box_from(ctx, "m.stall_" + k, L.Box(fp.x0, fp.x1, fp.y0, fp.y1, 0.0, 0.05), food if s.kind == "food" else parts)
        geom.box_from(ctx, "m.counter_" + k, s.counter, counter)
    for k, c in L.COOKTOPS.items():
        geom.box(ctx, "m.cooktop_" + k, (0.45, 0.45, 0.15), (c.x, c.y, c.z + 0.075), cook)
    for k, st in L.SEATS.items():
        geom.prism(ctx, "m.seat_" + k, 0.18, st.z, (st.x, st.y, 0.0), seat, sides=6)
    for k, t in L.STANDING_TABLES.items():
        geom.prism(ctx, "m.table_" + k, t.radius, t.z, (t.x, t.y, 0.0), table, sides=8)
    for k, a in L.PEOPLE_ANCHORS.items():
        mat = _ghost("stage.m_role_" + a.role, ROLE_COLORS[a.role], 1.0, 1.5)
        h = 1.2 if a.seat_height else 1.7
        z = a.z + a.seat_height
        geom.prism(ctx, "m.person_" + k, 0.2, h, (a.x, a.y, z), mat, sides=6)
        fx, fy, _ = L.facing(a.heading)
        geom.box(ctx, "m.nose_" + k, (0.36, 0.08, 0.08), (a.x + fx * 0.3, a.y + fy * 0.3, z + h * 0.85), mat,
                 rotation=(0.0, 0.0, math.radians(a.heading)))
    for k, s in L.SIGN_SLOTS.items():
        geom.slot_panel(ctx, "m.slot_" + k, s, slot, offset=0.02)
    for k, h in L.HOLO_SLOTS.items():
        geom.slot_panel(ctx, "m.holo_" + k, h, holo)
    for k, c in L.CABLE_SPANS.items():
        geom.tube(ctx, "m.span_" + k, geom.catenary(c.p0, c.p1, c.sag, 8), 0.04, cable, sides=4)
    for k, s in L.STILLS.items():
        # the marker sits 0.6 m behind the camera and the aim line starts 1 m ahead of it, so
        # a render from the still's own place is not blocked by its marker
        d = [b - a for a, b in zip(s.location, s.target)]
        n = math.sqrt(sum(v * v for v in d))
        u = [v / n for v in d]
        geom.box(ctx, "m.still_" + k, (0.4, 0.4, 0.4), tuple(p - 0.6 * v for p, v in zip(s.location, u)), cam)
        geom.tube(ctx, "m.aim_" + k, [tuple(p + 1.0 * v for p, v in zip(s.location, u)), s.target], 0.03, cam, sides=4)
