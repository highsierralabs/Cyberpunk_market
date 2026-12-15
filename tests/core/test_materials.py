"""core.materials: get-or-create, Closest image nodes, the hologram's keyframed index.

Adapted from Cyberpunk_building (MIT), tests/core/test_materials.py, 2026-12-14.
"""
import bpy
from cpm.core import anim, materials as M, pixel


def _img(name, w=16, h=16):
    return pixel.Canvas(w, h, "concrete").noise(0.2, seed=1).to_image(name)


def _image_nodes(mat):
    return [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]


def test_neon_shared_by_colour():
    a = M.neon("neon_pink")
    b = M.neon("#ff2ec4")
    c = M.neon("neon_cyan")
    assert a == b and a != c and a.name.startswith("core.neon.ff2ec4")
    assert M.is_emissive(a) and M.emission_socket(a).default_value == 30.0
    own = M.neon("neon_pink", 12.0, name="test.own_neon")
    assert own.name == "test.own_neon" and own != a
    assert M.neon((1.0, 0.0, 0.0)).name.startswith("core.neon.ff0000")


def test_neon_flicker_is_keyed_and_periodic():
    m = M.neon_flicker("test.flick", "neon_green", seed=4, kind="stutter")
    s = M.emission_socket(m)
    assert anim.is_periodic(s, "default_value")
    vals = {round(anim.evaluate(s, "default_value", f), 3) for f in range(1, anim.LOOP_FRAMES + 1)}
    assert len(vals) >= 2
    assert M.neon_flicker("test.flick", "neon_red", seed=9) == m


def test_pixel_surface_closest_and_get_or_create():
    img = _img("test.conc")
    rough = pixel.Canvas(8, 8).to_image("test.rough", data=True)
    m = M.pixel_surface("test.conc", img, roughness=0.7, roughness_image=rough, emission_image=img,
                        emission_strength=1.0, alpha=True)
    nodes = _image_nodes(m)
    assert len(nodes) == 3 and all(n.interpolation == "Closest" for n in nodes)
    assert M.pixel_surface("test.conc", _img("test.other")) == m
    assert M.texture_size(m) == (16, 16)
    assert M.is_emissive(m)


def test_plain_glass_metal_backdrop_wet():
    p = M.plain("test.plain", "steel", 0.4)
    assert not M.is_emissive(p) and M.texture_size(p) is None
    g = M.glass()
    assert g.name == "core.glass" and M.glass() == g
    assert M._bsdf(g).inputs["Transmission Weight"].default_value == 1.0
    mt = M.metal()
    assert mt.name.startswith("core.metal.") and M._bsdf(mt).inputs["Metallic"].default_value == 1.0
    tm = M.metal("test.tmetal", image=_img("test.mt"))
    assert all(n.interpolation == "Closest" for n in _image_nodes(tm))
    try:
        M.metal(image=_img("test.mt2"))
        raise AssertionError("an unnamed textured metal was made")
    except ValueError:
        pass
    bd = M.emissive_backdrop("test.room", _img("test.roomimg"), 2.0)
    assert M.is_emissive(bd) and all(n.interpolation == "Closest" for n in _image_nodes(bd))
    mask = pixel.Canvas(8, 8, "#000000").rect(0, 0, 4, 4, "#ffffff").to_image("test.puddles", data=True)
    w = M.wet_ground("test.wet", _img("test.asph"), mask)
    assert w["cpm_wet"] and len(_image_nodes(w)) == 2
    assert all(n.interpolation == "Closest" for n in _image_nodes(w))
    w2 = M.wet_ground("test.wet2", _img("test.asph2"))
    assert w2["cpm_wet"]


