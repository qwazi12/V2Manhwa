# Design sets: binding measurements and approval to pictures

`design/provenance.py`, rules `dsn-1`. Matches the code at the commit it sits in; if it drifts, that is a defect.

A model sheet (`gates/rigcontract.py`, format `model-sheet-1`) is a list of numbers. On their own, numbers can be typed by anyone. This checker ties them to picture files: which files, with which SHA-256, taken from which region of which source panel; whether the turnaround views agree with each other when measured from their pixels; whether the sheet's bone lengths follow from the landmarks marked on those views; and whether an approval still covers exactly what it was given for.

It reads files. It draws nothing, changes nothing and invents no number. No picture is stored in this repository: a design set file sits next to its pictures, wherever the project keeps them.

## The design set file (`design-set-1`)
One JSON file for one character or one prop.

Field | Meaning
---|---
`format` | `design-set-1`
`id`, `version` | a short plain id and a whole number from 1
`subject` | the one fixed id of the character or prop, the same id the plan, the rig and the model sheet use
`kind` | `character` or `prop`
`level` | 1 main, 2 side, 3 background. Recorded only: rules `dsn-1` ask the same of every level
`fixture` | must be stated. `true` = made up, for tests and grey work. Always a draft; it can never pass as the design
`scale` | a character only: metres per figure height (top of the head to the sole), that is, the standing height
`attaches` | a prop set only: `{"subject": id, "joint": name}`, what the prop is held or worn on
`assets` | the pictures, below
`approval` | optional, below
`note` | optional free text

Each asset:

Field | Meaning
---|---
`id` | short plain id, used once
`role` | `turnaround-front`, `turnaround-side`, `turnaround-back`, `turnaround-threequarter`, `expression:NAME`, `prop:NAME`
`file` | path of the picture, relative to the set file, inside its folder. One picture, one asset
`sha256`, `size` | SHA-256 of the file and `[width, height]` in pixels
`sources` | list of `{"panel": panel id, "sha256": of the panel file, "region": [x, y, w, h]}`, the region in panel pixels
`inferred`, `reason` | `true` and why, when the source does not show this (in place of `sources`, or beside them when only part is confirmed)
`landmarks` | a character's turnaround views only, below
`attaches` | a prop asset only: `{"subject": id, "joint": name}`. In a character's set the subject must be that character

Landmarks are pixel rows counted from the top of the picture: `head_top`, `chin`, `shoulder`, `hip`, `knee`, `sole`, and optionally `ankle`, in that order down the body. `head_top` is the highest row the figure is drawn in and `sole` the lowest. The front view may also carry arm points as `[x, y]`: `Lshoulder`, `Lelbow`, `Lwrist` and the R side (all three of a side together).

A turnaround picture shows one figure alone on a plain background. Every mark that is not background counts as the figure, so a label, a ground line or a second figure in the same file makes the view measure wrong, and the checker will say so.

Approval: `{"assets": [{"asset": id, "sha256": "..."}], "set_sha256": "...", "by": "role", "at": "time, UTC"}`. `assets` lists every asset that was approved with its SHA-256. `set_sha256` is the digest of the set's own data without the approval block; get it with `python3 design/provenance.py SET.json --digest`. Change a picture, a landmark, the scale or a source afterwards and the approval is void.

## One new field in model sheet data
`"parents": [{"asset": id, "sha256": "..."}]` names the turnaround views of the design set the sheet's numbers were taken from. The existing sheet check and `rigcontract.py extract` read a sheet with this field unchanged.

## The rules
Every rule reports at least one finding. A finding is `{rule, verdict, shot, frames, expected, observed}`: `shot` is the asset id or `all`, `frames` is `[0, 0]`, and `observed` gives the measured numbers. Evidence that is missing or uncertain is never PASS.

