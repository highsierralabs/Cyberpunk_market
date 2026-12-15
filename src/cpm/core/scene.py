"""The module registry, collections, naming, tags and seeded random.

Rules (architecture.md §3): each module writes only into its own collection `CPM_<module>`
and names its objects, materials, images and node groups `<module>.<name>`. Shared
materials and images made by the kit are named `core.<name>`. The scene checks read these
names and the tags below.

Adapted from Cyberpunk_building (MIT), src/cpb/core/scene.py, 2026-12-14.
"""
import json
import random
import zlib

import bpy
import numpy as np

MODULES = ("atmos", "buildings", "ends", "alley", "food", "parts", "signs", "people", "shots")
"""The registry, in build order (architecture.md §3). `src/build.py` imports `cpm.<name>` for
each and calls its `build(ctx)`; a name that does not import is reported as not present."""

KIT_PREFIXES = ("core",)
"""Name prefixes of data the kit makes for everyone (shared materials, images)."""

SEED = 20261214
"""The build's seed: every module's random is derived from it and the module's name."""

COLLECTION_PREFIX = "CPM_"

TAGS = {
    "cpm_building": (str, "A part of a building's face or top, valued with its side, 'south' or 'north' "
                          "(buildings). Read by `alley-frame`: per side, the tagged objects' height and their "
                          "run along the face."),
    "cpm_stall": (str, "A stall's body (frame, counter or table), valued with its STALL_SLOTS name (food, "
                       "parts). Read by `food-stalls` and `parts-stalls`: one at least in every slot of the kind, "
                       "inside the slot's footprint."),
    "cpm_cooktop": (str, "A cooktop, valued with its COOKTOPS name (food). Read by `food-stalls`: at its "
                         "layout place."),
    "cpm_flame": (bool, "A flame or glowing coals (food). Read by `food-stalls`: counted in its note, not "
                        "required."),
    "cpm_steam": (str, "Steam or smoke over a cooktop, valued with the COOKTOPS name (atmos). Read by "
                       "`food-stalls`: over its cooktop and moving."),
    "cpm_seat": (str, "A food bar's stool, valued with its SEATS name (food). Read by `people-placed`: a stool "
                      "under each seated patron when food is present."),
    "cpm_bin": (str, "A bin or tray of parts, valued with its stall's STALL_SLOTS name (parts). Read by "
                     "`parts-stalls`: enough bins in each parts stall, each holding parts."),
    "cpm_part": (str, "A part prop (chip, board, cable, drive, fan, keyboard, connector...), valued with its "
                      "kind (parts); or an instancer of parts (each of its instances is a part). Read by "
                      "`parts-stalls`: parts counted inside each bin by origin or instance."),
    "cpm_screen": (bool, "A monitor or small screen (parts). Read by `parts-stalls`: counted in its note, not "
                         "required."),
    "cpm_person": (str, "A person's root object, valued with its PEOPLE_ANCHORS name (people). Read by "
                        "`people-placed`: one at every anchor, at the anchor."),
    "cpm_role": (str, "A person's role (ROLES), on the root (people). Read by `people-placed`: it matches the "
                      "anchor's role; the counts by role are made from it."),
    "cpm_group": (str, "A person's group ('g1'.., 'queue'), on the root (people). Read by `people-placed`: "
                       "groups of 3 to 6 counted."),
    "cpm_neon": (bool, "A neon sign or tube (signs, ends, any module's neon). Read by `neon-holo`: tagged "
                       "objects with a coloured emissive material, counted by their `cpm_slot`."),
    "cpm_slot": (str, "The SIGN_SLOTS or HOLO_SLOTS name an object fills (signs, ends). Read by `neon-holo`."),
    "cpm_hologram": (bool, "A hologram advertisement made with `materials.hologram` (signs). Read by "
                           "`neon-holo`: its frame index must change over the loop, repeat, and reach the sprite "
                           "sheet."),
    "cpm_fog": (bool, "A fog volume object (atmos). Read by `rain-and-fog`: a volume material dense enough."),
    "cpm_rain": (bool, "The rain geometry (atmos). Read by `rain-and-fog` (it moves over the whole film "
                       "timeline) and `low-poly` (exempt from the face budgets)."),
    "cpm_instancer": (bool, "An object whose evaluated geometry is instanced or scattered (steam, drips, "
                            "parts, clutter). Read by `low-poly`: exempt from the face budgets, like rain."),
    "cpm_vehicle": (str, "A vehicle on the cross street, valued with its lane's name (ends). Read by "
                         "`alley-frame`: vehicles that move over the loop."),
    "cpm_road": (bool, "The cross street's road surface (ends). Read by `alley-frame`: a road at the street "
                       "end."),
    "cpm_club": (str, "A part of the club's front, valued 'front', 'entrance' or 'sign' (ends). Read by "
                      "`alley-frame`: a facade, an entrance and an emissive sign at the club end."),
    "cpm_prop": (str, "A prop, valued with its kind: crate, bin, gas_bottle, scooter, bicycle, trash_bag, "
                      "chair, table, lantern, ac_unit, pipe, laundry, ... (any module). Read by `alley-frame`: "
                      "counted in its note (the density target of architecture.md §5), not required."),
    "cpm_shot": (str, "A still's camera, valued with its STILLS name (shots). Read by `cameras-render` (every "
                      "tagged camera) and `dark-with-accents` (the hero)."),
    "cpm_glass": (bool, "A glass pane (buildings, ends, food). Read by no check: modules find their panes by "
                        "it (a light behind glass needs visible_transmission off, AGENTS.md)."),
    "cpm_module_light": (str, "A light, valued with what it lights (stall, sign_spill, string, door, "
                              "vehicle, window, fill, sky). Read by no check: polish (T11) lists lights by it."),
}
"""The tag vocabulary: custom properties on objects that modules set with `tag` and the
checks read. Key to (value type, what it marks and which check reads it)."""


