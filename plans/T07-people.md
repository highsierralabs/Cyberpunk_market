---
id: T07-people
title: The people
status: done
depends_on: [T00]
owns: [plans/T07-people.md, src/cpm/people/**, tests/people/**]
reads: [architecture.md, AGENTS.md, src/cpm/core/**]
updated: 2026-12-15
---

# T07: The people

## 1. Purpose

The crowd that makes it a market: low-poly people at every `PEOPLE_ANCHORS` place. Cooks in
aprons and caps behind the cooktops, one tossing a wok, one stirring a pot, one turning
skewers; merchants behind the parts tables, one bent over the repair bench; patrons standing
at stall fronts looking over the food and the bins; patrons seated on the food bars' stools
eating with chopsticks; groups of three to six gathered at standing tables or under
awnings, talking; the club's queue along the rope line and its bouncer; a few passers-by
with umbrellas or hoods up, some with a glowing visor or a light-up jacket. A consistent
faceted, faceless style with varied builds, clothes and colours; many with a small looping
motion (a head turning, an arm lifting, a body shifting weight).

## 2. Context and orientation

`PEOPLE_ANCHORS` gives position, heading, pose, role and group; `SEATS` gives the seated
anchors' stools (built by T02). Motion is periodic over the loop (`AGENTS.md`). The
neighbour's `figures` module was read for technique (lathed rings, a two-bone solver); this
build writes its own and imports nothing from it.

The module, `src/cpm/people/`:

- `mesh.py`: faceted primitives (lathe, tapered segment, box/frustum) into a `MeshData`, made
  into shared Blender meshes with box UVs in the mesh's frame at 64 texels a metre;
  `object_with` links an object's own materials to a shared mesh's slots (`link = "OBJECT"`).
- `body.py`: seven builds; the part meshes (lower body baked per leg pose, torso with apron,
  coat, jacket or light-up trim, head with seven hair styles, five headwears and three glowing
  accents, upper arm, forearm with mitten hand); `Person` (root empty, parts, matrices computed
  without the depsgraph); the two-bone solver; `rot_motion` and `arm_motion`, periodic writers
  over `core.anim.smooth`.
- `poses.py`: the 26 pose names of `layout.POSES`, each a static spec and an `after` step that
  keys the motion and places the props.
- `props.py`: 16 prop kinds, one shared mesh each, tagged `cpm_prop=<kind>`.
- `looks.py`: cloth, skin, hair, apron, plain, glow and phone-screen materials (16 x 16 tiles,
  8 x 8 for skin, 8 x 14 for screens), the clear umbrella plastic, the outfit decks.
- `crowd.py`: deals a build and an outfit to each anchor by role and builds them.

Frames: a person is built facing -Y with +X their left; the root turns by
`layout.yaw(heading, -90)`. Parts: `lower` (pelvis and legs, static) and `torso` under the
root; `head`, `upper_l`, `upper_r` under the torso; `fore_l`, `fore_r` under the upper arms.

## 3. Scope

Owned: `src/cpm/people/**`, `tests/people/**`. Not: stools, stalls, umbrellas' rain.

## 4. Interfaces

Consumes `core.layout`: `PEOPLE_ANCHORS` (135: cook 26, merchant 17, browser 25, seated 20,
group 25 in six groups `g1` to `g6`, queue 9, bouncer 1, passer 12), each `Anchor`'s position,
heading (degrees from +X, counter-clockwise), pose (`POSES`, `COOK_POSE` by cooktop kind),
role, group, `support` and `seat_height`; `layout.yaw(heading, model_front)`; the stall
constants (`COUNTER_Z`, `STALL_DEPTH`, `COUNTER_DEPTH`, `BACK_DEPTH`) for where hands reach.
The kit (`anim`, `geom.set_flat`, `materials`, `pixel`, `palette`, `scene.tag`).

Provides objects in `CPM_people`: one root empty per anchor at its floor point (also when
seated), tagged `cpm_person=<anchor>`, `cpm_role=<role>`, `cpm_group=<group>` (`none` for a
person outside a group, see D3), with the body parented under it; 269 to 359 faces a body
(with props up to 420); held or set-down props `cpm_prop=<kind>` (bowl, chopsticks, cup, can,
phone, umbrella, ladle, spatula, tongs, fan, lid, basket, pitcher, soldering_iron, bag,
bottle). Read by `people-placed` and `food-stalls`.

Assumed of siblings (observed in the harness with T02's food module on 2026-12-14): stools
at `SEATS`, top 0.68 m; bar and counter tops at 0.95 m; the bar's front 0.4 m ahead of a
stool's centre. Bowls and cups set down by seated patrons stand at the layout's counter
height 0.52 m ahead of the stool, not on any object of T02's.

## 5. Plan of work

- M1, the body kit and the poses, looked at close on the stage. Done.
- M2, every anchor filled, clothes and builds from decks. Done.
- M3, the looping motions and props in hands; the `wok`, `noodle_bar`, `groups` and `club`
  views and a wide one looked at, with `--massing` and `--atmos`. Done.

## 6. Validation and acceptance

`node scripts/check-task.mjs T07` exits 0; `people-placed` passes on core plus `people`;
harness pictures close on a cook, a seated patron and a group, and wide over the crowd,
looked at. Human check: the people read as people doing what their role says.

Evidence (2026-12-14, this machine, other tasks running):

- `node scripts/check-task.mjs T07`: PASS in 30.9 s. py-compile 8 files; unit tests 8 passed;
  build 1,184 objects in 1.3 s; scene checks 6 pass: `people-placed` "135 people at their
  anchors (cook 26, merchant 17, browser 25, seated 20, group 25, queue 9, bouncer 1, passer
  12); 6 groups; 1049 meshes, all rendered", `food-stalls` "26 cooks at their cooktops",
  `low-poly` "1049 meshes flat, 44749 faces in all", `pixel-textures` "146 image nodes
  Closest, 139 images within size", `file-reopens`, `rebuild-from-source`.
- With T02 present (`node scripts/build.mjs --only food,people`, then `run_checks.py --ids
  people-placed,food-stalls`): both PASS; `people-placed` checks a stool under every seated
  patron when food is present; `food-stalls` "24 food stalls, 26 cooktops, 39 flames; 26
  cooks at their cooktops".
- `node scripts/test.mjs --module people`: 8 passed (every pose of the layout has a function;
  a person at every anchor, tagged, 40 to 600 faces, flat, prefixed, in `CPM_people`; roots
  face their headings; meshes shared and materials linked per object; hands reach their
  static targets; every F-curve has the Cycles modifier and repeats over 288 frames; props
  tagged and held under a person; seated knees clear of the bar).
- Scratch statistics (`.tmp/T07/stats.py`): build 1.10 s; 1,184 objects on 214 meshes; all
  135 people move; faces a person 269 to 420 (mean 331), body alone 269 to 359; worst
  static hand miss 0.052 m (`seated_n18_wok_seat2`, left hand); 104 props; 156 materials, 139
  images.

Looked at (PNGs opened and viewed; all in `.tmp/T07/`):

- Wide: `p1.png` (people alone, `people` view): a crowd down the aisle, figures read as people
  at every distance; seated ones hover where the stools go. `a_people.png` (`people` view,
  `--atmos` with alley, ends, food, parts): the crowd along both sides to the club's glow,
  silhouettes against the stalls' light.
- Close on cooks: `c_cook.png` (stage), `sheet2.png` (all seven cook poses with T02's food):
  wok cook over flame with a ladle, skewer cook with tongs and fan, griddle cook with spatula
  and bottle, pulled tea from pitcher to cup, fryer, pot stirrer; `f_steam2.png` the steamer
  cook reaching into the stack. Aprons show their stains, caps and bandanas read.
- Close on seated patrons: `c_seat.png`, `f_noodle.png`, `a_noodle.png`: patrons on T02's
  stools, bowls and cups on the bar, chopsticks; legs folded to the stools' foot height.
- Close on a group: `c_group.png`, `a_groups.png` (the `groups` still's camera, `--atmos`):
  g5 round its table, facing in, gesturing, one drinking; light-up trims and visors as small
  accents.
- `--massing --atmos` (`sheet3.png`: `wok`, `noodle_bar`, `groups` stills' cameras and the
  `club` view): every figure stands inside its own anchor column; the queue along its line,
  the cooks at their cooktop markers, the seated in the seat columns.
- Club (`c_club.png`, `a_club.png`): the queue along the south wall under the club sign,
  hoods, beanies, visors; the bouncer by the door with arms crossed.
- Motion (`sheet5.png`, frames 47, 133, 229, seated bar and group): chopstick arms rise to
  the mouth and back, heads turn, a talker's hand moves; no limb flips.
- Umbrella (`a_umb.png`): a clear canopy with ribs and a lit rim over a figure with a visor.

## 7. Idempotence and recovery

The module builds from nothing in about a second; a second build in the same process
resets the mesh cache (`mesh.reset_cache`). Every material and image is get-or-create by
name. The outfits and motion phases come from rngs seeded by the module's name and each
anchor's name, so a rebuild gives the same crowd.

## 8. Progress

- [x] 2026-12-14 Plan written by the orchestrator (design phase).
- [x] 2026-12-14 Probe: object-linked material slots on a shared mesh and the XYZ Euler order
  behave as assumed at 5.2.2 (`.tmp/T07/probe.py`).
- [x] 2026-12-14 M1 and M2: body kit, 26 poses, outfits; first build 1,180 objects in 1.0 s;
  first `check-task T07` PASS (6 cases).
- [x] 2026-12-14 Close looks: fixed the stirring arm (was horizontal at shoulder height,
  read as aiming), the steamer lid and the tea pitcher (in front of the cooks' faces), the long
  hair (a flat slab, now a shell), the umbrella (lower; then ribs and a less clear canopy:
  the clear canopy read as a floating neon ring).
- [x] 2026-12-14 With T02's food: the steamer stacks stand about 0.5 m tall; the steamer cook
  now holds the lid aside and reaches into the top basket.
- [x] 2026-12-14 Tests: 8 written; 2 failed first (the test re-dealt rng-dependent specs;
  a tall build's knee 0.377 m forward against the bar's front at 0.4), both fixed (the spec
  stored on the person; seated hips slide back to keep the knees behind 0.33 m).
- [x] 2026-12-14 M3: required views looked at with `--massing` and `--atmos`; motion seen
  at three frames; acceptance run; status done.
- [x] 2026-12-15 Review round 1, finding 5 (the wok cook's hand tossed while the wok stood
  still): `wok_toss`'s left hand now holds the grip of the wok's left ear handle (`WOK_GRIP`,
  root frame (0.276, -0.536, CZ + 0.374), as T02 builds it) and rises 5 cm with it at
  `toss(t, toss_phase(cooktop))`, where it jerked forward and up from a point beside the
  burner; the phase comes from the cooktop's name by T02's formula (crc32 / 2**32), not from
  `rng.random()`, and the torso's rock follows it. `body.arm_motion` gained `torso=(index, fn)`:
  each key is solved through the torso's pose at that phase, so the hand stays on the handle
  while the torso rocks. The ladle hand and the glances keep their rng draws. Test first:
  `test_toss_phase_pinned` failed on the old code (no `toss_phase`); 9 of 9 pass after. The
  hand against the wok is tested in tests/food (it needs both modules). `check-task T07` PASS.

Failed repairs to any behaviour: 0.

## 9. Surprises and discoveries

- `AGENTS.md` §1 says `--view` takes "every still's name (`layout.STILLS`)", but the harness
  accepts only `MODULE_VIEWS` keys (`hero`, `mouth`, `club`, the modules', `test_wall`,
  `top`): `--view wok` fails with "unknown view". Use `--cam "x,y,z;tx,ty,tz;lens"` with the
  still's location, target and lens (and any `--view`). For the orchestrator to carry to
  `AGENTS.md` or to T00.
- `core.scene.tag` refuses an empty string, so a person outside a group cannot carry
  `cpm_group=""`; they carry `none` (D3). A check that counts groups from the tag must skip
  `none` and `queue`.
- An object's material slots can be linked to the object (`slot.link = "OBJECT"`) over a
  shared mesh at 5.2.2: one mesh wears many outfits (214 meshes for 1,049 mesh objects).
- T02's steamer stacks stand about 0.5 m above the counter (top about 1.45 m): a lid held
  over the stack disappears into it.
- The `noodle_bar` still's camera (18.6, 0.5, 1.45) stands 0.8 m from the anchor `passer_02`
  (17.8, 0.7): that passer's coat fills the right edge of the still (seen in `a_noodle.png`).
  For T09 (the camera) or T00 (the anchor); not changed here.
- A clear umbrella canopy (Transparent mixed with Glossy at 80% clarity) with a lit rim reads
  as a floating neon ring; at 62% with ribs it reads as an umbrella.
- Seated on a 0.68 m stool, a long thigh puts the knee 0.377 m ahead of the stool's centre,
  against the bar's front at 0.4: the pelvis slides back until the knees are behind 0.33 m.

## 10. Decision log

- D1. A person is a root empty and seven mesh parts (lower body, torso, head, two upper arms,
  two forearms with hands) plus props. The lower body is baked per leg pose (stand, weight,
  wide, step, lean, seat_bar, seat_low) and does not move; weight shifts show in the torso.
  Why: about 9 objects a person keeps 135 people near 1,200 objects and a build near 1 s.
- D2. Meshes are shared per build and part; each object links its own materials to the
  slots. Why: "reuse meshes where you can" (brief), variety from materials.
- D3. `cpm_group` is `none` for people outside a group. Why: the tag cannot be empty; the
  plan asks for the three tags on every root.
- D4. Faceless: a faceted skull with ear blocks, no face texture; the head reads by hair,
  headwear and accents. Why: the plan's "faceless style"; it holds at every distance seen.
- D5. Arm motion is IK solved at each key and keyed as Euler angles (smooth, Cycles modifier),
  24 to 144 keys a loop; head and torso motion by sampled periodic functions. No armature, no
  driver. Why: periodic, needs no Python (D-03), and hands follow targets (bowl to mouth).
- D6. Passers-by stand mid-step, posed, with a looking-around head: not walking (A3).
- D7. 64 texels a metre on people with 16 px cloth tiles (plain, denim, stripe, check, knit,
  rain), 8 px skin. Why: a shirt shows a dozen or two texels across in a close still.
- D8. The steamer cook holds the lid aside (T02's stacks are tall), the pulled-tea and
  stirring hands held below the face. Why: seen in close renders.
- D9. Glowing accents kept small: visors 3.5, trims 3, umbrella rims 3, phone screens 2,
  loupe and earpiece 4, soldering tip 6. Why: AGENTS.md (keep emission low, glow from bloom;
  `dark-with-accents`).
- D10. Seated patrons' knees stay behind y = -0.33 (root frame) by sliding the pelvis back.
  Why: the bar's front is 0.4 m ahead; a knee is about 0.05 m thick.

## 11. Contract change requests

None.

## 12. Outcomes and retrospective

Done: 135 people at their anchors, every role's pose, 135 of 135 moving over the loop, 104
props, 1.1 s to build, 44,749 faces in all; `check-task T07` passes; `people-placed` and
`food-stalls` pass with T02's food present.

Not verified:

- `dark-with-accents` and the other scene-wide checks with everything present (the gate's).
- The people under T09's final still cameras and at 4K; only the layout's rough still
  cameras at 960 x 540 and 640 x 360.
- Motion over the whole loop by eye: three frames seen; periodicity proved by the tests.
- Clipping against T03's parts tables and T05's standing tables: only T02 was built close
  with the people; the merchants' hands are aimed at the layout's counter height and the
  groups stand 0.5 m or more from the tables' edges.
- The fryer cook's basket prop against T02's own fryer baskets: not looked at close.

Weak spots for polish (T11): the long-hair shell reads as a helmet from behind; heads are
dark-faced silhouettes in warm stall light (by design); the steamer cook's lid is mostly
hidden behind the body.
