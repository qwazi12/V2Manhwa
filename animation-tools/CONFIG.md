# CONFIG: what is configured, and where
Matches the code at the commit it sits in; if it drifts, that is a defect.

## Project file (`projects/NAME.json`)
Field | Meaning
---|---
`name` | short plain name; also the default output folder `out/NAME/`
`about` | one line for the report
`source.origin`, `source.note` | where the material came from. A project file cannot grant release permission: only the owner's signature can
`records` | optional: folder of panel records (`PANEL.json`, made by the chapter analyser: the panel's camera sentence and each character's box and facing). The composition gate reads them. They are private source material and are not in this repository; with no folder, or none on disk, every shot made from a panel is NEEDS REVIEW, never a pass
`plan` | path of the shot plan (a Python file with `SHOTS`, optional `ANCHORS`, optional `SOURCE_CAST`), for projects with baked movement. A rig contract written into a plan does not count: see Model sheets below
`stages` | list, in order

A stage is one of:
- source files: `{"id", "files": [paths inside the tools or the project's folder], "kind": "code"|"data"|...}` (a raw kind)
- given files with gates: `{"id", "files": [...], "kind": "design"}`. Each file is registered as `design:FILE-NAME` (names plain and used once) and its gates are run
- a command: `{"id", "needs": [earlier stage ids], "run": ["{py}", script, args...], "cwd": folder inside the tools, "makes": [{"id", "kind", "path", "shot"?, "frames"?}], "retries": 0-5 (default 1), "timeout": seconds (default 3600), "diagnostic": true|false}`

Placeholders in `run`: `{py}` this Python, `{root}` the tools, `{out}` the project's published files (read only), `{stage}` this attempt's folder (write here; paths in `makes` are relative to it).

Output paths: relative, inside the output folder, no two outputs of a project the same file (compared after tidying the path, ignoring capitals and how accents are stored), none inside another, none on a name the runner keeps (`manifest.json`, `manifest.json.lock`, `gate-report.md`, `gate-report.json`, `logs/`, anything starting with a dot).
Rules checked before anything runs: unique plain ids; needs only earlier stages; the command is this Python; output paths relative; kinds known to the policy; source files inside the tools or the project folder; output folder not inside the tools' code.
Projects today: `ch34-sample.json` (the 708-frame regression scene), `storm-street.json` (a second, unrelated scene). Both grey only.

## Release policy (`studio/policy.py`, the single source)
Kind | Gates and rule versions
---|---
plan | coverage cov-2, frames tl-2
bake | source src-1, joints jnt-1, movement mov-8, camera cam-4, blocking blk-6, contact int-1, timeline tl-2, continuity cut-3, actors wld-1, composition cmp-2
sheet | sheet sheet-1
design | sheetdata sheetdata-1, design owner-design-1 (a person, role owner)
rig | rig rig-2
world | world world-1
preview | review review-1 (a person, role reviewer)
plate | plate: not built
sound | sound: not built
film | timeline tl-2, sequence: not wired, shot: not wired, playback owner-1 (a person, role owner)
Raw kinds (no gates): panel, code, data, report. Given kinds (files a project is given that still have gates): design. A gate marked not built or not wired blocks whatever is on record.
Which check answers which gate: `studio/gateset.py` (ROUTES), the one place a gate is wired.

## Model sheets and rig contracts (`gates/rigcontract.py`)
Item | Value
---|---
Model sheet data | one JSON file per character, format `model-sheet-1`: id, version, character, skeleton, unit, scale, tol, rest lengths, stretch entries, optional `fixture`
Approval | the owner's signature on the sheet's `design` gate. Until then whatever needs the sheet is blocked
Fixture sheet | `"fixture": true`: registered as a draft. Only diagnostic stages may use it; everything made from it is a draft; never releasable, signed or not
Rig contract set | made by `python3 gates/rigcontract.py extract OUT.json SHEET.json [...]`, format `rig-set-2`; each contract carries the sheet's id, version and the SHA-256 of the sheet file
Binding | gate `rig`: every contract equals, number for number, a model sheet on record as an input of the contract file
Use | the bake stage lists the rig stage in `needs`. The movement gate (MOV-09) reads the contract from that input only
Skeletons | trusted schemas in `SKELETONS` (today: `humanoid`, 8 bones). A contract names one; it cannot define its own
Units | `m`, `cm`, `mm`, declared by the contract and by the baked data (`unit`), converted
Tolerance | default 0.03, at most 0.10
Coverage | every bone in every frame the character is in, per shot; anything not measured is a FAIL
Real characters | none has a sheet or a contract. Numbers are never invented

## Design sets, exposure sheets and layer stacks (built and tested; NOT yet part of the runner)
These three checkers run on their own from the command line and from their tests. `studio/run.py` and the release policy do not call them yet, so nothing in a release depends on them today.