def tag(obj, key, value=True):
    """Set tag `key` (from TAGS) on an object (or any ID) to value, checking its type.

    Returns the object, so `tag(geom.box(...), "cpm_prop", "crate")` reads well.
    """
    if key not in TAGS:
        raise KeyError("unknown tag %r; the vocabulary is core.scene.TAGS" % (key,))
    kind = TAGS[key][0]
    if kind is bool:
        value = bool(value)
    elif kind is int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("tag %s takes an int, not %r" % (key, value))
    elif kind is str:
        if not isinstance(value, str) or not value:
            raise TypeError("tag %s takes a non-empty str, not %r" % (key, value))
    obj[key] = value
    return obj


def tag_value(obj, key, default=None):
    """The value of tag `key` on an object, or default."""
    try:
        return obj[key] if key in obj.keys() else default
    except (TypeError, AttributeError):
        return default


def tagged(key, value=None, objects=None):
    """Objects carrying tag `key` (any value, or equal to value), from objects or every
    object in the file."""
    pool = bpy.data.objects if objects is None else objects
    out = []
    for o in pool:
        if key in o.keys() and (value is None or o[key] == value):
            out.append(o)
    return out


def seeded(name, seed=SEED):
    """A random.Random seeded from the build's seed and a name: stable across runs."""
    return random.Random((zlib.crc32(name.encode("utf-8")) ^ seed) & 0xFFFFFFFF)


def np_seeded(name, seed=SEED):
    """A numpy Generator seeded like `seeded`."""
    return np.random.default_rng((zlib.crc32(name.encode("utf-8")) ^ seed) & 0xFFFFFFFF)


def collection_name(module):
    """`CPM_<module>`."""
    return COLLECTION_PREFIX + module


def module_collection(module, scene=None):
    """The module's collection `CPM_<module>`, created and linked under the scene's root if
    it does not exist."""
    scene = scene or bpy.context.scene
    name = collection_name(module)
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def prefix_of(name):
    """The module prefix of a data name ('food.counter' -> 'food'), or None."""
    if "." not in name:
        return None
    return name.split(".", 1)[0]


