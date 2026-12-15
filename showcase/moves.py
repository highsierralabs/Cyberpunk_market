"""The showcase film's shots (T10): the timeline, the stills' poses and the camera moves.

Imported inside Blender by `render_showcase.py` (the render driver) and `check_moves.py` (the
gate's `moves-through-stills`); `src/` must be on `sys.path` (for `cpm.core`).

The timeline (architecture.md §3 "The film", D-07, D-08; `core.anim.FILM_*`): the stills in
`layout.STILLS` order. Each of the first nine is a clip of FILM_SHOT (192) frames, consecutive
clips overlapping FILM_DISSOLVE (24) frames; the closing clip is FILM_CLOSE (432) frames:
CLOSE_LEAD (24) still on its own opening framing under its dissolve, PULL (144, 6 s, eased)
travelling back to the hero, arriving exactly on the hero's pose on its last travelling frame,
HOLD (240, 10 s in full) held there, and FADE (24), the film's fade-out, still held. The film
is 1,944 frames; 2,160 are rendered. A shot's frame i (0-based) is timeline frame start + i,
and the scene frame is the timeline frame plus the shot's SCENE_OFFSET (0 for all but the
mouth since M3).

The poses: each still's camera is read from the open file (an object tagged
`cpm_shot=<name>`: world location and rotation, lens, sensor, shift, clip start, depth of
field), else the layout's rough `STILLS` place, and the source is said. Each of the first nine
shots is a slow move whose frame MIDDLE (96) is the still's pose exactly: every offset of the
move is an amplitude times `ease(s)`, s = (i - MIDDLE) / frames, and ease(0) is 0, so frame 96
adds nothing to the still. The closing shot's frames ARRIVE (167) to the end are the hero's
pose itself. Nothing is keyframed or saved: the driver poses one camera per frame.

Adapted from Cyberpunk_building (MIT), showcase/render_showcase.py (its moves, easing and
per-frame posing), 2026-12-14. New here: moves composed as offsets from the still's own
rotation (so a still with any roll or a lens shift is met exactly), the still read from the
file's camera, the clip plane and the focus held where the still put them.
"""
import math

from mathutils import Quaternion, Vector

from cpm.core import anim, layout

FPS = anim.FPS
SHOT = anim.FILM_SHOT
DISSOLVE = anim.FILM_DISSOLVE
CLOSE = anim.FILM_CLOSE
MIDDLE = SHOT // 2
"""The frame of a shot (0-based) that is its still's pose: 96 of 0..191."""
CLOSE_LEAD = DISSOLVE
PULL = 144
HOLD = 240
FADE = 24
ARRIVE = CLOSE_LEAD + PULL - 1
"""The closing shot's last travelling frame (167): the hero's pose."""
if CLOSE_LEAD + PULL + HOLD + FADE != CLOSE:
    raise RuntimeError("the closing shot's parts do not add up to FILM_CLOSE")

CLIP_KEEP = 0.3
"""A still whose clip start is at most this (metres) keeps it on every frame; one with a larger
clip start (a camera seeing past something) has its clip plane held where the still put it."""
CLIP_MIN = 0.05
UP = Vector((0.0, 0.0, 1.0))


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def ease(s):
    """The move's progress about the still, for s in about [-0.5, 0.5]: odd, ease(0) == 0
    exactly, ease(+-0.5) == +-0.5, and moving at 0.6 of its mean speed at the clip's ends (it
    never starts or stops dead inside the clip; the ends lie under the dissolves)."""
    return 0.6 * s + 0.4 * (smoothstep(s + 0.5) - 0.5)


def land(t):
    """The pull-back's progress, t in [0, 1]: from rest to rest (smootherstep), land(1) == 1."""
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


class Pose:
    """A camera pose: world location (Vector), rotation (Quaternion), lens (mm), shift
    (x, y), clip start (m), focus distance (m, or None when the still has no depth of field
    of its own distance)."""

    def __init__(self, loc, rot, lens, shift=(0.0, 0.0), clip=0.1, focus=None):
        self.loc = Vector(loc)
        self.rot = Quaternion(rot)
        self.lens = float(lens)
        self.shift = (float(shift[0]), float(shift[1]))
        self.clip = float(clip)
        self.focus = None if focus is None else float(focus)

    def forward(self):
        return self.rot @ Vector((0.0, 0.0, -1.0))

    def right(self):
        return self.rot @ Vector((1.0, 0.0, 0.0))

    def as_dict(self):
        e = self.rot.to_euler("XYZ")
        return {"location": [round(v, 5) for v in self.loc], "rotation_euler_deg": [round(math.degrees(v), 4) for v in e],
                "lens": round(self.lens, 4), "shift": [round(v, 5) for v in self.shift], "clip_start": round(self.clip, 4),
                "focus": None if self.focus is None else round(self.focus, 4)}


