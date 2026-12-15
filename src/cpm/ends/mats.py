"""ends.mats: the module's materials, each made once per build (an image made twice would leave
an earlier material pointing at a removed image, AGENTS.md). `get(ctx)` returns a dict-like
cache; `surf`, `flat`, `glow` and `neon` make entries on first use.
"""
from cpm.core import anim, materials, palette

from . import tex


class Mats:
    """A per-build cache of the module's materials by short key."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.m = {}

    def _get(self, key, make):
        if key not in self.m:
            self.m[key] = make()
        return self.m[key]

    def surf(self, key, draw, roughness=0.8, metallic=0.0, emit=None, strength=0.0, alpha=False):
        """A pixel surface from a Canvas (or a function giving one); emit: an emission Canvas."""
        def make():
            c = draw() if callable(draw) else draw
            img = c.to_image(self.ctx.name(key))
            eimg = None
            if emit is not None:
                ec = emit() if callable(emit) else emit
                eimg = ec.to_image(self.ctx.name(key + "_emit"))
            return materials.pixel_surface(self.ctx.name(key), img, roughness=roughness, metallic=metallic,
                                           emission_image=eimg, emission_strength=strength, alpha=alpha)
        return self._get(key, make)

    def wet(self, key, draw, mask_seed=405, cover=0.3, rough_dry=0.55, rough_wet=0.03, darken=0.5):
        """Wet ground from a Canvas and a puddle mask (`materials.wet_ground`)."""
        def make():
            c = draw() if callable(draw) else draw
            img = c.to_image(self.ctx.name(key))
            m = tex.puddles(mask_seed, size=c.w, cover=cover).to_image(self.ctx.name(key + "_puddles"), data=True)
            return materials.wet_ground(self.ctx.name(key), img, m, roughness_dry=rough_dry, roughness_wet=rough_wet,
                                        wet_darken=darken)
        return self._get(key, make)

    def flat(self, key, color, roughness=0.6, metallic=0.0):
        return self._get(key, lambda: materials.plain(self.ctx.name(key), color, roughness, metallic))

    def glow(self, key, draw, strength=1.0):
        """A picture that glows by itself (`materials.emissive_backdrop`)."""
        def make():
            c = draw() if callable(draw) else draw
            return materials.emissive_backdrop(self.ctx.name(key), c.to_image(self.ctx.name(key)), strength)
        return self._get(key, make)

    def neon(self, color, strength=2.5):
        """A coloured neon (the module's own, so its strength can be keyed later)."""
        key = "neon_%s_%g" % (palette.hex_of(color)[1:], strength)
        return self._get(key, lambda: materials.neon(color, strength, name=self.ctx.name(key)))

    def neon_flicker(self, key, color, seed, kind="buzz", strength=2.5):
        return self._get(key, lambda: materials.neon_flicker(self.ctx.name(key), color, seed, kind=kind,
                                                             strength=strength, off=0.05))

    def lamp(self, key, color, strength):
        """An emissive lamp face (headlights, tail lights, signal lamps)."""
        return self._get(key, lambda: materials.neon(color, strength, name=self.ctx.name(key)))

    def keyed_lamp(self, key, color, values, hold, strength=1.0):
        """A lamp whose strength steps through values (multiples of strength), each held hold
        frames: len(values) * hold divides the loop."""
        def make():
            m = materials.neon(color, strength, name=self.ctx.name(key))
            anim.stepped(materials.emission_socket(m), "default_value", [v * strength for v in values], hold=hold)
            return m
        return self._get(key, make)

    def pattern_lamp(self, key, color, pattern):
        """A lamp whose strength follows a per-frame pattern over the loop (LOOP_FRAMES values)."""
        def make():
            m = materials.neon(color, max(pattern), name=self.ctx.name(key))
            anim.write_pattern(materials.emission_socket(m), "default_value", pattern)
            return m
        return self._get(key, make)

    def glass(self, key="glass", tint="#c8d8e8", roughness=0.05):
        return self._get(key, lambda: materials.glass(self.ctx.name(key), tint=tint, roughness=roughness))

    def metal(self, key, color, roughness=0.35):
        return self._get(key, lambda: materials.metal(self.ctx.name(key), color=color, roughness=roughness))

    def paint(self, key, color, seed, roughness=0.25):
        """A vehicle's paint: a small grimy texture, glossy, a touch of metal."""
        return self.surf(key, lambda: tex.car_paint(color, seed), roughness=roughness, metallic=0.3)


def get(ctx):
    """The build's cache for ctx (made on first call)."""
    m = getattr(ctx, "_ends_mats", None)
    if m is None:
        m = Mats(ctx)
        ctx._ends_mats = m
    return m
