# finish: exposure sheets and layer stacks (track D)

The film is finished at 24 frames a second. The number of new drawings a second changes with the kind of movement, and every
frame is built from separate layers put on top of each other in a fixed order. Two checkers hold a shot to that:

- `exposure.py` (rules `exp-5`) checks an exposure sheet: which drawing is on screen on which frame of every layer.
- `layers.py` (rules `lay-1`) checks a layer stack, composites it, writes the frames, and checks an export afterwards.

Both return findings: `{rule, verdict, shot, frames, expected, observed}`. `verdict` is `PASS`, `FAIL` or `NEEDS REVIEW`.
`frames` is `[first, last]`, both counted. `expected` and `observed` are plain words with the measured numbers.
Missing or uncertain evidence is never a `PASS`. No findings at all is not a pass either.

Nothing here is wired into the studio runner or the release policy yet. No video is encoded and no outside program is run.
Only the standard library, numpy and OpenCV are used. No picture is stored in this repository.

## How to run

From `animation-tools/`:

    python3 finish/exposure.py SHEET.json [PLAN.py] [--records RECORDS.json]   # check a sheet; PLAN.py is a shot plan with SHOTS; RECORDS.json is a parents-1 file of typed records (below), made by finish/parents.py
    python3 finish/parents.py PLAN.py BAKE.json VERSION [SET.json ...]   # print the parents-1 records for a plan and its baked movement (and any design sets that pass their own check)
    python3 finish/exposure.py cadence SHEET.json       # drawings a second and longest hold, layer by layer
    python3 finish/layers.py check STACK.json           # check a layer stack
    python3 finish/layers.py export STACK.json OUT_DIR  # write frame_00000.png ... and export.json
    python3 finish/layers.py verify OUT_DIR/export.json # is the export still what its inputs produce
    python3 regress/m4_finish.py [OUT.json]             # the tests (96), no settings and no network needed

Each command prints every finding that is not a pass, then one verdict line.

Exit code | Meaning
---|---
0 | PASS
1 | FAIL (or nothing was exported)
3 | NEEDS REVIEW: nothing failed, a person has to look
2 | wrong use

From Python:

    import exposure, layers                      # with animation-tools/finish on the path
    exposure.check(sheet_path, shot=None, records=None) -> findings
    exposure.cadence(sheet)                      -> {layer: [one entry per motion span]}
    exposure.verdict(findings)                   -> 'PASS' | 'FAIL' | 'NEEDS REVIEW'
    layers.check(stack_path)                     -> findings
    layers.composite(stack_path, n)              -> numpy uint8 array (height, width, 3), red green blue
    layers.export(stack_path, out_dir)           -> the manifest (also written as out_dir/export.json)
    layers.verify(manifest_path)                 -> findings

## Parent records (`parents-1`)

What EXP-06 compares a sheet's parents with. Made by `finish/parents.py` from the locked shot plan and the files on record, never written to fit a sheet.

    {"format": "parents-1", "records": [
      {"type": "design",   "id": "...", "sha256": "...", "actor": "hero", "version": "2"},
      {"type": "movement", "id": "...", "sha256": "...", "shot": "V", "timeline": [617, 647], "actors": ["hero", "younghoon"], "version": "..."}]}

- `timeline` is `[first, last]` in whole film frames, both counted, from `gates/timeline.ranges` on the plan. A sheet's own `timeline` uses the same numbers, and EXP-02 holds it to the plan shot's stated frame range `f`.
- `parents.movement` gives one record per shot the baked file holds whole: the sha256 of the baked file, the shot, its film frames, the actors in the data and the version stated by whoever registered it. A shot the data holds only part of gets no record.
- `parents.design` gives a record only for a design set that is not a fixture and passes its own check (`design/provenance.py`). No real design set exists yet, so no design record can be made for the sample; the tests use made-up records.

## The exposure sheet (`exposure-1`)