class Still:
    """A still's pose and how it was found: `source` is "camera <object name>" or
    "layout"; `pivot` the distance (m) along its line of sight to what it frames; `extra` the
    camera data to copy onto the film camera (sensor, clip end, depth of field)."""

    def __init__(self, name, pose, source, pivot, extra=None):
        self.name = name
        self.pose = pose
        self.source = source
        self.pivot = float(pivot)
        self.extra = extra or {}


def _pivot(loc, fwd, target, focus):
    if focus:
        return max(1.0, float(focus))
    return min(80.0, max(1.0, (Vector(target) - loc).dot(fwd)))


def still_from_layout(name):
    s = layout.STILLS[name]
    loc = Vector(s.location)
    d = Vector(s.target) - loc
    rot = d.to_track_quat("-Z", "Y")
    pose = Pose(loc, rot, s.lens, (0.0, 0.0), 0.05)
    return Still(name, pose, "layout", d.length, {"sensor_width": 36.0, "sensor_fit": "AUTO", "clip_end": 400.0})


def still_from_camera(name, obj):
    """The still from a camera object in the open file (its world matrix: call
    `view_layer.update()` first)."""
    loc, rot, _scale = obj.matrix_world.decompose()
    cd = obj.data
    dof = cd.dof
    focus = dof.focus_distance if (dof.use_dof and dof.focus_object is None) else None
    pose = Pose(loc, rot, cd.lens, (cd.shift_x, cd.shift_y), cd.clip_start, focus)
    extra = {"sensor_width": cd.sensor_width, "sensor_height": cd.sensor_height, "sensor_fit": cd.sensor_fit,
             "clip_end": cd.clip_end, "type": cd.type, "use_dof": dof.use_dof, "aperture_fstop": dof.aperture_fstop,
             "focus_object": dof.focus_object}
    return Still(name, pose, "camera %s" % obj.name, _pivot(loc, pose.forward(), layout.STILLS[name].target, focus), extra)


def stills(bpy):
    """Every still in layout.STILLS order, from the open file's tagged cameras or the layout:
    {name: Still}."""
    bpy.context.view_layer.update()
    cams = {}
    for o in bpy.data.objects:
        if o.type == "CAMERA" and "cpm_shot" in o.keys():
            cams.setdefault(str(o["cpm_shot"]), o)
    out = {}
    for name in layout.STILL_ORDER:
        out[name] = still_from_camera(name, cams[name]) if name in cams else still_from_layout(name)
    return out


# ----------------------------------------------------------------------------- the moves


def _clip_and_focus(still, loc, rot):
    """Clip start and focus distance for a pose near the still: the still's clip start kept
    (or its clip plane held in the world when it is large), its focus point held."""
    p0 = still.pose
    fwd = rot @ Vector((0.0, 0.0, -1.0))
    if p0.clip <= CLIP_KEEP:
        clip = p0.clip
    else:
        plane = p0.loc + p0.forward() * p0.clip
        clip = max(CLIP_MIN, (plane - loc).dot(fwd))
    focus = None
    if p0.focus is not None:
        point = p0.loc + p0.forward() * p0.focus
        focus = max(0.1, (point - loc).dot(fwd))
    return clip, focus


def offset_pose(still, k, push=0.0, truck=0.0, rise=0.0, orbit=0.0, pan=0.0, tilt=0.0):
    """The still's pose moved by k times each amplitude (k = ease(s)): `push` metres along the
    line of sight (level), `truck` metres to the camera's right (level), `rise` metres up,
    `orbit` degrees round the vertical through the pivot (counter-clockwise from above, the
    camera turning with it), `pan` degrees about the vertical through the camera, `tilt`
    degrees up about the camera's own right axis. k == 0 gives the still's pose."""
    p0 = still.pose
    fwd = p0.forward()
    flat = Vector((fwd.x, fwd.y, 0.0))
    flat = flat.normalized() if flat.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    right = Vector((flat.y, -flat.x, 0.0))
    pivot = p0.loc + fwd * still.pivot
    a = math.radians(orbit * k)
    qz = Quaternion(UP, a)
    loc = pivot + qz @ (p0.loc - pivot) if orbit else p0.loc.copy()
    loc = loc + flat * (push * k) + right * (truck * k) + UP * (rise * k)
    rot = Quaternion(UP, a + math.radians(pan * k)) @ p0.rot @ Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(tilt * k))
    clip, focus = _clip_and_focus(still, loc, rot)
    return Pose(loc, rot, p0.lens, p0.shift, clip, focus)