What | Where | Rules | Read
---|---|---|---
Design set: the pictures of one character or prop (views, expressions, props), each with its file hash and the source panel region it comes from, or marked inferred | `design/provenance.py` | dsn-1 (DSN-01 to DSN-07) | `design/README.md`
Exposure sheet: which drawing is on which frame of which layer, per shot | `finish/exposure.py` | exp-5 (EXP-01 to EXP-06; exp-5: a drawing of several actors names the design of each); typed parent records and draft design records from `finish/parents.py` | `finish/README.md`
Layer stack, compositing and frame export | `finish/layers.py` | lay-3 (LAY-01 to LAY-05, EXPORT-01; out of the picture; camera placement of held drawings) | `finish/README.md`
Guide pack for the artist: pose pictures, frame ids, camera, joints | `finish/guides.py` (pictures by Blender through `grey3d/render.py`) | guides-1 (GDE-01) | `finish/README.md`
Assembly: drawings to sheet, stack, frames, video, contact sheet | `finish/assemble.py` | asm-5 (ASM-01, 02, 03, 05 to 10, VID-01), background bkd-2 (`finish/backdrop.py`) | `finish/README.md`
World actors: everybody in a scene has a state, a reason and an answer to what happens, on screen or off | `gates/world_actors.py` | wld-1 (WLD-01 to WLD-07) | below
One air: hair, cloth, branches, leaves, dust and loose things answer one field, each as what it is | `world/air.py`, `world/engine.py` | air-3 (AIR-00 to AIR-08) | below; not yet a runner stage
Source composition: a shot made from a panel is framed as the panel is | `gates/composition.py` | cmp-2 (CMP-00 to CMP-07) | below; a gate of every movement file

- **Measurements are bound to pictures.** A model sheet names the turnaround views its numbers come from (`"parents": [{"asset", "sha256"}]`); DSN-06 fails a sheet with no parents, with a parent that is not the file on disk, or with a bone length that does not follow from the landmarks on those views. An approval names every file hash and the set's own data; any change voids it (DSN-07). A made-up set (`"fixture": true`) never passes as the design.
- **Cadence (finished film is always 24 frames a second).** Fewest drawings a second, and the longest a drawing may be held: dialogue 8 (3 frames), walk 12 (2), run 12 (2), action 24 (1), moving camera 24 (1), continuous effects 24 (1). A hold must be declared with a reason and goes to a person. Copies of one drawing under different names are one drawing (EXP-04).
- **Frame count of a shot.** The film's timeline (`gates/timeline.py`, `ranges`) is the contract. Rounding a shot's own start and end times gives a different count for four sample shots (B, D, M, O, one frame each way), so when this is wired in the sheet is checked against the timeline's frame range, not against the rounded times.
- **Exit codes** of the three tools: 0 PASS, 1 FAIL, 3 a person must look, 2 wrong use.

## People and roles (`studio/signer.py`, `studio/trust/`)
Setting | Value
---|---
Signature tool | `/usr/bin/ssh-keygen -Y sign|verify`, Ed25519 only
Namespace | `studio-decision-v1@v2manhwa`
owner | may: release permission for the source, playback, approval of a model sheet (`design`), and anything a reviewer may
reviewer | may: resolve NEEDS REVIEW findings, record a reviewer's look. May not: override a FAIL, grant release
Tools | no key, no role; their verdicts are recomputed, never signed
Enrolled | nobody

## Environment
Variable | Used by | Meaning
---|---|---
`MANHWA_PROJECT` | `regress/m0.py` private tests, plan coverage | folder of the recap project's panels (not in this repository). Unset: those tests are skipped and reported as skipped

## Times
Timestamps in manifests and logs are UTC (`...Z`).

## Paths, feet and skids (grey3d/figure.py)

How a body moves over the ground is authored in the scene file; how the gate judges it is in gates/blocking.py. These are the settings.

- **Ground path.** A list of keys `[t, x, z]` or `[t, x, z, option]`. Between keys the body moves in a straight line at one speed. At a key the change of velocity is spread over |change| / a seconds, a = 7 m/s^2 (`AMAX`; a figure's style may set `accel`). Away from the keys the body is exactly where and when the keys say. `option` is a number (that key's own acceleration) or `'sharp'` (the velocity changes at once: a blow, which the plan must also author as a force or the blocking gate fails it). The first key is sharp unless it says otherwise. If two keys are too close for their blends, both blends are shortened; the gate reports it if that is too sharp.
- **`throw(t0, p0, t1, rest, a=6.5)`** gives the keys for a body thrown at t0 from p0 that lands at t1 and is stopped by friction alone, at `a` m/s^2, exactly at `rest`: one steady speed in the air, slowing only after landing. **`skid(t, p, v, a=6.5)`** gives the key for a body at p moving at v that friction stops.
- **Feet.** A foot on the ground stays on its mark while the body moves or turns. When it is more than 0.06 of body height (`TOL`) from where the pose wants it, it steps there: lifted, 0.18 s (`STEP`), one foot at a time, the further one first. A foot goes with the pose only when it is not carrying weight on a mark: in the air, in a walk or run (the gait plants it), or with the pelvis under 0.30 of body height (`LOW`: hands and knees or lower). Coming off a mark it is carried to the pose over one step's time, lifted.
- **Skids.** A foot slides along the ground only inside a skid the plan authors on the shot: `slip=[dict(who=..., foot='L'|'R'|'both', t=(from, to), max=metres, reason='...')]`. The scene hands the same entries to the rig, so the plan is the one place a skid is written. The blocking gate (BLK-05) holds an authored skid to the way the body or the force goes and to `max`, and reports it NEEDS REVIEW for a person; any other slide of a planted foot fails.