One JSON file for one shot. Drawing files are named by paths relative to the folder the sheet is in.

    {"format": "exposure-1", "shot": "B", "fps": 24, "frames": 24, "timeline": [24, 47],
     "drawings": [
       {"id": "h00", "file": "drawings/h00.png", "sha256": "...", "size": [1920, 1080],
        "parents": {"design":   {"id": "design set id",    "sha256": "..."},
                    "movement": {"id": "movement data id", "sha256": "..."}}}],
     "layers": [
       {"name": "hero", "kind": "character", "actor": "hero",
        "motion":    [{"first": 0, "last": 23, "motion": "walk"}],
        "exposures": [{"drawing": "h00", "first": 0, "last": 1}]}]}

Field | Meaning
---|---
`fps` | must be 24
`frames` | how many frames the shot has; they are numbered 0 to frames - 1
`drawings` | the table of drawings: `id`, `file`, `sha256` of the file, `size` as [width, height] in pixels, and `parents` for character drawings
`layers` | bottom to top. `kind` is `background`, `character`, `effects` or `camera`
`motion` | spans `{first, last, motion}`, both frames counted; a `hold` also carries `reason`
`exposures` | `{drawing, first, last}`: this drawing is held on these frames

A `camera` layer is a layer whose pictures change because the camera moves (a panned or zoomed plate, one picture a frame).

### The cadence table (`CADENCE` in `exposure.py`)

Motion class | What it is for | Fewest drawings a second | Longest hold
---|---|---|---
`dialogue` | quiet dialogue or subtle acting (8 to 12) | 8 | 3 frames
`walk` | walking and ordinary movement (12) | 12 | 2 frames
`run` | running and complex interactions (12 to 24) | 12 | 2 frames
`action` | fast action, impacts and intricate movements (24) | 24 | 1 frame
`camera` | camera motion | 24 | 1 frame
`effects` | continuous effects | 24 | 1 frame
`hold` | a deliberate hold, with a `reason` | none | a person decides
`still` | nothing on this layer is moving | none | none

Which class a layer may use (`ALLOWED`): a background is `still` or `hold`; a character is `dialogue`, `walk`, `run`, `action`
or `hold`; an effects layer is `effects`, `still` or `hold`; a camera layer is `camera`, `still` or `hold`.
More drawings than a class asks for is always fine.

### The rules

Rule | What it checks | Verdicts
---|---|---
EXP-01 well formed | The file is JSON with no name written twice in one block; format `exposure-1`; fps 24; frames a whole number from 1 to 14400; every drawing has an id (used once), a file, a sha256 and a size; every layer has a name (used once), a known kind, motion spans and exposures; every motion class is known and allowed for that kind of layer; every exposure names a drawing in the table | anything wrong is FAIL, and the other rules are not judged
EXP-02 coverage | On every layer every frame from 0 to the last shows exactly one drawing: no gap, no overlap, nothing outside the shot. With a plan shot: the sheet is for that shot and `frames` equals round((end - start) x 24). If the plan shot states a frame range `f=(first, end)`, that range is used in place of the times | a gap, an overlap, an exposure outside the shot, or a length that differs from the plan is FAIL. With no plan shot the length is compared with nothing: NEEDS REVIEW
EXP-03 cadence | Every frame of a layer is in exactly one motion span. Inside a span no drawing is held longer than its class allows. A hold is measured whole: a drawing that stays on across the line between two motion spans is one hold and must fit the limit of both. Frames inside a `hold` or `still` span are not counted | a hold that is too long is FAIL. A frame with no motion class, or with two, is FAIL. A `hold` with a reason is NEEDS REVIEW; a `hold` with no reason is FAIL
EXP-04 genuine drawings | Two exposures next to each other on a layer that name different drawings must be different pictures. Compared by file (sha256) and by the decoded picture as it can be seen (colour under fully transparent pixels does not count) | the same file, or the same picture, under two ids is FAIL. A pair that differs in fewer than 4 pixels, or by no more than 2 of 255 anywhere, is NEEDS REVIEW. A pair that could not be compared is NEEDS REVIEW
EXP-05 files | Every drawing file is named by a path inside the folder of the sheet, exists, is an 8 bit PNG that decodes, has the declared size and the declared sha256 | anything else is FAIL. A drawing in the table that is never exposed is NEEDS REVIEW
EXP-06 origin | Every drawing on a character layer names its parents: `design` (the design set) and `movement` (the movement data), each with an `id` and a `sha256`. In the typed records each must be there with the same sha256 and the right type; the design must be the design of the actor the layer draws (layer `actor`); the movement must be of this sheet's shot, hold that actor, and cover the film frames the drawing is on screen (sheet `timeline` + the exposure's frames) | FAIL: a parent missing from the records, a different sha256, the wrong type, **another actor's design or another shot's movement even though that file is valid and correctly hashed**, frames the movement does not cover, a `timeline` that is not as long as the sheet, records that cannot be read (no version, an id twice). NEEDS REVIEW, never PASS: no `parents`, no records given, records that give only a sha256 (`{id: sha256}`), a sheet with no `timeline`, a character layer with no `actor`

