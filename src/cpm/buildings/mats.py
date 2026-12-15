"""The buildings' materials, each made once per build from the textures in `tex` and named
`buildings.<key>`. `Mats.standard()` makes the set the builders use, keyed by short names.

Panes are a pixel frame over thin glass: where the pane texture's alpha is 1 the frame's paint
(Principled), where it is 0 glass made of Transparent mixed with Glossy by a Fresnel factor
(no refraction, so the room behind reads straight through; AGENTS.md: a one-sided sheet reads
better that way). Rooms are `core.materials.emissive_backdrop` atlases; three television
materials share the television atlas and flicker on their own seeds. Aircraft lights blink
slowly on four phases.
"""
from cpm.core import anim, materials

from . import plan, tex

ROOM_STRENGTH = {"warm": 1.6, "tv": 1.3, "fluoro": 1.4, "neon": 1.7, "grow": 1.5, "blinds": 1.4,
                 "dark": 0.07, "dark2": 0.05}
"""Emission strength of each room kind (AGENTS.md: keep emission low, the glow comes from bloom)."""
WALL_ROUGHNESS = {"tile": 0.38, "tile_pink": 0.38, "mosaic": 0.42, "clad": 0.35}
"""Rain-wet walls: glazed tiles and cladding nearly glossy, render and brick less (others 0.7)."""
BLINK_PERIOD = 72
"""An aircraft light's blink: 3 s, on for the first 14 frames (divides the loop)."""
BLINK_ON = 14