class Ctx:
    """What a module's `build(ctx)` gets.

    scene: the scene. module: the module's name. collection: `CPM_<module>`. prefix:
    "<module>.". rng: random.Random, np_rng: numpy Generator, both seeded from the module's
    name. options: a dict of build options (e.g. {"atmos": True, "harness": True}); modules
    may ignore it.
    """

    def __init__(self, module, scene=None, seed=SEED, options=None):
        self.scene = scene or bpy.context.scene
        self.module = module
        self.prefix = module + "."
        self.collection = module_collection(module, self.scene)
        self.rng = seeded(module, seed)
        self.np_rng = np_seeded(module, seed)
        self.options = dict(options or {})

    def name(self, s):
        """`<module>.<s>`, unless s already carries the prefix."""
        return s if s.startswith(self.prefix) else self.prefix + s

    def link(self, obj):
        """Link an object into the module's collection (and nowhere else); returns it."""
        for c in list(obj.users_collection):
            if c != self.collection:
                c.objects.unlink(obj)
        if obj.name not in self.collection.objects:
            self.collection.objects.link(obj)
        return obj

    def child_rng(self, name):
        """A random.Random for a named part of the module, stable whatever else changes."""
        return seeded(self.prefix + name)

    def objects(self):
        """The objects in the module's collection."""
        return list(self.collection.all_objects)

    def __repr__(self):
        return "Ctx(%s)" % self.module


def make_ctx(module, scene=None, seed=SEED, options=None):
    """A `Ctx` for a module (tests use their own module's name)."""
    return Ctx(module, scene, seed, options)


_WIPE_COLLECTIONS = ("objects", "meshes", "materials", "images", "node_groups", "actions", "lights",
                     "cameras", "curves", "textures", "worlds", "particles", "volumes", "pointclouds",
                     "grease_pencils", "lattices", "metaballs", "fonts")


def wipe(scene=None):
    """Empty the scene and the file's data so a build starts from nothing.

    Removes every object, every collection under the scene, and every mesh, material,
    image (except render results), node group, action, light, camera, curve, world and the
    like; clears the scene's custom properties and its compositor group. The scene itself
    (and the window showing it) stays, and text blocks are left alone. Safe in the live
    Blender.
    """
    scene = scene or bpy.context.scene
    for child in list(scene.collection.children):
        scene.collection.children.unlink(child)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for attr in _WIPE_COLLECTIONS:
        pool = getattr(bpy.data, attr, None)
        if pool is None:
            continue
        for idb in list(pool):
            if attr == "images" and idb.type in {"RENDER_RESULT", "COMPOSITING"}:
                continue
            try:
                pool.remove(idb)
            except (RuntimeError, ReferenceError):
                pass
    for k in list(scene.keys()):
        del scene[k]
    if hasattr(scene, "compositing_node_group"):
        scene.compositing_node_group = None
    scene.world = None
    scene.camera = None
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except TypeError:
        bpy.data.orphans_purge()


def setup_scene(scene=None):
    """Units, frame range and frame rate of the loop (`core.anim`), and a dark default
    world `core.world` (atmos replaces it). Returns the scene."""
    from . import anim, palette
    scene = scene or bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = anim.FPS
    scene.render.fps_base = 1.0
    scene.frame_start = anim.FRAME_START
    scene.frame_end = anim.FRAME_END
    scene.frame_set(anim.FRAME_START)
    if scene.world is None:
        w = bpy.data.worlds.get("core.world") or bpy.data.worlds.new("core.world")
        bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg is not None:
            bg.inputs["Color"].default_value = palette.rgba("night_black")
            bg.inputs["Strength"].default_value = 1.0
        scene.world = w
    return scene


def build_info(scene=None):
    """The build's record stored on the scene by the runner (a dict), or {}."""
    scene = scene or bpy.context.scene
    raw = scene.get("cpm_build")
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except ValueError:
        return {}


def modules_present(scene=None):
    """The modules the saved build ran (from `build_info`)."""
    return list(build_info(scene).get("present", []))