SCENE_OFFSET = {"mouth": 179}
"""Scene frames added to a shot's timeline frames (0 for a shot not named): which moment of the
scene's 288-frame loop the shot shows. M3 chose +179 when the lane 2.7 m in front of the mouth's
camera carried five vehicles that each filled the frame. T11 thinned that lane to a motorbike
and a hatchback (`ends.traffic.FLEET`), which cross the camera's line at scene frames about 85
and 140: outside this shot's scene frames (180 to 287, then 0 to 83); the bus and the van pass
outside them too. The lane by the alley's mouth, 7 m from the camera, passes in front of the
mouth at about film frames 7 (a hatchback, under the fade-in), 65 (a dark sedan), 121 (the red
sedan) and 179 (a taxi, in the dissolve): cars passing at the street end, none at the still's
frame (96). With no offset the motorbike would cross the camera's line at film frame 85 and
the bus the mouth at 129."""


class Shot:
    """A shot of the film: `frames` long, `pose(i)` for i in 0..frames-1, the still met at
    frame `meets` (and, for the closing shot, every frame after it); its timeline frame f is
    rendered at scene frame f + `scene_offset`."""

    def __init__(self, name, frames, note, still, pose_fn, meets, kind, params):
        self.name = name
        self.frames = int(frames)
        self.note = note
        self.still = still
        self._pose = pose_fn
        self.meets = int(meets)
        self.kind = kind
        self.params = params
        self.scene_offset = int(SCENE_OFFSET.get(name, 0))

    def pose(self, i):
        return self._pose(int(i))

    def scene_frame(self, f):
        """The scene frame rendered for timeline frame f."""
        return int(f) + self.scene_offset


def _move(name, still, note, kind, **amp):
    def f(i):
        return offset_pose(still, ease((i - MIDDLE) / SHOT), **amp)
    return Shot(name, SHOT, note, still, f, MIDDLE, kind, amp)


OPEN_SUBJECT = "holo_bowl"
"""The closing shot opens on this (`layout.HOLO_SLOTS`, or a `layout.CABLE_SPANS` name): the
noodle bowl hologram over the aisle at x 12, 9 m up, at the top middle of the hero's frame
(T11's hero looks down the alley from the mouth at 3.6 m), and not the club shot's subject
(D-08)."""
OPEN_DISTANCE = 5.5
"""... from this many metres, on the line from the hero's camera to the subject and looking
straight at it (up, about 22 degrees), then pulls back along that line to the hero, about
8.6 m, down over the first string of bulbs and under the market sign's board (the camera
turning from the subject to the hero's own direction on the way). T09's hero was 26 m from the
hologram and opened 10 m from it."""
OPEN_LENS = 1.35
"""... with a lens this many times the hero's (a close framing: the 4 m hologram fills most of
the frame's height at 5.5 m and 23 mm), widening to the hero's 17 mm on the way back."""


def subject_point(name):
    """The world point the closing shot opens on: a hologram slot's centre, or a cable span's
    middle at its sag, 0.3 m lower (where its lanterns hang)."""
    if name in layout.HOLO_SLOTS:
        return Vector(layout.HOLO_SLOTS[name].center)
    s = layout.CABLE_SPANS[name]
    mid = (Vector(s.p0) + Vector(s.p1)) * 0.5
    return mid - Vector((0.0, 0.0, s.sag + 0.3))


def _toward(p0, d):
    """The pose's rotation turned to look along d: a world-vertical turn before it and a tilt
    about its own right axis after it (the composition `offset_pose` uses), so a still with no
    roll gets none."""
    f0 = p0.forward()
    yaw = math.atan2(d.y, d.x) - math.atan2(f0.y, f0.x)
    yaw = (yaw + math.pi) % (2.0 * math.pi) - math.pi
    pitch = math.atan2(d.z, math.hypot(d.x, d.y)) - math.atan2(f0.z, math.hypot(f0.x, f0.y))
    return Quaternion(UP, yaw) @ p0.rot @ Quaternion(Vector((1.0, 0.0, 0.0)), pitch)