EXP-04 is the rule against faking a cadence by renaming copies: a walk on fours whose drawings are each saved twice under
two ids looks like a walk on twos to EXP-03, and fails EXP-04.

### Settings

Name | Value | Meaning
---|---|---
`FPS` | 24 | the only frame rate accepted
`MAX_FRAMES` | 14400 | the longest shot accepted (ten minutes)
`CADENCE` | the table above | fewest drawings a second and longest hold for each class
`ALLOWED` | see above | which classes a layer of each kind may use
`NEAR_PIXELS` | 4 | two neighbouring drawings that differ in fewer pixels than this go to a person
`NEAR_LEVEL` | 2 | ... and so do two where no channel of any pixel differs by more than this (of 255)

## The layer stack (`layers-1`)

One JSON file for one shot. Files are named by paths relative to the folder the stack is in.

    {"format": "layers-1", "shot": "B", "canvas": [1920, 1080], "colour": "sRGB8", "fps": 24, "frames": 24,
     "files": {"plates/bg.png": "sha256 ..."},
     "layers": [
       {"name": "bg",   "kind": "background", "images": ["plates/bg.png", "... one for every frame"]},
       {"name": "hero", "kind": "character",
        "exposure": {"sheet": "sheet.json", "sha256": "sha256 of the sheet file", "layer": "hero"}}]}

A layer gets its pictures in one of two ways, never both:

- `images`: a list with one file for every frame. Each file has its sha256 in the `files` table.
- `exposure`: a reference to a layer of an exposure sheet. The picture for a frame is the drawing the sheet shows on that
  frame. The stack carries the sha256 of the sheet; the sheet carries the sha256 of every drawing. A drawing's path is read
  relative to the folder of the sheet.

Kinds, in the only order allowed from the bottom: `background`, `background-overlay`, `character`, `effects`, `foreground`.
A character layer may only point at a `character` layer of a sheet, an effects layer only at an `effects` layer, the other
kinds only at a `background` or `camera` layer.

### The rules

Rule | What it checks | Verdicts
---|---|---
LAY-01 well formed | Format `layers-1`; canvas [width, height]; colour `sRGB8`; fps 24; frames from 1 to 14400; layer names used once; known kinds in the allowed order; the bottom layer is the background and there is exactly one background; every layer has `images` (one for every frame, each with a sha256) or `exposure`; a sheet it points to is well formed, is for the same shot with the same number of frames, has the named layer, of a kind that fits, with exactly one drawing on every frame | anything wrong is FAIL, and the other rules are not judged
LAY-02 files | Every picture exists, is an 8 bit PNG that decodes, is exactly the canvas size and has the declared sha256; an exposure sheet is the file whose sha256 the stack names; every picture used above the bottom layer has an alpha channel | anything else is FAIL
LAY-03 no holes | The bottom layer is fully opaque (alpha 255 on every pixel) on every frame | any pixel that is not, or a bottom picture that could not be used, is FAIL
LAY-04 repeatable | Every frame from 0 to the last can be composited, and compositing it twice, each time reading the stack and its files again from disk, gives the same pixels byte for byte | a frame that cannot be composited, or that comes out different, is FAIL
LAY-05 shown | A character or effects layer that points at an exposure sheet is not a fully transparent picture on a frame where the sheet shows a drawing. Every layer puts a visible pixel in the picture on some frame: a pixel that is not fully transparent and not behind a fully opaque pixel of a layer above | an empty picture where the sheet shows a drawing is FAIL. A layer that is never seen in the whole shot is NEEDS REVIEW

### Compositing

