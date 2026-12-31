# Rule coverage

**None of these gates ran while the sample was being made.** The status says what this audit found when each rule was applied afterwards, without changing a limit. FOLLOWED AND VERIFIED therefore means "the finished movement happens to satisfy it", not "the gate was used". NOT VERIFIED means the gate passed on stand-in values, which is not evidence.

NOT RUN: 69 · BYPASSED: 29 · NOT APPLICABLE: 20 · NOT VERIFIED: 12 · FAILED: 11 · FOLLOWED AND VERIFIED: 10 · PARTIALLY FOLLOWED: 8 · total 159

CHK, REL, SIG and REG numbers are test cases of the studio itself, not rules for a film; those suites were re-run on the original code and pass.

| Source file | Rule | Purpose | Status | Evidence |
|---|---|---|---|---|
| `gates/movement.py` | BLK-05 | (feet stay). | FAILED | P left foot slides up to 6.8 cm a frame (f51-60); H f102. Catches 2 of 6 slides: the slow ones stay under its per-frame limit |
| `gates/movement.py` | MOV-00 | every figure in every frame is whole: finite joints, and a complete, finite rig report (diag) | PARTIALLY FOLLOWED | as delivered FAIL: no rig report exists. PASS only with the audit stand-in |
| `gates/movement.py` | MOV-01 | nothing goes through the floor | PARTIALLY FOLLOWED | gate says FAIL, but every finding is P hanging below the broken edge, where there is no floor; the gate only knows a flat ground. Not proof of a fault |
| `gates/movement.py` | MOV-02 | no joint moves faster than a body can: hip 9.5, head 11, hands and feet 17 m/s. | FOLLOWED AND VERIFIED | all 4 records pass in the audit run at 24, 48 and 60 fps |
| `gates/movement.py` | MOV-03 | the rig REPORTS it reached what it was asked to reach: legs always, settled arms | FAILED | P leg target out of reach, 24 fps frames 125-127, 152-178; the after-the-fact rig report is minimal |
| `gates/movement.py` | MOV-04 | the head turns no more than 80 degrees from the chest, MEASURED from the baked joints | NOT VERIFIED | the gate says PASS, but the head direction comes from a flat side view |
| `gates/movement.py` | MOV-05 | two heads, or two bodies, are never in the same place | NOT VERIFIED | the gate says PASS, but depth is the converter's stand-in |
| `gates/movement.py` | MOV-06 | who is in the picture in each shot (reported, never a fault here; the camera gate judges framing) | NOT VERIFIED | the gate says PASS, but visibility was set to 1 by the converter |
| `gates/movement.py` | MOV-08 | no limb changes length: every upper arm, forearm, thigh and shin, measured from the baked | FOLLOWED AND VERIFIED | all 4 records pass in the audit run at 24, 48 and 60 fps |
| `gates/movement.py` | MOV-09 | every limb measures the rest length declared for that character in a rig contract taken from | NOT RUN | no rig contract was made for the sample |
| `gates/movement.py` | MOV-10 | no knee or elbow changes the side it bends to from one frame to the next. Measured in the body's | PARTIALLY FOLLOWED | PASS, but P turns 180 degrees in one frame at 2.80 s and the rule measures knees in the body frame, which turns with the body. TURN-01 catches it |
| `gates/movement.py` | MOV-11 | no knee or elbow opens or closes faster than a body can, or snaps back within two frames. | PARTIALLY FOLLOWED | 24 fps passes; 48/60 fps need a person: knee and elbow snaps of over 1,500 degrees a second |
| `gates/movement.py` | MOV-12 | the rig chose the bend side itself in this frame (rig report: pole), because the plan gave none | NOT VERIFIED | the gate says PASS, but the bend-side report was set to 0 by the converter |
| `gates/movement.py` | MOV-13 | every arm and leg of every figure can be measured in every frame. A limb that cannot be measured is | NOT VERIFIED | the gate says PASS, but both sides share one shoulder and one hip point |
| `gates/blocking.py` | BLK-01 | braking distance against d=v^2/(2a) | FAILED | H stops from the lunge in 0.29 m over 4 frames (24 fps f103-107) |
| `gates/blocking.py` | BLK-02 | no instant stop or start | FAILED | H changes 1.7 m/s in one frame (f101-105) |
| `gates/blocking.py` | BLK-03 | no body passes through another | NOT VERIFIED | the gate says PASS, but depth is the converter's stand-in |
| `gates/blocking.py` | BLK-04 | no position jump | FOLLOWED AND VERIFIED | all 54 records pass in the audit run at 24, 48 and 60 fps |
| `gates/blocking.py` | BLK-05 | planted feet do not slide | FAILED | P left foot slides up to 6.8 cm a frame (f51-60); H f102. Catches 2 of 6 slides: the slow ones stay under its per-frame limit |
| `gates/blocking.py` | BLK-06 | balance: hips stay over the support unless moving, falling or held | NOT VERIFIED | the gate says PASS, but the gate assumes floor everywhere, also past the broken edge |
| `gates/blocking.py` | BLK-07 | the acceleration at path keys is reported and possible | NOT RUN | move.py writes no path report |
| `gates/blocking.py` | BLK-08 | no arm or leg passes through another person's trunk or head (BLK-03 looks at the two trunks only) | NOT VERIFIED | the gate says PASS, but depth is the converter's stand-in |
| `gates/blocking.py` | FRC-04 | a body off the ground falls like one. Outside forces and skids must be authored in the plan (see check): a wor | FAILED | P off the ground 8 frames (f32-39) falling at 1.8 m/s2: a footfall is missing from the plan |
| `gates/interaction_check.py` | INT-01 | the one who arrives slows before the touch, and the reach is on screen | NOT VERIFIED | the gate says PASS, but the reach is judged on stand-in depth and camera |
| `gates/interaction_check.py` | INT-02 | the hand reaches what it holds and stays on it | NOT VERIFIED | the gate says PASS, but judged on one shared contact point with all depths at 0, not on hand surfaces |
| `gates/interaction_check.py` | INT-03 | load transfer: the held body moves into the support and the supporter gives | FAILED | second grip: held body moves 1 cm, supporter dips 0.6 cm; no load is taken |
| `gates/interaction_check.py` | INT-04 | after the touch both keep a foot or knee on the ground | NOT VERIFIED | the gate says PASS, but the gate assumes floor everywhere |
| `gates/interaction_check.py` | INT-05 | nobody runs past the person they help, nobody jumps | FOLLOWED AND VERIFIED | all 6 records pass in the audit run at 24, 48 and 60 fps |
| `gates/timeline.py` | TL-01 | frame counts   the movement data holds exactly the frames the plan asks for, in total and shot by shot | FOLLOWED AND VERIFIED | all 3 records pass in the audit run at 24, 48 and 60 fps |
| `gates/timeline.py` | TL-02 | timestamps     frame n is at T0 + n/fps, none missing, none repeated | FOLLOWED AND VERIFIED | all 3 records pass in the audit run at 24, 48 and 60 fps |
| `gates/timeline.py` | TL-03 | plan           shots follow each other with no gap or overlap; a stated frame range `f` agrees with the times | FOLLOWED AND VERIFIED | all 3 records pass in the audit run at 24, 48 and 60 fps |
| `gates/timeline.py` | TL-04 | delivered file the encoded video has exactly the planned number of frames, evenly spaced (decoded packet times | PARTIALLY FOLLOWED | run on the three files: frame counts pass at all rates, even spacing passes at 24. It fails 48 and 60 only because the rule is fixed at 24 fps |
| `gates/timeline.py` | TL-05 | row plans      a plan written in seconds per shot gives whole frames for every shot | NOT RUN | not evaluated here |
| `gates/timeline.py` | TL-06 | no drift       whole-frame lengths come from cumulative rounding: each within one frame of the authored length | NOT RUN | not evaluated here |
| `gates/continuity.py` | CON-01 | holds last         once a hand is on what it holds (declared by meet= or contact=, or carried in from the shot | NOT VERIFIED | the gate says PASS, but judged with all depths at 0, not on hand surfaces |
| `gates/continuity.py` | CON-02 | let go, not jump   a declared release is seen: the hand comes away at no more than 0.15 m per frame, and a rel | FOLLOWED AND VERIFIED | all 6 records pass in the audit run at 24, 48 and 60 fps |
| `gates/continuity.py` | CUT-01 | position           across a cut everyone is where their own movement would put them (step across the cut no la | FOLLOWED AND VERIFIED | all 24 records pass in the audit run at 24, 48 and 60 fps |
| `gates/continuity.py` | CUT-02 | cast               the people in the world are the same before and after a cut, unless the plan says who enter | NOT RUN | no record produced for this sample |
| `gates/continuity.py` | CUT-03 | holds carry        a hold that exists on the last frame of a shot exists on the first frame of the next, unles | NOT RUN | no record produced for this sample |
| `gates/continuity.py` | PRES-01 | required people   everyone the shot names (focus, extra, on, meet, contact) is in the data for the whole shot; | NOT RUN | no record produced for this sample |
| `gates/continuity.py` | PRES-02 | seen to happen    someone who appears or vanishes inside a shot while in the camera's view needs a visible cau | NOT RUN | no record produced for this sample |
| `gates/continuity.py` | PRES-03 | shown to happen   the data shows the cause, not only the plan's words. The rig reports how much of each figure | NOT RUN | no record produced for this sample |
| `gates/composition.py` | CMP-00 | record | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/composition.py` | CMP-01 | plan | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/composition.py` | CMP-02 | measured   the size the record states is what the camera shows: the subject's head as a share of the picture's | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/composition.py` | CMP-03 | facing | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/composition.py` | CMP-04 | place | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/composition.py` | CMP-05 | whole      where the record states a full shot, the subject is in the picture from head to foot. Cut on more t | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/composition.py` | CMP-06 | view       the subject is seen from the side the record says: frontal, three-quarter, profile or from behind,  | NOT APPLICABLE | original story, no source panel to compare with |
| `gates/world_actors.py` | WLD-01 | state         every actor in the movement file has a complete state for every frame they exist; nobody the pla | FAILED | no actor has a stated purpose, condition or attention: never written |
| `gates/world_actors.py` | WLD-02 | stillness     a conscious actor who barely moves for long has a stated reason, is breathing, and looks where t | NOT RUN | needs the actor states that were never written |
| `gates/world_actors.py` | WLD-03 | answers       a conscious actor within reach of an event answers it (turns to it, moves, or changes speed or c | NOT RUN | needs the actor states that were never written |
| `gates/world_actors.py` | WLD-04 | continuity    nobody jumps, vanishes or appears between two frames, on screen or off; coming and going is stat | NOT RUN | needs the actor states that were never written |
| `gates/world_actors.py` | WLD-05 | body          the body is in the posture the state says, and does nothing the state says it cannot | NOT RUN | needs the actor states that were never written |
| `gates/world_actors.py` | WLD-06 | nobody twice  two actors do not move as copies of each other | NOT RUN | needs the actor states that were never written |
| `gates/world_actors.py` | WLD-07 | where from    states that come from our own choice and not from the source are listed for a person | NOT RUN | needs the actor states that were never written |
| `world/air.py` | AIR-00 | tracks     the tracks are whole: the time range is stated by the caller, every entity has a track and every tr | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-01 | record | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-02 | answers    in an air event an exposed thing that can move does move, or its record says why not | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-03 | direction  it moves the way the air goes there (within DIR_MAX), not a way of its own | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-04 | still      a rigid thing does not move at all, in any direction, on any frame; a sheltered thing moves much le | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-05 | attached   a root or stem stays on its anchor in every frame and a strand keeps its length | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-06 | timing     nothing moves before the air does; lighter, looser things answer sooner; when the air stops, attach | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-07 | calm       with no air moving, nothing moves | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `world/air.py` | AIR-08 | unbroken   no thing jumps between two frames, and grains are never recreated: lifted = in the air + settled, a | NOT RUN | leaves, hair and cloth are hand-made curves in dress.py; no AIR track was written. Visible faults: hair lifts at 8.1-8.5 s and is level at 9.0 s though the wind has died |
| `design/provenance.py` | DSN-01 | the set file is well formed | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `design/provenance.py` | DSN-02 | every asset file exists, is a picture, has its declared size and SHA-256 | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `design/provenance.py` | DSN-03 | every asset cites a source panel region, or says it is inferred and why | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `design/provenance.py` | DSN-04 | the set is complete (four views and a neutral expression; a prop: a view and what it attaches to) | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `design/provenance.py` | DSN-05 | the turnaround views agree with each other, measured from the pixels | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `design/provenance.py` | DSN-06 | the model sheet names these views as parents and its bone lengths follow from their landmarks | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `design/provenance.py` | DSN-07 | the approval covers exactly these files and this data | BYPASSED | the drawings were made from DRAFT sheets with no approval and no design set |
| `finish/exposure.py` | EXP-01 | well formed       the sheet can be read, runs at 24 frames a second, uses known layer kinds and motion classes | NOT RUN | no exposure sheet; the contract also only allows 24 fps |
| `finish/exposure.py` | EXP-02 | coverage          every frame of every layer shows exactly one drawing, and the shot is as long as the plan sa | NOT RUN | no exposure sheet; the contract also only allows 24 fps |
| `finish/exposure.py` | EXP-03 | cadence           inside every motion span no drawing is held longer than its class allows; a hold is declared | NOT RUN | no exposure sheet; the contract also only allows 24 fps |
| `finish/exposure.py` | EXP-04 | genuine drawings  two neighbouring exposures with different ids are different pictures, not one picture under  | NOT RUN | no exposure sheet; the contract also only allows 24 fps |
| `finish/exposure.py` | EXP-05 | files             every drawing file is there, is a PNG that decodes, has the declared size and the declared s | NOT RUN | no exposure sheet; the contract also only allows 24 fps |
| `finish/exposure.py` | EXP-06 | origin            every drawing on a character layer names the design set and the movement data it was drawn f | NOT RUN | no exposure sheet; the contract also only allows 24 fps |
| `finish/layers.py` | EXPORT-01 | export      the export folder holds exactly the frames its manifest lists, unchanged, and no input has changed | NOT RUN | no export manifest |
| `finish/layers.py` | LAY-01 | well formed    the stack can be read, 24 frames a second, sRGB8, layers bottom to top in the allowed order of  | NOT RUN | Bloodshot draws straight from a text scene; no layer stack was exported |
| `finish/layers.py` | LAY-02 | files          every file is there, is a PNG that decodes, is exactly the canvas size and has the declared sha | NOT RUN | Bloodshot draws straight from a text scene; no layer stack was exported |
| `finish/layers.py` | LAY-03 | no holes       the bottom layer is fully opaque on every frame, so nothing can show through the finished pictu | NOT RUN | Bloodshot draws straight from a text scene; no layer stack was exported |
| `finish/layers.py` | LAY-04 | repeatable     every frame can be composited, and compositing it twice gives the same pixels byte for byte | NOT RUN | Bloodshot draws straight from a text scene; no layer stack was exported |
| `finish/layers.py` | LAY-05 | shown          a character or effects layer is not fully transparent where its exposure sheet shows a drawing; | NOT RUN | Bloodshot draws straight from a text scene; no layer stack was exported |
| `finish/assemble.py` | ASM-01 | pinned     the guide pack was made from this movement file (or from one whose frames of this shot are the same | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-02 | presence   every layer has a drawing from the first frame the guides show it; no file is left unused or unreco | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-03 | order      two actors whose pictures overlap keep the same order from the back through the shot (one layer ord | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-05 | background a painted plate was given (without one the grey set of the guides stands in, for a person to see) | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-06 | depth      the plate is laid on the set and seen from each frame's camera (backdrop.py): a ground anchor and a | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-07 | paint      how much of a frame the plate has no paint for (hidden from the guide camera, or outside the plate) | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-08 | lineage    every layer was drawn over this guide pack, or over an earlier one (--earlier) in which its own act | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-09 | props      the world-prop layer (SHOT/props/) names the loose things it draws and has paint where the camera s | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | ASM-10 | alive      a conscious actor in the picture (plan STATES) is not one held drawing for more than ALIVE_HOLD fra | NOT RUN | no guide pack or assembly |
| `finish/assemble.py` | VID-01 | video      the video has exactly the exported frames, each decoded frame is its exported frame within MAX_VIDE | NOT RUN | replaced by a frame count and a repeated-picture test (video-24/48/60) |
| `finish/art_worker.py` | WRK-00 | the job is complete and bound to its guide, else no drawing is spent on it | BYPASSED | draw.py called the image tool directly, not the drawing worker |
| `finish/art_worker.py` | WRK-01 | a picture of the right shape came back | BYPASSED | draw.py called the image tool directly, not the drawing worker |
| `finish/art_worker.py` | WRK-02 | each cel has paint and is not cut by its window | BYPASSED | draw.py called the image tool directly, not the drawing worker |
| `finish/art_worker.py` | WRK-03 | the cel's silhouette is where its own guide's is (centre and size, in head heights of that actor) | BYPASSED | draw.py called the image tool directly, not the drawing worker |
| `finish/art_worker.py` | WRK-04 | the cel's overall colour is the anchor's: a small difference is evened out (tone only, the drawing is not | BYPASSED | draw.py called the image tool directly, not the drawing worker |
| `finish/art_actors.py` | ART-00 | record        the record names a shot and frames of the pack, a canvas of the pack's size and a cel hash; expo | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-01 | everybody | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-02 | evidence      each landmark is a known point, inside the picture, on paint (with --cels); a point declared occ | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-03 | registration  an observed point is where the guide puts that joint, within REG of a head height (plus its stat | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-04 | motion        between the actor's first observed exposure and every later one, the point moves as the guide mo | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-05 | required | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-06 | not a copy | NOT RUN | no landmark records |
| `finish/art_actors.py` | ART-07 | ledger        --expected is the plan's own list of who is drawn on which frames (the art job list, or an expec | NOT RUN | no landmark records |
| `qa/sequence.py` | SEQ-01 | identity colours   the mean colour of hair, skin and costume stays the actor's own from cel to cel (distance i | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-02 | head size          the head lobe against the head the guide's camera gives: the ratio stays what it is for the | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-03 | size               the figure's height and painted area against the guide's figure: no jump between neighbours | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-04 | flicker            the head and the figure's middle, measured against the guide, do not jump one way and strai | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-05 | limbs              every head, hand and foot the guide has in the picture and uncovered has paint near it; han | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-06 | reach              no paint further from the guide's limbs than REACH head heights (hair and cloth have that m | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-07 | facing             the face is on the side of the head the guide faces; a face is seen when the guide faces th | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-08 | held or boiling    two cels that are the same picture while the guide moves, or that differ while the guide ho | NOT RUN | no cels to measure |
| `qa/sequence.py` | SEQ-09 | mass               the figure's middle travels as the guide's does over the shot (the camera is in both): a fr | NOT RUN | no cels to measure |
| `series/intake.py` | INT-01 | panel ids are well formed, unique and in reading order | NOT APPLICABLE | no chapter; the story was typed text, which intake cannot read |
| `series/intake.py` | INT-02 | every panel has a crop picture on disk | NOT APPLICABLE | no chapter; the story was typed text, which intake cannot read |
| `series/intake.py` | INT-03 | a listed crop's file has the listed SHA-256, and its size is the size the description states | NOT APPLICABLE | no chapter; the story was typed text, which intake cannot read |
| `series/intake.py` | INT-04 | the script and the segments name only panels that exist | NOT APPLICABLE | no chapter; the story was typed text, which intake cannot read |
| `series/intake.py` | INT-05 | an analysis record names a panel that exists and states that panel's size | NOT APPLICABLE | no chapter; the story was typed text, which intake cannot read |
| `series/intake.py` | INT-06 | every art panel has an analysis record | NOT APPLICABLE | no chapter; the story was typed text, which intake cannot read |
| `series/registry.py` | SER-01 | an entry has an id, a known kind and a known status | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-02 | source-confirmed has evidence with chapter, panel and a SHA-256 | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-03 | source-confirmed on text records alone (no picture hashed) | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-04 | inferred says from what; designed says why | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-05 | a character has a level 1, 2 or 3 | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-06 | a costume or state names an owner that exists | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-07 | an asset names its files with hashes; an approval covers exactly the current files | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-08 | an asset's files are on disk with the recorded hashes | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-09 | evidence points at a panel of a registered chapter, with that panel's hash | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-10 | an asset is current | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-11 | nothing first seen after chapter N is given to chapter N | BYPASSED | characters were taken from a folder, not from the registry |
| `series/registry.py` | SER-12 | a draft asset is not the approved design | BYPASSED | characters were taken from a folder, not from the registry |
| `plan/coverage.py` | COV-01 | a panel the narration script relies on is in a shot (or excluded with a reason) | NOT APPLICABLE | no source panels |
| `plan/coverage.py` | COV-02 | every other panel of the chapter is in a shot or excluded with a reason | NOT APPLICABLE | no source panels |
| `plan/coverage.py` | COV-03 | an exclusion has a real reason (8 characters or more) and names a panel that exists | NOT APPLICABLE | no source panels |
| `plan/coverage.py` | COV-04 | a shot names only panels that exist | NOT APPLICABLE | no source panels |
| `plan/coverage.py` | COV-05 | a panel carried by a shot it is not drawn from says which shot, as what, the line or action, and why | NOT APPLICABLE | no source panels |
| `plan/coverage.py` | COV-06 | a carried panel keeps its place: its shot is not before the panel before it nor after the one after | NOT APPLICABLE | no source panels |
| `plan/coverage.py` | COV-07 | a shot has room for the words it carries (its own quoted line plus carried lines, 3 words a second) | NOT APPLICABLE | no source panels |
| `grey3d/camera_gate.py` | CAM-plan | every shot states its beat, reason, composition and light | FAILED | beat, feel, why, composition and light were never written for any of the 9 shots |
| `grey3d/camera_gate.py` | CAM-move | the camera does what the plan says | PARTIALLY FOLLOWED | FAIL against labels reconstructed for this audit; no original label exists to compare |
| `grey3d/camera_gate.py` | CAM-size | the shot size is what the plan says | PARTIALLY FOLLOWED | as CAM-move |
| `grey3d/camera_gate.py` | CAM-smooth | no jerk | FAILED | 48 fps shot D jerks at 51 m/s2 |
| `grey3d/camera_gate.py` | CAM-jump cut | no cut to nearly the same view | PARTIALLY FOLLOWED | C to N and T to D flagged; T to D is one continuous move, C to N depends on a reconstructed size |
| `grey3d/camera_gate.py` | CAM-axis | screen direction kept across cuts | NOT RUN | no line-of-action anchor exists in the sample |
| `grey3d/joint_check.py` | JNT | every joint inside human range | FAILED | P left elbow 167 degrees at 2.04-2.08 s |
| `studio/run.py` | RUNNER | one runner; hashes inputs, blocks failed or stale work | BYPASSED | make.py ran its own steps; no project file, no manifest |
| `studio/manifest.py` | MANIFEST | what was made from what | BYPASSED | receipt.json holds only the three video hashes and times |
| `studio/gateset.py` | SRC-01 / SHEET-01 / RIG-01 | file is made from its stated inputs / sheet valid / rig valid | NOT RUN | never called |
| `studio/signer.py` | RELEASE | only the owner can release | FOLLOWED AND VERIFIED | nothing was released; receipt says DRAFT. By default, not by the gate |
| `gate/plan_gate.py` | PLAN GATE | anatomy and plan checked before a drawing is requested | BYPASSED | draw.py imports ask() from gate/common.py and skips gate/draw.py |
| `gate/image_gate.py` | IMAGE GATE | every drawing judged before use | BYPASSED | no verdict file beside any of the 13 drawings; 11 used |
| `gate/lock.py` | LOCK | only approved references | BYPASSED | references are DRAFT sheets |
| `film/sequence_gate.py` | SEQUENCE JUDGE | consecutive frames judged as a sequence | NOT RUN | policy.py: sequence not-wired |
| `film/shot_gate.py` | SHOT JUDGE | each shot judged against its plan | NOT RUN | policy.py: shot not-wired |
| `regress/run.py` | REG library | known mistakes stay fixed | NOT RUN | not run on the sample; its own suite still passes |
| `studio/policy.py` | PLAYBACK | owner watches and signs | NOT RUN | no signature asked |