def opening_pose(hero):
    """The closing shot's opening: OPEN_DISTANCE from the OPEN_SUBJECT on the line from the hero
    to it, looking at it, at OPEN_LENS times the hero's lens (the hero's own place when the
    subject is nearer than that)."""
    p0 = hero.pose
    subj = subject_point(OPEN_SUBJECT)
    d = subj - p0.loc
    loc = subj - d.normalized() * OPEN_DISTANCE if d.length > OPEN_DISTANCE else p0.loc.copy()
    rot = _toward(p0, d)
    clip, focus = _clip_and_focus(hero, loc, rot)
    return Pose(loc, rot, p0.lens * OPEN_LENS, p0.shift, clip, focus)


def _closing(hero):
    p0 = hero.pose
    o = opening_pose(hero)

    def f(i):
        if i < CLOSE_LEAD:
            return o
        if i >= ARRIVE:
            return p0
        r = 1.0 - land((i - (CLOSE_LEAD - 1)) / PULL)
        loc = p0.loc + (o.loc - p0.loc) * r
        rot = p0.rot.slerp(o.rot, r)
        lens = 1.0 / (1.0 / p0.lens + (1.0 / o.lens - 1.0 / p0.lens) * r)
        clip, focus = _clip_and_focus(hero, loc, rot)
        return Pose(loc, rot, lens, p0.shift, clip, focus)
    turn = angle_deg(o.rot, p0.rot)
    note = ("opens %.1f m from %s near the middle of the hero's frame, looking at it at %.0f mm, still for "
            "%d frames, pulls back %.1f m to the hero (%d frames, %.0f s, eased from rest to rest), turning %.1f degrees "
            "to its view and widening to %.0f mm, holds %d frames, then the %d-frame fade" % (
                OPEN_DISTANCE, OPEN_SUBJECT, o.lens, CLOSE_LEAD, (o.loc - p0.loc).length, PULL, PULL / FPS, turn,
                p0.lens, HOLD, FADE))
    return Shot("hero", CLOSE, note, hero, f, ARRIVE, "pull-back",
                {"open_subject": OPEN_SUBJECT, "open_distance_m": OPEN_DISTANCE,
                 "open_forward_m": round((o.loc - p0.loc).length, 3), "open_turn_deg": round(turn, 3),
                 "open_lens": round(o.lens, 3), "lead": CLOSE_LEAD, "pull": PULL, "hold": HOLD, "fade": FADE})


MOVES = {
    "mouth": ("push", {"push": 1.2}, "low across the cross street, pushing in 1.2 m toward the mouth under the market sign"),
    "wok": ("orbit", {"orbit": -8.0}, "circling 8 degrees round the cook at the wok"),
    "noodle_bar": ("push", {"push": 0.8}, "pushing in 0.8 m on the noodle bar's counter and its seated patrons"),
    "grill_smoke": ("crane", {"rise": 0.9, "tilt": 3.0}, "craning up 0.9 m with the smoke, tilting up 3 degrees"),
    "holograms": ("pan", {"pan": -7.0}, "panning 7 degrees across the holograms overhead"),
    "parts_bins": ("crane", {"rise": 0.5, "tilt": -4.0}, "craning up 0.5 m over the bins and trays, tilting down 4 degrees"),
    "screens": ("push", {"push": 0.8}, "pushing in 0.8 m on the stacked monitors"),
    "groups": ("orbit", {"orbit": 9.0}, "circling 9 degrees round the group at its table"),
    "club": ("push", {"push": 1.4, "rise": 0.3}, "pushing in 1.4 m toward the club's entrance, rising 0.3 m"),
}
"""The first nine shots' moves: the kind, the amplitudes (the whole travel over the clip) and
a note."""


def shots(st):
    """The film's shots from the stills ({name: Still}), in order."""
    out = []
    for name in layout.STILL_ORDER:
        if name == "hero":
            out.append(_closing(st[name]))
        else:
            kind, amp, note = MOVES[name]
            out.append(_move(name, st[name], note, kind, **amp))
    if out[-1].name != "hero":
        raise RuntimeError("the hero must be the last still")
    return out


def timeline(moves):
    """[(shot, first timeline frame)], frames from 1, each shot starting DISSOLVE frames before
    the one before it ends."""
    out, f = [], 1
    for m in moves:
        out.append((m, f))
        f += m.frames - DISSOLVE
    return out


def film_frames(moves):
    tl = timeline(moves)
    return tl[-1][1] + tl[-1][0].frames - 1


def angle_deg(qa, qb):
    """The angle (degrees) of the rotation between two orientations."""
    d = qa.rotation_difference(qb)
    return math.degrees(min(abs(d.angle), 2 * math.pi - abs(d.angle)))