`composite(stack_path, n)` puts the layers of frame n on top of each other from the bottom with plain "over" and straight
(not premultiplied) alpha, in whole numbers:

    out = (top x alpha + under x (255 - alpha) + 127) // 255      for red, green and blue, alpha from 0 to 255

It works on the stored sRGB values as they are, with no conversion to linear light and no colour profile. The result is an
opaque picture, `uint8`, shape (height, width, 3), red green blue. A file that is not the one named (its sha256 differs), is
not the canvas size, or has no alpha channel above the bottom layer is refused with an error, never used.

### Export and verify (`export-1`)

`export(stack_path, out_dir)` checks the stack first. A stack that FAILs is not exported. `out_dir` must be new or empty:
nothing is ever written over. The frames are written into a folder beside `out_dir` and moved into place only when every
frame and the manifest are written, so a stopped export leaves nothing half-made in `out_dir`. To undo an export, delete its folder.

The folder then holds `frame_00000.png`, `frame_00001.png`, ... and `export.json`:

Field | Meaning
---|---
`format`, `rules` | `export-1` and the rules version that checked the stack
`shot`, `frames`, `canvas`, `fps`, `colour` | copied from the stack
`check` | the verdict of the stack check at export: `PASS` or `NEEDS REVIEW`
`stack` | `file` (the stack, relative to the export folder) and its `sha256`
`inputs` | every exposure sheet and every picture any frame uses: `file` (relative to the folder of the stack) and `sha256`
`frame_files` | for every frame: `n`, `file`, `sha256` and `bytes` of the PNG, and `pixels`, the sha256 of the frame as raw red green blue bytes

The manifest carries no clock time, so exporting the same stack twice gives the same manifest byte for byte.

`verify(manifest_path)` has one rule:

Rule | What it checks | Verdicts
---|---|---
EXPORT-01 | The folder holds exactly the frames the manifest lists and nothing else beside the manifest; every frame decodes, is the canvas size, and has the listed sha256 and byte count; the stack and every input still have the sha256 they had at export | a missing, extra or changed frame is FAIL. An input or the stack changed or gone since the export (a stale export) is FAIL

### Settings