Rule | What it checks | Verdicts
---|---|---
DSN-01 | The set file is well formed: every required field, known roles, no asset id used twice, no field it does not know (a misspelt field is refused, not ignored), file paths inside the set's folder, landmarks in order and inside the picture | Malformed: FAIL, and the other rules are not run (each says NEEDS REVIEW, not checked)
DSN-02 | Every asset file is there, can be read as a picture, has the declared size, and has the declared SHA-256 | Any miss: FAIL
DSN-03 | Every asset cites at least one source panel region, or says it is inferred and why. With a panels folder: the panel file with that id has the cited SHA-256 and the region lies inside it | No source and not inferred, inferred with no reason, wrong panel file, region outside the panel, one panel id cited with two SHA-256 values: FAIL. Inferred: NEEDS REVIEW. No panels folder, or the panel is not in it: NEEDS REVIEW
DSN-04 | A character has all four turnaround views, each once, and a neutral expression; every prop asset says what it attaches to. A prop set has at least one view and says what it attaches to | Incomplete: FAIL
DSN-05 | The turnaround views agree, measured from the pixels: one canvas size; the figure's height (the box of all pixels that differ from the corner colour) the same across views; one ground line; declared `head_top` and `sole` on the highest and lowest drawn rows; every landmark at the same part of figure height in every view; arm points on the drawn figure and level with the shoulder landmark | Disagreement: FAIL. A view that cannot be measured (unreadable, corners not one colour, almost nothing drawn, figure touching the top or bottom edge), or fewer than two views: NEEDS REVIEW
DSN-06 | Each model sheet given is usable sheet data for this subject, agrees with the set on being a fixture or not, and names turnaround views of this set as `parents` with the SHA-256 of the files on disk. Its lengths follow from the pictures: metres per pixel is `scale` divided by the figure height measured from the pixels of the parent view; thigh = hip to knee; shin = knee to ankle, or knee to sole when no ankle is stated; upper arm = shoulder point to elbow point; forearm = elbow point to wrist point. Declared and derived must agree within the sheet's own `tol`, in every parent view | No parents, a wrong hash, a parent that is not a turnaround view of this set, a sheet for another subject, more than one sheet, a length that does not follow: FAIL. A bone no landmark gives (arms with no arm points), a parent that cannot be measured, no sheet given, any prop: NEEDS REVIEW
DSN-07 | The approval covers every asset file by SHA-256 and the set data by digest | An asset changed, added or removed after approval, or set data changed: FAIL (the approval is void). No approval: NEEDS REVIEW. A fixture: NEEDS REVIEW whatever else

The verdict for the whole set is FAIL if any finding is FAIL, PASS only if every finding is PASS, otherwise NEEDS REVIEW.

A PASS on DSN-07 says the approval block covers what is there. It does not say who gave it: that is the owner's signature in the studio (`studio/signer.py`), which this checker does not read.

## Settings and defaults
Setting | Value | Where
---|---|---
Rule version | `dsn-1` | `RULES`
Tolerance between views | 0.02 of figure height (2 percent); at least 1 pixel for `head_top` and `sole` | `TOL`; `--tol`, or `tol=` to `check`
Largest tolerance a caller may ask for | 0.05 | `TOL_MAX`. A set file cannot set its own tolerance
Background | the colour of the four corners; they must agree within 16 of 255 | `BG_TOL`
Figure | every pixel with any channel more than 16 of 255 from the background | `BG_TOL`
Arm point on the figure | a figure pixel within 2 pixels | `NEAR`
Smallest figure that is measured | more than 16 rows tall | `MIN_ROWS`
Pixel kinds measured | 8 or 16 bit whole numbers, grey, colour, or colour with transparency | `measure`
Tolerance between sheet and pictures | the sheet's own `tol` (default 0.03, at most 0.10: `gates/rigcontract.py`) | the sheet
Joints a prop may attach to | the joints the rig bakes: both ends of every bone of the trusted skeletons, and `hip`, `neck`, `head` | `JOINTS`
Panel files | any file in the panels folder or below it whose name without its ending is the panel id; the SHA-256 decides which one | `--panels`

## How to run
From `animation-tools/`:

    python3 design/provenance.py SET.json [--sheet SHEET.json ...] [--panels DIR] [--tol 0.02]
    python3 design/provenance.py SET.json --digest

It prints one line for every finding that is not PASS, then one line with the verdict and the counts.

Exit code | Meaning
---|---
0 | PASS
1 | FAIL
3 | NEEDS REVIEW (nothing failed, but a person must look; not a pass)
2 | wrong use, or a file that cannot be read for `--digest`

In code: `provenance.check(set_path, sheets=(), panels_dir=None, tol=0.02, bg_tol=16)` returns the list of findings, PASS lines included; `provenance.verdict(findings)` gives the one verdict; `provenance.digest(set_data)` gives the digest an approval names.

Tests, no settings and no network:

    python3 regress/m3_design.py [OUT.json]

Each rule has a test where a good made-up set passes it and negative controls where one exact fault is planted. The suite draws two mannequins of plain shapes into a temporary folder when it runs and removes the folder at the end.

## Fixtures
A set marked `"fixture": true` is made up. Its pictures and numbers are nobody's design. It can be measured and checked like any other set, so the tools can be developed in grey, but DSN-07 holds it at NEEDS REVIEW for good, and a model sheet that is not a fixture cannot be bound to it (nor the other way round). No real character has a design set. Proportions for a real character are never invented here: they come from pictures with cited panels, and from the owner's approval.

## What it does not judge
- Whether a drawing resembles the panel region it cites. It checks that the citation points at a real region of the real file.
- Whether the height in metres (`scale`) is right. No picture shows it; it is a design decision the approval covers.
- Where the chin, shoulder, hip and knee really are in the drawing. It checks that the declared landmarks agree between views and that `head_top` and `sole` sit on the drawn figure; a person confirms the rest when approving.
- Expressions and prop pictures beyond their file, hash, source and attachment: their drawing is not compared with the turnaround views.
- A prop's size against the character it belongs to (DSN-06 says NEEDS REVIEW for every prop).
- The other parts of `design/CONTRACT.md`: head turns, hands and grips, costume parts and states, colour chips. Rules `dsn-1` cover the views, a neutral expression, sources, measurements and approval only.