def test_hologram_frame_index():
    sh = pixel.SpriteSheet(8, 8, 4)
    for i in range(4):
        sh.frame(i).rect(i, 0, 2, 8, "#ffffff")
    img = sh.to_image("test.holo_sheet")
    m = M.hologram("test.holo", img, frames=4, hold=6, tint="neon_cyan")
    s = M.frame_socket(m)
    assert s is not None and all(n.interpolation == "Closest" for n in _image_nodes(m))
    seq = [anim.evaluate(s, "default_value", f) for f in range(1, 25)]
    assert seq[0] == 0 and seq[6] == 1 and seq[12] == 2 and seq[18] == 3
    assert anim.is_periodic(s, "default_value")
    assert anim.evaluate(s, "default_value", 1 + anim.LOOP_FRAMES) == 0
    assert M.is_emissive(m) and m["cpm_hologram_frames"] == 4
    m2 = M.hologram("test.holo2", img, frames=4, sequence=[0, 1, 2, 3, 2, 1], hold=4)
    assert anim.evaluate(M.frame_socket(m2), "default_value", 1 + 4 * 4) == 2
    try:
        M.hologram("test.bad", img, frames=4, hold=7)
        raise AssertionError("a timing that does not divide the loop was accepted")
    except ValueError:
        pass
    try:
        M.hologram("test.bad2", img, frames=4, sequence=[0, 5], hold=4)
        raise AssertionError("a sequence index out of range was accepted")
    except ValueError:
        pass
    assert "test.bad" not in bpy.data.materials


def test_sock_and_image_node_helpers():
    m = bpy.data.materials.new("test.helpers")
    t = M.image_node(m.node_tree, _img("test.h"))
    assert t.name == M.NODE_TEX and t.interpolation == "Closest"
    mix = m.node_tree.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    assert M.sock(mix.inputs, "A_Color").type == "RGBA"
    assert M.emission_socket(m) is None and M.frame_socket(m) is None


def test_screen_plays_its_sheet_opaque():
    sh = pixel.SpriteSheet(16, 12, 6)
    for i in range(6):
        sh.frame(i).rect(i * 2, 0, 3, 12, "screen_green")
    img = sh.to_image("test.screen_sheet")
    m = M.screen("test.screen", img, frames=6, hold=4)
    s = M.frame_socket(m)
    assert s is not None and all(n.interpolation == "Closest" for n in _image_nodes(m))
    assert [anim.evaluate(s, "default_value", f) for f in (1, 5, 9, 25)] == [0, 1, 2, 0]
    assert anim.is_periodic(s, "default_value") and M.is_emissive(m) and m["cpm_screen_frames"] == 6
    assert not any(n.type == "BSDF_TRANSPARENT" for n in m.node_tree.nodes)
    assert M.screen("test.screen", img, frames=3) == m
    try:
        M.screen("test.screen_bad", img, frames=6, hold=5)
        raise AssertionError("a timing that does not divide the loop was accepted")
    except ValueError:
        pass


def test_steam_card_density_moves():
    m = M.steam(seed=3)
    assert m.name.startswith("core.steam.") and m["cpm_steam"] and M.steam(seed=3) == m and M.steam(seed=4) != m
    d = M.density_socket(m)
    assert d is not None and anim.is_periodic(d, "default_value")
    vals = {round(anim.evaluate(d, "default_value", f), 4) for f in range(1, anim.LOOP_FRAMES + 1, 6)}
    assert len(vals) > 4 and min(vals) > 0.0
    ph = m.node_tree.nodes.get(M.NODE_PHASE).outputs[0]
    assert anim.is_periodic(ph, "default_value")
    assert not any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)
    assert any(n.type == "BSDF_TRANSPARENT" for n in m.node_tree.nodes)
    assert any(n.type == "VECT_MATH" and n.operation == "SNAP" for n in m.node_tree.nodes)
    smooth = M.steam("test.smooth", texels=0)
    assert not any(n.type == "VECT_MATH" for n in smooth.node_tree.nodes)
    own = M.steam("test.smoke", color="#8a8f9a", density=0.4)
    assert own.name == "test.smoke" and abs(anim.evaluate(M.density_socket(own), "default_value", 1) - 0.4) < 0.2
    assert M.density_socket(M.plain("test.p", "steel")) is None