Name | Value | Meaning
---|---|---
`FPS` | 24 | the only frame rate accepted
`COLOUR` | `sRGB8` | the only colour setting accepted
`KINDS` | see above | the layer kinds, in the only order allowed
`SHEET_KIND` | see above | which kind of sheet layer each kind of stack layer may point at
`MAX_SIDE` | 16384 | the widest or tallest canvas accepted
`KEEP` | 16 | decoded pictures kept in memory at once
`PNG_LEVEL` | 3 | compression of exported frames (lossless; fixed so the same pixels give the same file)
`MANIFEST` | `export.json` | the name of the export manifest (`manifest.json` is the studio runner's own name)

## Choices made where the brief was silent (the stricter one each time)

- Only 8 bit PNG is accepted, told by the first bytes of the file and not by its name. It is lossless and decodes the same everywhere.
- A sheet checked with no plan shot cannot pass EXP-02: its length was compared with nothing.
- `action` means 24 drawings a second. Movement that only needs 12 to 24 is classed `run`.
- A character layer cannot be classed `still`. A character that does not move is a `hold` with a reason, and goes to a person.
- A hold is measured across the line between two motion spans, so cutting a span into short pieces does not hide a long hold.
- Every frame of every layer must be in exactly one motion span.
- Paths must stay inside the folder of the sheet or the stack. An absolute path, or one that climbs out with `..`, fails.
- A name written twice in one JSON block fails (JSON readers usually keep the last one without a word).
- EXP-04 looks at the picture as it can be seen, so copies that differ only under fully transparent pixels are still copies. Near copies go to a person.
- There is exactly one background layer and it is the bottom layer. Every layer has a picture on every frame; a layer with nothing to show uses a fully transparent picture.
- "Never puts a visible pixel in the picture" counts a layer that is always hidden behind opaque layers above, not only one that is transparent.
- A stack that fails its check is not exported, and an export never writes into a folder that holds anything.
- Anything in an export folder that the manifest does not list fails EXPORT-01, whatever it is.
- The commands exit 3, not 0, on NEEDS REVIEW, so a caller that reads only the exit code cannot take it for a pass.

## Out of the picture (`off`, exp-4 and lay-2)

A character who enters or leaves the frame shows no drawing on the frames they are outside it. The sheet says so in two places that must
agree frame for frame: an exposure written `{"drawing": null, "first": a, "last": b}` and a motion span `{"motion": "off", "reason": "..."}`.
EXP-03 fails a frame with no drawing that is not declared off, a frame declared off that shows a drawing, and an off span with no reason.
Only a character or effects layer can be off. The stack composites nothing for that layer on those frames. Whether the actor really is
outside the picture there is not judged by the sheet: `assemble.py` takes it from the guide pack (ASM-02).

## Placement (`place`, lay-3)

A character or effects layer of a stack may carry `"place"`: one entry a frame, `null` or `[scale, x, y]`. The picture for that frame is
drawn at `x' = scale * x + x`, `y' = scale * y + y`. It is how the camera moves a held drawing: a drawing on twos under a trucking camera
stays put in the world on its second frame. A placement is not a drawing. The sheet still counts only the drawings (EXP-03), and the
placement is part of the stack file, so changing it makes an export stale.

## Draft designs

`parents.draft_design(view_manifest, actor, out)` makes a design record for a candidate nobody has approved. It reads every picture the
manifest names and refuses if one is missing or its sha256 differs. The record carries `"draft": true`: EXP-06 checks the binding as for
any design, and its verdict is then NEEDS REVIEW at best, never PASS.

## The guide pack (`guides.py`, format `guides-1`)

    python3 finish/guides.py PLAN.py BAKE.json VERSION OUT_DIR SHOT[,SHOT...] [--blender PATH]

For every film frame of each shot, at 1280 x 720 through the shot's camera: the whole grey frame, the set alone, everyone on white, and
each actor alone; plus one wide picture of the set per shot (`bg-guide.jpg`). `guides.json` holds the sha256 and version of the movement
file (and a copy of it, `movement.json`), the movement record of each shot, and per frame the camera, who is in the picture, every joint in pixels with its depth, the order
from the back, limbs in front of another actor, the window of the wide set picture that frame sees, and the sha256 of every picture.
File names are film frame numbers. The pictures are made by Blender (`grey3d/render.py`, needs Blender installed); the numbers are made
by this script from the same file. Rule GDE-01 compares the two: every joint inside the canvas must lie within 14 pixels of that actor's
figure in their own picture. A pack is never written over. A guide is a diagnostic, never a drawing.

## Assembly (`assemble.py`, rules `asm-5`)

    python3 finish/assemble.py PLAN.py BAKE.json VERSION GUIDES_DIR DRAWINGS_DIR DESIGNS.json OUT_DIR SHOT[,SHOT...] [--diagnostic] [--flat-bg] [--earlier PACK[,PACK]]

Drawings follow the pack's contract: `SHOT/LAYER/LAYER-NNNN.png` (1280 x 720 RGBA, NNNN the film frame the drawing is first shown on),
LAYER an actor, `ACTOR-injury`, `ACTOR-over` (a limb in front of another actor) or `fx`; and `SHOT/bg/bg.png`, one plate over the wide guide.
For each shot it writes `sheet.json`, `stack.json`, the copied drawings and `frames/` (the export); for all shots `film/draft.mp4`,
`film/contact-sheet.jpg`, `records.json`, `report.json` and `report.md`. Nothing is set by hand:

- which frames a layer is on: from the guides (the actor's own picture shows a figure);
- the motion class: from the speed of the baked joints (settings below); a stretch of 4 frames or more with one unchanged pose is a `hold` whose reason states the measured speed, and goes to a person;
- where a held drawing sits when the camera has moved: from the two cameras, for the actor's hips (`place`);
- the movement records: made here from the plan and the movement file, never read from the pack or a sheet.

Rule | What it checks | Verdicts
---|---|---
ASM-01 pinned | The pack was made from this movement file and plan, for these film frames, and its pictures are unchanged. A movement file that has changed only in OTHER shots still stands for this one: the frames of the shot are hashed on their own (`frames_sha256` in the movement record, `parents.frames_sha`), and the report says the file changed elsewhere. A pack that does not state that hash is believed only through its own `movement.json`, and only if that copy has the sha256 the pack states | anything else is FAIL and the shot is not assembled
ASM-02 presence | Every layer has a drawing from the first frame the guides show it; every folder is a layer of the shot | a missing drawing or an unknown folder is FAIL. A file not named `LAYER-NNNN.png` inside the shot is NEEDS REVIEW
ASM-03 order | Two actors whose pictures overlap keep one order from the back through the shot | a swap is NEEDS REVIEW (one stack order per shot)
ASM-05 background | A painted plate was given | without one the grey set stands in: NEEDS REVIEW
ASM-01 (asm-4) | Against a changed movement file, a pack stands for an untouched shot only through its own `movement.json`, and only when that copy has the sha256 the pack states. A frames hash written in the pack is a claim and is not believed alone | copy missing or not that file: FAIL
ASM-08 lineage | A limb-in-front layer (`ACTOR-over`) stands on both the actor and the actor it lies on. Every layer was drawn over this guide pack, or over an earlier pack given with `--earlier` in which that layer's own actors and the shot's camera are the same joints on every frame (a layer folder says which pack in `drawn-over.json`: `{"guides_sha256": ...}`) | a layer whose actor has changed is STALE: FAIL, and only that layer falls. A pack not given: FAIL. Body and camera the same but the hair guide moved (what the actor did before the shot changed): NEEDS REVIEW with the distance in pixels (asm-5) A hair guide with a different number of points than the pack the layer was drawn over (missing, cut short, added to) is another guide: the layer is STALE. The half-pixel allowance applies only between the same points.
ASM-09 props | `SHOT/props/props-NNNN.png` with `props.json` (`{"entities": [stone ids]}`) draws loose things of the movement file. Each named thing the camera sees has paint within its on-screen size plus `PROP_NEAR`; no paint sits away from all of them; a picture is held only while camera and things are still | an unknown id or a held picture under a moving camera is FAIL; a thing without paint, paint without a thing, or no `entities` is NEEDS REVIEW
ASM-10 alive | With `STATES` in the plan (`gates/world_actors.py`): a conscious actor in the picture is not one held drawing for more than `ALIVE_HOLD` (24) frames | FAIL. An unconscious actor may be held. A hold where the plan gives no state: NEEDS REVIEW
VID-01 video | The video has exactly the exported frames; each decoded frame differs from its exported frame by at most `MAX_VIDEO_ERR` on average and is nearer to it than to the frame before or after | anything else is FAIL

### Two people drawn as one (a contact group)

Where two bodies hold each other, two separately made drawings do not meet at the hands. A folder named `ACTOR+ACTOR` (for example
`hero+younghoon`) is one drawing of both. It is one layer of the stack, placed where its front-most member stands; its drawings name one
design record per member (`parents.designs`) and the movement record must hold every member (EXP-06). A member also drawn alone in the
same shot is a FAIL. The limb-in-front layer is not asked for between members of one group. It counts as one drawing, not two.

### Loose things (the props layer)

`SHOT/props/` is a typed layer of things the movement file moves (the stones), drawn per frame through the shot's camera. It sits directly
above the background. It is checked against where the camera sees each named thing (ASM-09), so it cannot be arbitrary scatter.

### Every frame, to look at

`film/every-frame/frames-AAAAA-BBBBB.jpg`: every frame decoded from the finished video, 8 across, each with its shot, film frame and time.
`film/contact-sheet.jpg` stays as the short overview.

### The painted background (backdrop.py, bkd-2)

Two plates may be given in place of one: `bg/far.png` (walls, buildings, sky) and `bg/ground.png` (RGBA, the ground). Each pixel takes the
ground plate where the camera's ray lands on the ground and the far plate elsewhere.


`SHOT/bg/bg.png` is one plate painted over the pack's `bg-guide.jpg`: the set from one fixed wide camera. A frame's camera stands somewhere else,
so the plate is laid on the set the movement file states (the ground at height 0, each wall and building as a box, the sky at no distance) and
looked at again from the frame's camera. Near ground slides more than the far wall, by what the camera move makes it. Every pixel is plate paint.

| Rule | Expected | Otherwise |
|---|---|---|
| ASM-06 depth | A ground anchor under the actors and an anchor on the first wall or building the guide camera looks at are shown within 1.5 pixels of where the frame's own camera sees them (`cam.project`, the rule the joints use), early and late in the shot | FAIL. With `--flat-bg` (one crop for everything: a draft fallback) the shot FAILS when the ground would slide 1.5 pixels or more under the actors over the shot |
| ASM-07 paint | The plate has paint for all but 0.5% of every frame, and paint of its own within `SUPPORT_R` (14 px) of every ankle in the picture | more than 0.5% missing: NEEDS REVIEW with the share hidden from the guide camera and the share outside the plate; the nearest paint is used there. Missing under a foot: FAIL, naming the actor and frame |

A rolled guide camera is read as rolled (bkd-2; before, `to_guide` ignored its roll, 23.8 px off at 15 degrees).

Limits, stated: only what the movement file lists has depth. A thing painted on the plate that the set does not hold (rubble, a cart) is treated
as paint on whatever is behind it and leans when the camera moves; it belongs on a layer of its own. The set is part of a shot's frame hash, so a
pack made for one set is refused against another.

| Setting | Value | Meaning |
|---|---|---|
| `BG_SS` | 2 | the background is projected at twice the canvas and reduced |
| `ANCHOR_MAX` | 1.5 px | how near the anchors must be shown |
| `SLIDE_MAX` | 1.5 px | the slide at which a flat crop is refused |
| `NO_PAINT_MAX` | 0.5% | share of a frame without paint before a person must look |

Every rule of the sheet (EXP), the stack (LAY) and the export (EXPORT-01) runs too. A shot with any FAIL is not exported, and then no video is made.
`--diagnostic` exports it all the same, so the fault can be looked at: every frame of the failed shot carries a red BLOCKED bar, the video is
`film/blocked-diagnostic.mp4`, and the verdict stays FAIL. It is never a result.
With draft designs, or fixture drawings, every frame carries a `DRAFT not approved` mark with the shot and film frame, and the verdict cannot be PASS.

Setting | Value | Meaning
---|---|---
`STILL` | 0.05 m/s | below this for every joint, the actor is not moving on that frame
`HIP_RUN`, `HIP_WALK`, `JOINT_WALK` | 2.2, 0.4, 1.0 m/s | hips at a run; hips at a walk; fastest joint that still counts as walking pace acting. Diagnostic defaults
`MAX_VIDEO_ERR` | 2.5 of 255 | largest mean difference between an exported frame and the same frame decoded from the video
`ORDER_MIN` | 1.0 of 255 | neighbouring frames more alike than this are not judged for order
`CRF` | 12 | H.264 quality of the review video
`ALIVE_HOLD` | 24 frames | longest one drawing of a conscious actor is held (ASM-10)
`PROP_NEAR`, `PROP_FOUND` | 10 px, 0.8 | how near paint must be to a loose thing, and the share of sightings that must have paint

`fixture_art.py GUIDES_DIR OUT_DIR` writes made-up drawings in code for the synthetic control. `regress/m5_assemble.py` (31 tests) runs the
whole chain on a made-up scene with a stand-in painter, so it needs ffmpeg and no Blender.

## What this does not do

- EXP-06 compares the parents a drawing names with typed records: right file, right type, the layer's actor, this shot,
  these film frames. It does not open the parent files themselves. The version in a record is a string stated by whoever
  registers the file; it is not yet read from the runner's store, and a drawing is not yet tied to the pose inside the
  movement data it was drawn over. The runner does not make or supply the records yet: until it does, a sheet checked by
  hand needs `--records` with a file from `finish/parents.py`. No real design set exists, so no real design record can.
- The cadence classes are taken from the sheet as written. Whether a span really is a walk and not a run is not measured.
- `verify` trusts the manifest it is given. Binding a manifest to the studio record is the runner's job.
- A shot's frame count here is round((end - start) x 24), as asked. The timeline gate gives some shots one frame more or
  fewer (it rounds the film as a whole). A plan shot that states `f=(first, end)` is held to that range.
- Exported PNG bytes depend on the version of the PNG writer. `pixels` in the manifest is the hash to compare across machines.