class Mats:
    """Get-or-create of the module's materials by short key (`buildings.<key>`)."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.cache = {}

    def _get(self, key):
        return self.cache.get(self.ctx.name(key))

    def surf(self, key, draw, roughness=0.85, metallic=0.0, alpha=False):
        """A pixel surface from a canvas made by draw() (called once)."""
        m = self._get(key)
        if m:
            return m
        name = self.ctx.name(key)
        img = draw().to_image(name)
        m = materials.pixel_surface(name, img, roughness=roughness, metallic=metallic, alpha=alpha)
        self.cache[name] = m
        return m

    def metal(self, key, draw, roughness=0.45):
        """A textured metal."""
        m = self._get(key)
        if m:
            return m
        name = self.ctx.name(key)
        m = materials.metal(name, image=draw().to_image(name), roughness=roughness)
        self.cache[name] = m
        return m

    def plain(self, key, color, roughness=0.7, metallic=0.0):
        """A flat colour."""
        name = self.ctx.name(key)
        if name not in self.cache:
            self.cache[name] = materials.plain(name, color, roughness, metallic)
        return self.cache[name]

    def glow(self, key, color, strength):
        """A module-owned emissive (lamps, tubes)."""
        name = self.ctx.name(key)
        if name not in self.cache:
            self.cache[name] = materials.neon(color, strength, name=name)
        return self.cache[name]

    def backdrop(self, key, draw, strength):
        """An emissive picture (a room atlas, a lit lobby, a lit strip)."""
        m = self._get(key)
        if m:
            return m
        name = self.ctx.name(key)
        m = materials.emissive_backdrop(name, draw().to_image(name), strength)
        self.cache[name] = m
        return m

    def pane(self, style, seed):
        """A window pane of a frame style: frame paint where the texture's alpha is 1, thin glass
        where it is 0 (Transparent and Glossy by Fresnel), grime between."""
        key = "pane_" + style
        m = self._get(key)
        if m:
            return m
        name = self.ctx.name(key)
        img = tex.pane(style, seed).to_image(name)
        m = materials.plain(name, tex.PANE_FRAMES[style], roughness=0.55)
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        t = materials.image_node(nt, img)
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = (0.78, 0.84, 0.86, 1.0)
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.06
        gl.inputs["Color"].default_value = (0.9, 0.92, 0.95, 1.0)
        fr = nt.nodes.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.5
        lift = nt.nodes.new("ShaderNodeMath")
        lift.operation = "MULTIPLY_ADD"
        lift.use_clamp = True
        nt.links.new(fr.outputs["Factor"], lift.inputs[0])
        lift.inputs[1].default_value = 0.9
        lift.inputs[2].default_value = 0.04
        glass = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lift.outputs[0], glass.inputs[0])
        nt.links.new(tr.outputs[0], glass.inputs[1])
        nt.links.new(gl.outputs[0], glass.inputs[2])
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(t.outputs["Alpha"], mix.inputs[0])
        nt.links.new(glass.outputs[0], mix.inputs[1])
        nt.links.new(bsdf.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        m["buildings_pane"] = style
        self.cache[name] = m
        return m

    def blink(self, key, phase):
        """A red aircraft light that blinks every BLINK_PERIOD frames, offset by phase (0..3)."""
        name = self.ctx.name(key)
        if name in self.cache:
            return self.cache[name]
        m = materials.neon("#ff1a10", 8.0, name=name)
        on, off = 8.0, 0.15
        off_frames = (phase * BLINK_PERIOD) // 4
        pat = [on if ((i + off_frames) % BLINK_PERIOD) < BLINK_ON else off for i in range(anim.LOOP_FRAMES)]
        anim.write_pattern(materials.emission_socket(m), "default_value", pat)
        self.cache[name] = m
        return m


def rooms(M):
    """{(kind, variant): material} of the room atlases; television has TV_VARIANTS flickering
    variants over one image."""
    out = {}
    for i, kind in enumerate(plan.ROOM_KINDS):
        if kind == "tv":
            continue
        out[(kind, 0)] = M.backdrop("room_" + kind, lambda k=kind, s=i: tex.room_atlas(k, 4100 + s),
                                    ROOM_STRENGTH[kind])
    name = M.ctx.name("room_tv")
    img = tex.room_atlas("tv", 4100 + plan.ROOM_KINDS.index("tv")).to_image(name)
    for v in range(plan.TV_VARIANTS):
        nm = M.ctx.name("room_tv_%d" % v)
        m = materials.emissive_backdrop(nm, img, ROOM_STRENGTH["tv"])
        anim.flicker(materials.emission_socket(m), "default_value", 7300 + v, kind="surge",
                     on=ROOM_STRENGTH["tv"], off=ROOM_STRENGTH["tv"] * 0.4)
        M.cache[nm] = m
        out[("tv", v)] = m
    return out


def standard(M):
    """The shared set, keyed for the builders."""
    S = {}
    for st in ("tile", "tile_pink", "mosaic", "plaster", "render", "panel", "brick", "clad"):
        S["wall_" + st] = M.surf("wall_" + st, lambda s=st: tex.wall(s, 1000 + len(s) * 31 + ord(s[0])),
                                 roughness=WALL_ROUGHNESS.get(st, 0.7),
                                 metallic=0.3 if st == "clad" else 0.0)
    S["ground_a"] = M.surf("ground_a", lambda: tex.ground("ground_a", 2101), roughness=0.55)
    S["ground_b"] = M.surf("ground_b", lambda: tex.ground("ground_b", 2102), roughness=0.55)
    S["party"] = M.surf("party_wall", lambda: tex.party_wall(2201), roughness=0.92)
    S["roof"] = M.surf("roof", lambda: tex.roof(2301), roughness=0.5)
    S["coping"] = M.surf("coping", lambda: tex.coping(2401), roughness=0.8)
    S["steel"] = M.metal("steel", lambda: tex.metal(2501, "steel_dark", 0.35), roughness=0.5)
    S["rusty"] = M.metal("rusty", lambda: tex.metal(2502, "#4a3a32", 0.8), roughness=0.75)
    S["fe"] = M.metal("fire_escape", lambda: tex.metal(2503, "#1e2422", 0.5), roughness=0.6)
    S["pipe"] = M.surf("pipe", lambda: tex.metal(2504, "#40444c", 0.4), roughness=0.5)
    S["gas"] = M.surf("gas_pipe", lambda: tex.metal(2505, "#8a7a2a", 0.3), roughness=0.5)
    S["conduit"] = M.plain("conduit", "#101114", roughness=0.6)
    S["ac_body"] = M.surf("ac_body", lambda: tex.metal(2506, "#7a7c76", 0.3), roughness=0.6)
    S["ac_grille"] = M.surf("ac_grille", lambda: tex.hatch(2507, 24, 16), roughness=0.6)
    S["railing"] = M.surf("railing", lambda: tex.railing(2601), roughness=0.55, alpha=True)
    S["railing_b"] = M.surf("railing_b", lambda: tex.railing(2602), roughness=0.55, alpha=True)
    S["cage"] = M.surf("cage", lambda: tex.cage(2603), roughness=0.55, alpha=True)
    S["grille"] = M.surf("grille", lambda: tex.grille(2604), roughness=0.55, alpha=True)
    S["grating"] = M.surf("grating", lambda: tex.grating(2605), roughness=0.6, alpha=True)
    S["laundry"] = M.surf("laundry", lambda: tex.laundry(2701), roughness=0.9, alpha=True)
    S["laundry_b"] = M.surf("laundry_b", lambda: tex.laundry(2702), roughness=0.9, alpha=True)
    S["stain"] = M.surf("stain", lambda: tex.stain(2801), roughness=0.2, alpha=True)
    S["plywood"] = M.surf("plywood", lambda: tex.plywood(2802), roughness=0.85)
    S["shutter_a"] = M.surf("shutter_a", lambda: tex.shutter(2901), roughness=0.5, metallic=0.4)
    S["shutter_b"] = M.surf("shutter_b", lambda: tex.shutter(2902), roughness=0.5, metallic=0.4)
    S["shutter_c"] = M.surf("shutter_c", lambda: tex.shutter(2903), roughness=0.5, metallic=0.4)
    S["door_a"] = M.surf("door_a", lambda: tex.door(3001), roughness=0.55)
    S["door_b"] = M.surf("door_b", lambda: tex.door(3002), roughness=0.55)
    S["door_c"] = M.surf("door_c", lambda: tex.door(3003), roughness=0.55)
    S["hatch"] = M.surf("hatch", lambda: tex.hatch(3101), roughness=0.5)
    S["shop"] = M.backdrop("shop_inside", lambda: tex.shop_inside(3201), 0.12)
    S["lobby"] = M.backdrop("lobby", lambda: tex.lobby(3301), 1.2)
    S["strip"] = M.backdrop("lit_strip", lambda: tex.window_strip(3401), 0.8)
    S["tank_wood"] = M.surf("tank_wood", lambda: tex.wood_tank(3501), roughness=0.85)
    S["tank_steel"] = M.metal("tank_steel", lambda: tex.metal(3502, "#5a5e62", 0.5), roughness=0.55)
    S["tank_blue"] = M.surf("tank_blue", lambda: tex.metal(3503, "#2a4a7a", 0.1), roughness=0.5)
    S["corrugated"] = M.metal("corrugated", lambda: tex.corrugated(3601), roughness=0.55)
    S["hut_door"] = M.surf("hut_door", lambda: tex.hut_door(3701), roughness=0.6)
    S["foliage"] = M.surf("foliage", lambda: tex.foliage(3801), roughness=0.8)
    S["cardboard"] = M.surf("cardboard", lambda: tex.cardboard(3802), roughness=0.9)
    S["pot"] = M.plain("pot", "#6a3a22", roughness=0.8)
    S["plastic"] = M.plain("plastic", "#2a4a6a", roughness=0.5)
    S["plastic_w"] = M.plain("plastic_white", "#8a8a84", roughness=0.5)
    S["black"] = M.plain("black", "#08080a", roughness=0.9)
    S["dish"] = M.plain("dish", "#9a9a94", roughness=0.4)
    S["lamp"] = M.glow("lamp_warm", "#ffb36b", 6.0)
    S["tube"] = M.glow("tube", "#e8fff4", 5.0)
    S["tube_pink"] = M.glow("tube_pink", "#ff8ad8", 4.0)
    S["bulb"] = M.glow("bulb", "#ffd890", 10.0)
    for k in range(4):
        S["blink_%d" % k] = M.blink("aircraft_%d" % k, k)
    for st in tex.PANE_FRAMES:
        S["pane_" + st] = M.pane(st, 3900 + len(st))
    S["rooms"] = rooms(M)
    return S


def is_lit_room(mat):
    """True when a material is one of the lit room atlases (its strength over 0.5)."""
    return materials.is_emissive(mat, 0.5)


def wall_key(style):
    """The S key of a style's wall material."""
    return "wall_" + style

