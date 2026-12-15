"""The ten stills' camera poses and their render settings, composed in the built scene by T09.

Pure Python (no Blender): the film (T10) and the tools may read it with any Python 3.

STILL_POSES maps each still's name, in the film's order (`core.layout.STILL_ORDER`, the hero
last), to a `Pose`: location (metres), the point it looks at, focal length (mm, 36 mm sensor
width, sensor fit AUTO, no lens shift), clip start (m), and its rotation as Blender Euler XYZ
radians (no roll), computed here from location and target. `shots.build` writes exactly these
values into each camera, so the camera in the built file and this table agree.

The layout's `STILLS` hold the rough places these were composed from; the layout stays frozen.
"""
import math
from dataclasses import dataclass, field

STILL_RES = (3840, 2160)
"""The stills' resolution (architecture.md §5)."""

STILL_SAMPLES = 128
"""Cycles samples for a still, denoised (architecture.md §5, D-01)."""

STILL_FRAME = 1
"""The frame every still is rendered at: the saved file's current frame, so choosing a still's
camera in the file and rendering gives that still (R1)."""

JPEG_QUALITY = 95
"""The released stills' JPEG quality (architecture.md §5, D-05)."""

CLIP_END = 400.0


def look_rotation(location, target):
    """Euler XYZ (radians) that turns a Blender camera (looking down its -Z, up +Y) at location
    to look at target with no roll: the same as `mathutils` `to_track_quat('-Z', 'Y')`.

    The camera's view direction is Rz(z) Rx(x) (0, 0, -1) = (-sin z sin x, cos z sin x, -cos x).
    """
    dx, dy, dz = (target[i] - location[i] for i in range(3))
    n = math.sqrt(dx * dx + dy * dy + dz * dz)
    if n == 0.0:
        raise ValueError("a camera cannot look at its own location")
    rx = math.atan2(math.hypot(dx, dy), -dz)
    rz = math.atan2(-dx, dy) if (dx or dy) else 0.0
    return (rx, 0.0, rz)


@dataclass(frozen=True)
class Pose:
    """A still camera's pose. rotation is derived from location and target."""
    name: str
    location: tuple
    target: tuple
    lens: float
    subject: str
    note: str
    clip_start: float = 0.1
    rotation: tuple = field(default=None)

    def __post_init__(self):
        object.__setattr__(self, "rotation", look_rotation(self.location, self.target))

    @property
    def direction(self):
        """The unit view direction."""
        d = [self.target[i] - self.location[i] for i in range(3)]
        n = math.sqrt(sum(v * v for v in d))
        return tuple(v / n for v in d)

    def as_dict(self):
        return {"location": list(self.location), "rotation": list(self.rotation), "lens": self.lens,
                "clip_start": self.clip_start, "target": list(self.target), "subject": self.subject}


STILL_POSES = {p.name: p for p in (
    Pose("mouth", (-12.6, 6.5, 1.15), (2.0, -0.8, 3.3), 24.0, "market",
         "low from the far sidewalk across the wet cross street, a car's lights in the near lane, "
         "into the alley's mouth under the NIGHTWIRE MARKET sign"),
    Pose("wok", (7.2, -0.8, 1.5), (4.5, -3.3, 1.2), 30.0, "s01_wok",
         "the fire-wok stall: two cooks over woks in flame and steam, its menu, browsers at the counter"),
    Pose("noodle_bar", (12.3, -1.3, 1.4), (15.8, -2.5, 1.0), 28.0, "s04_noodles",
         "along the noodle bar's lit counter and its seated patrons, the alley's lanterns and neon "
         "receding toward the club"),
    Pose("grill_smoke", (15.4, -0.9, 1.25), (18.2, 2.8, 2.6), 20.0, "n05_grill",
         "low across the aisle at the YAKI grill stall: its cook over the glowing grill, the smoke "
         "rising toward the span of red lanterns and the BAR blade sign, a hooded passer-by"),
    Pose("holograms", (33.0, -0.8, 1.6), (48.0, 0.8, 13.0), 18.0, "holo_dancer",
         "looking up through the rain at the dancer hologram, the blade signs and the string lights "
         "between the two walls"),
    Pose("parts_bins", (48.4, -2.0, 1.85), (45.5, -3.0, 0.9), 28.0, "s13_chips",
         "over the counter of a chips merchant: bins and trays of parts receding along the stall, "
         "the merchant and a browser, the wet aisle beyond"),
    Pose("screens", (54.4, 0.3, 1.55), (53.4, 4.0, 0.98), 30.0, "n14_screens",
         "the wall of stacked old monitors (no signal, colour bars, scopes), the merchant between "
         "two browsers (T11: tilted 3.3 degrees further down, the dark shelving above the monitors "
         "filled the frame's upper quarter)"),
    Pose("groups", (82.2, 0.9, 1.7), (78.6, 0.2, 1.25), 30.0, "g5",
         "a group at a standing table near the food bars, looking back down the alley toward the street"),
    Pose("club", (88.6, 1.8, 1.5), (95.6, -0.6, 3.2), 22.0, "club",
         "the VELVET OHM club's entrance and sign, the bouncer, the queue along its rope"),
    Pose("hero", (-1.0, 0.9, 3.6), (40.0, -0.4, 2.0), 17.0, "club",
         "the whole market down the alley from the mouth, just under the NIGHTWIRE MARKET sign and over "
         "the crowd's heads: the stalls and their cooks down both sides, people in the aisle, lanterns, "
         "neon, the noodle bowl hologram overhead, the club's glow at the far end (T11: was a high view "
         "from over the street that the market sign and the holograms covered; 17 mm keeps the median "
         "luminance at gate size near 0.109 under dark-with-accents' 0.12, where 18 mm gave 0.115 and "
         "24 mm about 0.123)"),
)}
"""The ten stills, in the film's order, the hero last."""

STILL_ORDER = tuple(STILL_POSES)
HERO = "hero"