- **Acceleration at keys (BLK-07, blk-4).** The bake writes the rig's own path report (`paths`): for every key, the acceleration its blend really uses, exactly. A key that uses more than it was allowed (keys too close together, so the rig shortened the blend) is a FAIL, force or no force. A key the plan allows more than 7 (`[t, x, z, 9.5]`) must have its whole blend inside a force the plan authors on that body, push the way the force pushes (within 60 degrees) and ask for no more than 7 plus the force: then it is NEEDS REVIEW. A sharp key that changes velocity by more than one frame's limit must be inside an authored force. Data with no path report is NEEDS REVIEW.
- **Low bodies.** A body whose pelvis is under 0.30 of its height (`LOW`) does not have its feet held to marks (a lying or crawling body moves them with it). Where such a body changes pose and its feet change place, mark the pose key `'step'` as a fifth entry, `[t, 'pose', {}, seconds, 'step']`: each foot is then lifted and put down, left then right, no higher than a quarter of the room under the pelvis. Unmarked, the feet travel along the ground.

## Bends and joint speed (gates/movement.py, rules MOV-10 to MOV-12)

Measured in the body's own frame (spine and chest), so a whole body that turns does not count as a limb turning.

- **MOV-10, the side a knee or elbow bends to.** FAIL: 90 degrees or more in one frame; 30 or more with the end of the limb and its root both still (under 1.5 cm and 3 cm in the frame); 45 or more in one frame with quiet frames either side (under a quarter of it); out and straight back within two frames (a pop) at 45 or more each way. NEEDS REVIEW: 45 or more a frame, sustained. Not judged where the limb is nearly straight (under 15 degrees of bend), because the side is not defined there.
- **MOV-11, how fast a knee or elbow opens or closes.** FAIL: over 2000 degrees a second at a knee, 2500 at an elbow (`FLEXMAX`); or 25 degrees or more one way and back in two successive frames with quiet frames either side (a snap). NEEDS REVIEW: over 800 degrees a second with the end of the limb still (`HELD`), over 1200 otherwise (`FREE`).
- **MOV-12.** A frame in which the limb solve had to choose the bend side itself (the rig report's `pole`) is NEEDS REVIEW.
- **No limb through another person (BLK-08, blk-6).** For every pair in a shot the blocking gate measures how near the middle line of each arm and leg bone of one comes to the middle line of the other's trunk (hip to neck) and to the middle of their head. Nearer than 0.06 m to a trunk or 0.07 m to a head is inside any body: FAIL. Nearer than 0.10 m or 0.11 m is inside a body of ordinary build: NEEDS REVIEW. The last 30% of a forearm or shin is not counted, because a hand or a foot may lie on a body. Figures are lines with no thickness, so these are limits on the lines, not a body model. Before this rule only the two trunks were compared (BLK-03) and an arm could lie through a chest for a whole shot unseen. From blk-6 every limb that comes too near is its own finding: the pair, the limb, the first and last frame it is too near, how many frames, and its own closest clearance with the frame. Under blk-5 only the worst limb of a pair was reported, and in shot L a thigh inside her trunk hid behind a forearm. These limits are diagnostic defaults on middle lines; they are to be replaced by a body envelope from approved character dimensions (trunk, head and limb radii) with named surface contacts, and are not to be loosened meanwhile.
- **The shield and the throw in the sample (K and L).** He hauls her past his left side a full half metre clear and she ends ahead of him and to his left, beside and in front (hips never nearer than 0.5 m across the ground; before, 0.41 m, with his thigh and forearm inside her). His left hand holds one point on the back of her collar from the catch at 14.6 s to after the landing: `collar(down, out)` gives a point on the back, measured square to the spine however far the body leans. Before there were two holds with a gap between them, the second aimed at a point that fell inside her trunk when she leaned. In the air the two fly at one speed (`together(...)` gives the friction that makes it so), so the hold neither stretches nor crushes; after they land she slides further than he does and he lets go. His elbow direction is kept until 24.3 s, a little past the release, so the elbow does not flip as the hand comes away.
- **Authored elbow direction (`poles`).** A figure may carry `poles=[(t0, t1, 'L'|'R', who, direction)]`: over that time the elbow of that arm is asked to point the way `direction(joints of who)` gives, blended in over 0.25 s and out over 0.2 s like a held hand. For an arm laid over or round someone, where the usual "back and down" would put the elbow through them. With no `poles` the solve is unchanged (the baked sample was byte-identical before any was authored). From 36.9 s the scene solves the hero's trunk once before the others, so the man he carries can be placed against his shoulders; his full solve follows as before.
- **The carry in the sample (V and W, source panel 008_001).** The injured man's left arm falls out to his side before the catch, lies behind the hero's neck as the hero comes in low in front of it, and ends on the front of the hero's far shoulder, where the hero's left hand holds the wrist; the hero's right arm goes under the raised arm and round his back. The hand rests on the shoulder, not lower on the chest as drawn: an arm laid behind the neck does not reach further without passing through the hero.
- **The grey preview.** Each shot's clip is 1920 x 720: an overview from above that draws every actor in the shot with their whole paths, four views (top, side, front, three-quarter) cropped to the action group, the camera view with everyone, a speed graph and a list of who is in the shot. The action group is the actors the plan names (focus, extra, meet) and anyone within 6 m of one who moves more than 0.5 m in the shot. One colour per actor of the film, no two alike. The contact sheet holds up to twelve frames spread over the shot, always the first and the last.
- **What a test run judged.** `regress/run.py` and `regress/m2.py` print an EVIDENCE line, and the M2 result file stores it: the sha256 of each source file the movement is made from (scene, plan, rig, baker, camera, run table, the gates), one sha256 over all of them, and for the regression library the sha256 of the movement data and whether it was baked then from those sources or was a file handed in.
- **Shots N and O in the sample.** N: the hero takes 0.4 s, not 0.25, to pull each foot under him as he gets up (pose keys at 26.14 and 26.56); his knee no longer closes at 1222 degrees a second (now 779, under the 1200 a person is asked about). O: the camera stands off the hero's line to the forming figure (camera at -26.6, 1.6, -0.25, looking at -19.29, 1.1, 5.97), so the figure forms in the empty haze to his right and never behind his shoulder; nobody was moved.
- **A limb that cannot be measured (MOV-13).** Missing evidence is never a pass. A joint missing from the data, a bone with no length or a value that is not a number: FAIL. A body with no usable frame of its own, or a bent limb whose turn cannot be worked out: NEEDS REVIEW. A limb that points the opposite way in the next frame is a MOV-10 FAIL. The one exception is a limb bent under 15 degrees, which has no bend side. A run in which no limb was compared at all is NEEDS REVIEW. Every figure is taken to have two arms and two legs.
- **Across cuts.** A cut changes the camera, not the body: consecutive frames are compared whether or not the shot changes between them. Only a real gap in time between two frames stops the comparison.
- **Calibrated per motion.** The rig reports what each figure is doing in every frame (rig report: `motion`, `'run'`, `'walk'` or empty). In the run cycle the 45 degrees above is 75 and the 1200 is 1600 (`RUN`): a sprinting leg turns through a large part of its cycle in one frame of 24. The motion can only move a review level. The FAIL limits of 90 degrees, 2000 and 2500 degrees a second, the held-still rule and the snap rule are the same in every motion.
- These figures are settings of the gate, not measurements of a character. They were set against the approved run cycle and the sample's faults (two knees changing sides at 179 and 156 degrees in one frame, which the gate found and which are repaired).

## The blast and the catch in the sample (grey3d/scene34.py)

- **Shot L, thrown bodies.** `flight(seed)` gives each thrown runner six keys from the blow: hit, thrown, reach, touch, crash, slide. Odd seeds lead with the other arm; each seed is a little early or late. The hero and the disciple have their own keys (struck, wrap, brace, touch, downed; jolt, tuck, untuck, touch, crash, slide). In `touch` the hands are on the ground while the pelvis is still 0.23 of body height up: the arms take the landing first. Nobody turns head-under. The hero's hand stays on the disciple until 24.12 s; the plan releases it in M.
- **Shot V, the catch.** The falling man finishes his turn at 36.55 s, pitches forward and down from 36.7 s (pelvis to 0.30 of his height at 36.98 s), is held low at 37.2 s and only then lifted (to 37.95 s). The hero brakes, steps in on a wide base at 36.9 s, sinks to 0.395 of his height and leans back at 37.12 s as the weight arrives, then rises with him. The hero passes the meeting point before the falling man's trunk gets there; their trunks stay 0.16 m or more apart.

## Elbows (grey3d/figure.py, ik)

- An arm's bend is asked for by a hint (behind, down and outward of the chest). An arm that swings through the line of that hint would have its elbow flip sides in one frame. A second hint (outward and up, `hint2`) takes over smoothly inside 25 degrees of that line (`POLE2`), so the elbow's side is a continuous function of where the arm points. Outside 25 degrees nothing changes. The solve still uses one frame alone. Legs have one hint only.

## Everybody is somebody (gates/world_actors.py, wld-1)

A gate of every movement file, required by the release policy (`actors`). The plan states, for every actor and for the whole film, what
they are doing and why; the gate measures the baked joints in world space against it. The camera is never acting: where an actor is in the
picture is reported and never judged.

    STATES={actor: [dict(t=(from, to), state='in words', conscious=True|False, posture='standing|crouching|kneeling|low|lying|moving|carried|thrown|floating',
                         condition='injury and energy', support='what holds them up', attention=actor | (x,y,z) | None, goal='what they are trying to do',
                         source='panel id' | 'own choice', still='why they may be motionless', cannot=['stand'|'walk'|'run'], moved_by='what moves an unconscious body',
                         ignores={event id: 'why'}, appears='where from', leaves='where to')]}
    EVENTS=[dict(id=, t=(from, to), at=actor | (x,y,z), by=[who does it], reach=metres, what='in words', source=, force=True when it moves bodies itself)]

Rule | Checks | Verdicts
---|---|---
WLD-01 state | Every actor in the movement has a complete state at every moment it exists; every actor the plan names is in the movement | FAIL
WLD-02 stillness | A conscious actor with no joint over `LOW` for `LONG` or more needs a stated reason in every state the stretch runs through, must breathe (chest and shoulders travel `BREATH`), and must look at what the plan says they attend to on `ON_SHARE` of the frames. The stretch is followed across state changes and cuts | FAIL. Longer than `REVIEW_AFTER`: NEEDS REVIEW even when justified. An unconscious actor must not move unless `moved_by` says what moves them; unconscious by our own choice: NEEDS REVIEW
WLD-03 answer | Each conscious actor within an event's reach turns to it (nose `TURN` nearer), or a joint speeds up (`MOVE` and twice the level before), or their travel changes (`SWERVE`), before `REACT` after it ends | no answer: FAIL; `ignores` with a reason: NEEDS REVIEW; an answer sooner than `REACT_MIN` to an event that is not a force: NEEDS REVIEW
WLD-04 continuity | No actor jumps (`JUMP` m/s), appears or vanishes without `appears` / `leaves`, in or out of the picture | FAIL
WLD-05 posture | The pelvis is in the band the stated posture gives on `POSTURE_SHARE` of the frames; nothing the state says they `cannot` do is done | FAIL
WLD-06 copies | No two actors move every joint the same at the same time for `COPY_FOR` | FAIL
WLD-07 own choice | States the source does not show are listed for a person | NEEDS REVIEW

Setting | Value
---|---
`LOW`, `LONG`, `REVIEW_AFTER` | 0.06 m/s, 3.0 s, 8.0 s
`BREATH` | 0.004 m
`ON_TARGET`, `ON_SHARE` | 45 degrees, 0.6
`REACT`, `REACT_MIN` | 1.2 s, 0.1 s
`TURN`, `MOVE`, `SWERVE` | 20 degrees, 0.20 m/s, 0.6 m/s
`JUMP` | 16 m/s
`COPY`, `COPY_FOR` | 0.01 m/s, 2.0 s
`POSTURES` (pelvis height as a share of body height) | lying 0 to 0.15, low 0 to 0.27, kneeling 0.18 to 0.38, crouching 0.26 to 0.46, standing 0.40 up

All are diagnostic defaults. The rig gives two things for this, both off unless a scene asks: `figure.watch` (the head follows a person or
a point, within a limit) and `style['breath']` (the chest rises). What it does not do: it does not judge whether a reaction is the right
one for the story, and it reads joints, not finished pictures; the drawing schedule is held to the same states by ASM-10 (`finish/README.md`).
Wind, cloth, dust and other materials are not modelled yet.

## One air for everything (world/air.py, air-3; world/engine.py)

Hair, cloth, branches, leaves, dust and loose things ask one field, `World.field(p, t)`, and each answers as what it is. Nothing chooses a
direction of its own, and nothing is reset by a camera cut: the simulation takes no camera.

Built and tested on made-up scenes. **Not yet a stage of the runner.** The sample's hair asks the same field through the bake (see the switch below).

An entity record (`air.entity`): `id` (never changes), `material` (one of `engine.MAT`), `attach`, `at`, and what is known of it.
`mass` (kg), `drag` (kg/s, linear: force = drag x speed through the air) and `stiff` may be `None`: unknown and not guessed; the record then goes
to a person and the material's default is used. A thing whose record states drag 0 is not carried by the air at all (air-3; found by Dot): a loose one falls as exact free fall, AIR-02 passes it for NOT travelling with the air and fails a track that does. What the air did to a loose thing is its sideways travel beyond the sideways speed it came into the event with. When mass and drag are both known they are used (air-2): the thing answers the field at
`1 - exp(-T_REF x drag / mass)` of what dust does (`T_REF` 0.2 s: the share of the air's speed a loose thing of that mass and drag picks up
in that time), a loose grain closes on the air's speed in `mass / drag` seconds and falls at `g x mass / drag`. So a heavier thing of the same
drag answers less, and two things with the same drag for their mass move alike. Gravity pulls all alike. This is linear drag, a model choice.

attach | what it is | settings
---|---|---
`root` | hangs or stands from one fixed end: hair, a sash, a rod | `length`, `stiff` 0 limp to 1 rigid, `rest` direction, `nodes`
`stem` | bends and springs back: a tree, a pole | `height`, `hz` its own sway rate, `damp`; `leaf=dict(release=m/s2)` lets a leaf go
`ground` | loose grains the air lifts above a threshold: dust, sand | `lift` m/s2, `rate`
`free` | not attached: a leaf already in the air |
`rigid` | does not move in any wind: a wall, a set paving stone |

rule | what it holds
---|---
AIR-00 tracks | the caller states the time range (`check(..., t0, fps, t1=...)`); every entity has a track and every track an entity; every frame of the range is there with the points its attachment has; every number is finite. Otherwise FAIL for that thing and nothing else is claimed about it. No range given: FAIL of the whole check
AIR-01 record | an id of its own, a known material and attachment; unknown mass, drag or stiffness is NEEDS REVIEW, never guessed; a mass not above zero, a drag below zero or a stiffness outside 0 to 1 is FAIL
AIR-02 answers | in an air event an exposed thing that can move does move; if not, FAIL, or NEEDS REVIEW when its record gives a `reason`
AIR-03 direction | it goes the way the air goes there, within `DIR_MAX` 60 degrees
AIR-04 still | a rigid thing does not move at all, in any direction, on any frame, air or no air; a sheltered thing moves at most `SHELTER_SHARE` 50% of its `peer` in the open
AIR-05 attached | a fixed end stays within 1 mm of its anchor on every frame; a strand never grows longer than its length
AIR-06 timing | nothing starts before the air does; `DECAY_S` 4 s after it stops an attached thing is back within 35% and dust has settled
AIR-07 calm | with no air moving nothing travels more than `CALM` 4 mm and no grain is lifted. A loose (free) thing may fall: no faster than free fall, never upward, and sideways no more than 4 mm (a leaf with drag: `LEAF_SLIP` 12 cm)
AIR-08 unbroken | no jump over `JUMP` 12 m/s between frames (a loose thing may also be as fast as its fall has made it); grains are never recreated (the count lifted never goes down)

An air event is a stretch in which the open field is above `EVENT_MIN` 0.5 m/s2. All limits are diagnostic defaults.

Engine changes that go with it:

- `World.field(p, t, gain=None)`: `gain` is `{force id or kind: number}`, how strongly the asker answers each force. Unnamed forces count in full.
- Shelter: a world whose laws say `shelter: true` gives a wind only 15% of its strength in the lee of a solid (`World.lee`), within 6 times the
  height the solid stands above the point. Worlds without the law are unchanged, so nothing baked before moves.
- `World.strand(stiff=...)` now uses stiffness. Before, the value was accepted and ignored. The default 0 behaves as before.

**The sample's hair: `HAIR_AIR`.** `grey3d/bake.py` moves hair by the scene's own `wind()` unless the scene file sets
`HAIR_AIR=dict(gain={...})`; then every hair node is moved by `World.field` at that node. **The sample scene sets it since 26 Dec**
(`gain={'vortex pull': 2.2, 'blast': 1.8, 'night breeze': .7}`; the gains are our own choice, not source fact). Measured fault before: hair wind
and world field 179.1 degrees apart at film frame 619. Now they are 0.0 degrees apart. Between the two, no body joint and no stone changes
on any frame (test AIR-R2), and hair guides move (shot W: up to 55 px), so every drawing that shows hair made over the earlier movement
is sent to a person by the assembler with the distance the hair guide moved (ASM-08, NEEDS REVIEW); a drawing whose body or camera guide changed is refused.

What this is not: a fluid solver. Air does not flow round things, shelter is a shadow behind a solid, and grains do not collide. An entity's
anchor is a fixed place in the world: it is not yet carried by an animated bone (the sample's hair is, but through the bake, not through this file).
Cloth here is a strand, not a surface. Nothing draws from these tracks yet.

## Framed as the panel is (gates/composition.py, cmp-2)
The four tests on the real sample (CMP-R1 to R4) read the real panel records, which are private: they run when `MANHWA_PRIVATE_FIXTURES`
names the folder that holds `composition-records-ch34.json` and are SKIPPED otherwise. No panel text is in the repository's tests.

A shot whose plan names a source panel must look like that panel: same size, same view, same side, same place, and the whole figure where the
panel shows one. It is measured on the baked camera and joints, against the panel's record. It does not judge acting, drawing or likeness.

Rule | What it checks | Verdicts
---|---|---
CMP-00 | the panel has a record, and the shot's subject is found among the record's characters (`SOURCE_CAST` in the plan: actor id to a word of the record's name) | no record, or subject not found: NEEDS REVIEW
CMP-01 | the size the plan states is the size the record states | different: FAIL; different with `src_differs='reason'` in the plan: NEEDS REVIEW; record states no size: NEEDS REVIEW
CMP-02 | the camera shows the size the record states: the subject's head as a share of picture height, middle half of the shot's frames, in the camera gate's own bands (`grey3d/camera_gate.py` `SIZE`, one table for both gates) | outside: FAIL; within `EDGE` (10%) of the band: NEEDS REVIEW
CMP-03 | the subject faces the side of the picture the record says | opposite: FAIL; plan `flip='reason'`: NEEDS REVIEW; toward or away from the camera, or record names no one side: NEEDS REVIEW
CMP-04 | close shots: the head is in the same third of the frame, left to right, as the subject's box in the panel | neighbouring third: NEEDS REVIEW; opposite: FAIL
CMP-05 | a full shot shows the subject from the top of the head to both feet | cut on more than `CUT_MAX` (10%) of the shot's frames: FAIL
CMP-06 | the view is the record's (frontal 0 to 35, three-quarter 25 to 65, profile 60 to 115, from behind 110 to 180): the turn, seen from above, between where the face points and the line to the camera | outside: FAIL; within `VIEW_EDGE` (10 degrees): NEEDS REVIEW; face pointing straight up or down: NEEDS REVIEW; record names no view: no finding
CMP-07 | the subject is in the movement file, in front of the camera, with the joints the measures need (head, hip, the way the face points; both ankles for a full shot) on every frame of the shot | FAIL, with the frames. An absence the plan declares (`absent=dict(over=(t0, t1), why='...')`, times in seconds) is NEEDS REVIEW with the reason, never a pass. CMP-05 counts a frame he cannot be seen whole on as cut (cmp-2; found by Dot)

All numbers are diagnostic defaults. A shot with no source panel gets no finding. A panel with no character in it (a beam, a blast) is
judged on its stated size only. The subject is the shot's `focus`, else `on`, else the first of `who`.

The sample, 26 Dec. On the movement before: H FAIL (plan and camera a close-up, head 46% of the picture; panel 006_001 is an extreme
close-up), T FAIL (the same, head 40%; panel 007_001), Q FAIL (full shot, feet out of the picture on 11 of 43 frames). Changed, cameras
only, world positions untouched: H, P and T re-framed as extreme close-ups, T's camera now goes with the head as it snaps back, P turned to
the panel's three-quarter view, Q widened so he is whole. Now: nothing fails; 8 findings are for a person (three records state no size in
words; three state no one side; Q's figure faces the camera where the record says left; W shows the hero at 22 degrees where the record
says three-quarter, and W's camera was left alone because drawings exist over it).

Not covered: vertical placement, tilt and canted frames, how much of a group is in the picture, where the gaze goes, anything about the
drawn face. Panel records are not yet registered inputs of the runner, so a changed record does not by itself make an old verdict stale;
each CMP-00 finding names the record's hash so a person can see which record was read.

## Each actor in the drawings themselves (finish/art_actors.py, art-2)
Built and tested; NOT yet a stage of the runner, and there is no automatic observer yet (see the limits).

The exposure and assembly gates judge a layer as a whole. In a drawing of two people, one may act while the other is the same picture
on every exposure, and the layer passes because it changes. This gate judges every actor alone, on what was SEEN in the delivered cel.

    python3 finish/art_actors.py PACK_DIR OBSERVATIONS.json [--cels DIR] [--holds HOLDS.json] [--expected LEDGER [--shots W,V]] [REPORT.md]

It reads observation records (Dot's landmark contract of 26 Dec): one record per cel exposure with the shot, the first and last film
frame, the cel's path, sha256 and canvas, who the cel shows (`members`), and per actor a list of landmarks: `id`, `xy` in canvas pixels,
`visibility` (visible, occluded, out-of-frame, ambiguous), `method`, `uncertainty_px`, and optionally `hold: "reason"`.

| Rule | What must hold | Otherwise |
|---|---|---|
| ART-00 | the record names a shot and frames of the pack, the pack's canvas, a cel hash; exposures of a layer do not overlap; with `--cels` the file is on disk with that hash | FAIL; without `--cels` NEEDS REVIEW (hash and paint not checked) |
| ART-01 | every member of the cel has a record of their own | FAIL: nobody is inferred from the layer |
| ART-02 | a landmark is a known point, in the picture, on paint; "occluded" has another actor in front in the guide; "out of frame" is outside the guide's frame | FAIL; a proposal (method or observer naming the guide, the generator or the worker; no method) is set aside and the actor goes to a person |
| ART-03 | an observed point is within 0.5 head heights of its guide joint | NEEDS REVIEW to 1.0, FAIL beyond |
| ART-04 | the point moves as the guide moves the joint, camera taken out: planned motion over 0.25 head heights (never under 6 px) shows at 45% or more along its direction and within 60% of its length; it does not move where the guide holds it. Compared with the first observed exposure and with the nearest earlier one since which the plan moves it enough (a freeze in the middle) | FAIL. Still by plan all shot: PASS only with a declared hold |
| ART-05 | head, pelvis, wrists, ankles that the guide shows in the picture and uncovered are observed | NEEDS REVIEW, named |
| ART-06 | landmarks are observations: not the guide's own numbers on every exposure, not moving between two exposures of the same file, not moving where the cel is pixel for pixel the same around them | FAIL |
| ART-07 | the plan's ledger (`--expected`): every actor and exposure the plan has drawn is observed, and nothing is observed that the plan does not have. The ledger is the art job list (one job a line), an expected-exposure file made from it, or `{expected: [{shot, exposure, members}]}`; it is never taken from the observations. `--shots` limits it to the shots being judged | FAIL, by actor, with the frames; an unreadable or empty ledger is refused. No ledger: NEEDS REVIEW, since nothing then shows what was left out |

An uncertainty is a number of pixels from 0 up; anything else fails the record. A landmark whose stated uncertainty is over UNC (0.25)
of a head height, never under 4 px, is too uncertain to count as seen: it is set aside, proves nothing and widens no limit.
Art-2 closes three ways round art-1 that Dot found on 26 Dec (tests ART-N11 to N13): an actor taken out of the records, records
thrown away, and an uncertainty of 500 px that made every limit as wide as the picture.

A point that is only a proxy (`face_skin_centroid_proxy`) can fail an actor and can never pass one. All limits are diagnostic defaults,
stated in head heights of that actor at that depth so they scale with the size of the figure in the shot.

Real regression (test ART-R1, private): the wounded man in shot W as drawn on 26 Dec. Frames 648 to 660: planned (+26.1, -59.1) px, drawn
(+0.9, -13.7) px. He fails alone; the hero, of whom nothing was measured, is sent to a person. The measurements of real drawings are not in
the repository: the test runs when `MANHWA_PRIVATE_FIXTURES` names their folder and is reported as SKIPPED otherwise. The same fault is
rebuilt with made-up people in ART-R1s, which always runs.

Limits, plainly: the gate checks observations, it does not make them. Who observes is not proven by the numbers; with `--cels` a claim
that does not match the paint is caught (off the paint, or moving where the drawing is unchanged), without them it is not and the
record is NEEDS REVIEW. Contact between two actors, identity (is that paint really this actor), and acting are not judged here.

## The drawing worker (finish/art_worker.py, work-2)
Built and tested; NOT yet a stage of the runner. It does not draw: it prepares the request, hands it to a drawer and keeps the books.

    python3 finish/art_worker.py JOBS.jsonl OUT_DIR [--shots Q,S] [--actors NAME] [--ids ID,ID] [--cache DIR] [--workers N] [--tries 2] [--limit SHEETS] [--dry]

JOBS.jsonl is the art job contract as it is written (one cel of one actor for one exposure a line: guide picture with its hash, its pack
and movement hashes, camera, joints; source panels; model views; output file on the 1280 x 720 canvas). The list is read unchanged.
The drawer of the command line is Codex with its image tool (`gate/common.py`); the tests bring a painted stand-in.

Step | What happens
---|---
input | every file a job names is on disk with the stated hash, the guide belongs to the stated pack and movement. Otherwise the job is REFUSED and its sheet is not drawn
sheets | consecutive exposures of one actor in one shot go on one pose sheet: six cells for a small figure, two upright cells for a tall one, one wide cell for a figure that fills the frame. All cells of a sheet are cut from the canvas by the same window, so the figure moves in the cells as in the film
key first | the first sheet of an actor in a shot is drawn first; its first accepted cel is the anchor given to every later sheet of that actor in that shot as the look to match. Later sheets are drawn side by side (`--workers`)
cache | the drawer's picture is kept, keyed by prompt and layout version, drawer, anchor, and the guide, pack, movement, source and model-view hashes of the sheet's jobs. A hit draws nothing: the kept picture is cut and checked again by the present rules, so a change to cutting or checking costs no drawing, and a kept picture that no longer passes is drawn again. A change to one actor's guide redraws that actor's sheets only. Only a picture with no failed cel is kept
cut | the returned picture is split, the green keyed out (hard edge), each cell put back on the canvas through the window; then the cel's overall colour is evened to the anchor's (mean and spread of the painted pixels in Lab: tone only, no line or shape is touched)
out | accepted cels at `OUT_DIR/<outputs.file>` (the layer contract of assembly: SHOT/LAYER/LAYER-NNNN.png); failed ones under `OUT_DIR/rejected/`; `cels.json` (state, hashes, key, measures, seconds a job); `worker-report.json` and `.md` (seconds a stage, drawer calls, cache hits, peak memory, cels an hour)

Rule | Checks | Verdicts
---|---|---
WRK-00 | the job's inputs are the files it names | FAIL refused; NEEDS REVIEW for the other jobs of a sheet that was not drawn for it
WRK-01 | one picture of the sheet's shape came back (within 3%) | FAIL, and the sheet is asked for again up to `--tries`
WRK-02 | the cel has paint; the figure is not cut by its cell where the guide's is not | FAIL empty; NEEDS REVIEW cut
WRK-03 | the cel's silhouette is where its guide's is: centre within REG (0.5) head heights and height SIZE (0.72 to 1.4) of the guide's | FAIL beyond REG_FAIL (1.0) or SIZE_FAIL (0.5 to 2.0); NEEDS REVIEW between
WRK-04 | the cel's overall colour is the anchor's; a difference up to TONE (12 Lab units of 255) is evened out and recorded | NEEDS REVIEW over TONE: evened by TONE only, the worker does not repaint a drawing

Limits, stated plainly. These are the worker's own checks on silhouettes: they can refuse a cel and can never approve one. A figure
drawn in the same pose on every cell passes them when the pose changes little (WRK-N7 shows it); that is caught by the per-actor gate
above on independently observed landmarks, which still has no automatic observer. Hands, faces, likeness to the model sheet, contact
between two actors and the order of overlapping limbs are not judged here. Every cel is a DRAFT. Group contact jobs (two actors who
touch) are drawn one actor at a time like any other job; nothing yet draws the pair together. Backgrounds are not jobs of the contract and
are not drawn by the worker. The limits are diagnostic defaults.

First real measurement (26 Dec, shot Q, one actor, 22 cels on 11 sheets of two, Codex's image tool, three sheets at a time): 574 s in
all, 116 s of drawing a sheet on average, nothing else over a second; every cel within 0.11 head heights of its guide; colour between
sheets up to 7.3 Lab units apart before evening. That is 138 cels an hour, one actor layer of one shot. It is one measurement on
one shot, not a rate for the film.

## Entrances that form (gates/continuity.py, rule PRES-03)

- The plan says who forms out of haze and over what time, on the shot they first show in: `enter=[dict(who=..., cause='what the viewer sees', panel='source panel', forms=(from, to))]`.
- The scene gives `seen(figure, t)`, 0 to 1, and the bake writes it to the rig report (`seen`) for every figure in every frame. The blocking preview draws a figure as faint as that number. Every later stage must use the same number.
- PRES-03 FAIL: the plan says `forms` and the figure is stronger than 0.1 on its first frame (`FORM0`) or grows more than 0.06 in one frame (`FORMSTEP`; so it takes 0.7 s or longer). PASS: declared and gradual. NEEDS REVIEW: in view with a cause but no `forms`; the finding says whether the data shows anything.
- The camera gate (cam-4) counts a figure as in the picture only at strength 0.25 or more (`SEEN`); fainter, it is not yet seen.
- PRES-02 is unchanged: an entrance in view is always left for a person to see in grey, whatever PRES-03 says.
