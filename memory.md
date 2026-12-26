# MEMORY — V2Manhwa

## Current State
- This repo is the single home for the manhwa animation tools (owner decision, 2026-12-25). Code and plans only: no panels, pictures, video or audio are stored here.
- Tools live in `animation-tools/` on branch `main` (owner instruction, 2026-12-25). `feature/animation-tools` is left in place and not used.
- Local folders are given by environment settings: `MANHWA_PROJECT` (the chapter's project folder with `crops/`, `pages/`, `audio/`) and `PIXEL_STUDIO` (only for the old shot test). Tools stop with an error if one is missing.
- Roadmap: M0 and M1 closed (accepted by Dot). M2 (movement of the chapter 34 sample in grey) in progress: its suite is 56 of 56 as of 2026-12-26 10:45 ET. M3 (design sets) and M4 (exposure sheets, layer stacks) exist as standalone tested modules, not wired into the runner.
- The chapter 34 sample (21 seconds of shots, 708 baked frames with handles) is grey movement only. No gate fails on it; its release is BLOCKED (no owner permission on record) and items remain for a person. No drawing, colour or finished video exists. Earlier drawn cuts stay blocked.

## Pending / Next
- Typed parent records for the exposure check (actor and design id, shot and exact timeline frame range, pose version), derived from the locked plan and registered versions; the runner supplies them.
- Integration proof on one hard beat (the V catch): baked rig, source-linked redraw and clean-up, exposure sheet, composite, on the same shot and frame ids, one run at 1280 x 720 with time and memory measured. Internal; no paid generation.
- Design, exposure and layer gates wired into the runner and the release policy. Bake reads bone lengths from the rig contract. Plan-authoritative actor presence. Pinned stage inputs.
- A body envelope from approved character dimensions for BLK-08, with named surface contacts, in place of limits on middle lines.
- Real model sheets (none exists), then the full 21-second review candidate (504 output frames), then a second story.
- Rights check and owner release permission before any finished video is published.

## Log (append-only, newest first)
### 2026-12-26 10:46 ET — Exposure check: typed parent records (EXP-06, exp-3); records made from the plan and the baked file
- Dot's 08:00 acceptance fixtures. finish/exposure.py, rules exp-3: records are typed (parents-1). A design record says whose design it is; a movement record says which shot, which exact film frames and which actors. A drawing passes only with the design of the actor its layer draws and the movement of its own shot over the film frames it is on. A valid, correctly hashed file of another actor or another shot is FAIL.
- A sheet states its film frames (`timeline`: [first, last]) and a character layer its `actor`. Missing either, no records, or records that give only a sha256: NEEDS REVIEW, never PASS. EXP-02 holds the sheet's film frames to the plan shot's stated range.
- New finish/parents.py: makes the movement records from the plan (gates/timeline.ranges) and the baked file (its sha256, the actors in it, a stated version); a shot the data holds only part of gets none. A design record only for a design set that is not a fixture and passes its own check.
- Tests: EXP-06-T1 (intended passes; another actor's design fails; another shot's movement fails), T4 (coverage, actor, type), T5 (what cannot be bound), T6 (unusable records), EXP-02-T1, PAR-01. Verified on the working machine: M4 91 of 91, M3 91 of 91.
- Not done: the runner does not make or pass the records; the version is a stated string, not read from the runner's store; a drawing is not tied to a pose inside the movement data; cadence is still read from the sheet's labels; the render and export manifest do not carry the film frames yet. No real design set exists, so no real design record.
### 2026-12-26 10:45 ET — Shots K and L re-spaced; every limb reported (BLK-08, blk-6); M2 suite green
- Dot's 08:00 direction. gates/blocking.py, rules blk-6: every limb that comes too near another person is its own finding (pair, limb, first and last frame, number of frames, closest clearance and its frame). Under blk-5 only the worst limb of a pair was reported; in shot L a thigh inside her trunk (0.050 m, frames 308 to 309) hid behind a forearm.
- grey3d/scene34.py, the shield and the throw: she is hauled past his left side a full half metre clear and ends ahead and to his left (hips 0.52 m apart at closest; were 0.41). One grip on the back of her collar from 14.6 s to the landing (`collar(down,out)`: a point on the back, square to the spine), in place of two holds with a gap, the second aimed inside her trunk when she leaned. The two fly at one speed (`together(...)`); she slides further after landing. His elbow direction is kept to 24.3 s so it does not flip at the release.
- Tests: BLK-08b (two limbs, each its own finding; negative control), SEQ-09 (K and L, with the old staging as negative control: forearm 0.027 m from her head and trunk, thigh 0.050 m). SHOT-03 now passes; its wording no longer says it is expected to fail.
- Verified on the working machine: M2 56 of 56; M1 102 of 102; M0 97 of 97 public and 5 of 5 private; M3 91 of 91; M4 85 of 85; regression library exit 0, ten caught. Sample through the runner: no gate FAIL; release BLOCKED (no owner permission on record).
- Left for a person, new with this change: MOV-11 on shot E (hero's left elbow opens fast at frame 111, the first grab, 1577 degrees a second); BLK-08 near-misses on E at frames 111 to 113 (0.084 m). MOV-10 on K is gone; on M it is 46 degrees (was 83).
- Not watched at speed by a person. Not artistic approval.
### 2026-12-26 07:53 ET — Exposure check: named parents with no record no longer pass (EXP-06, exp-2)
- Dot's finding: EXP-06 returned PASS when no records were given, although the design set and movement data a drawing named had been compared with nothing.
- finish/exposure.py, rules exp-2: no records given is NEEDS REVIEW; a parent not among the records, or on record with a different sha256, is FAIL. The command takes `--records RECORDS.json`.
- Test EXP-06-N5 (no records, one parent missing, empty records); EXP-CLI now also covers a run with no records (exit 3).
- Verified: M4 suite 85 of 85 on the working machine.
- Not done: the runner does not supply the records yet; actor and design id match, shot and frame coverage and pose version are not checked.

### 2026-12-26 07:46 ET — New rule BLK-08 (no limb through another person); the carry restaged to the panel; preview and evidence
- Found by measuring, not by any gate: in shots V and W the injured man's arm lay through the hero's chest (0.02 to 0.03 m from the middle of his trunk, 60 frames) and the hero's right arm through his (66 frames). Every gate passed, because only the two trunks were compared. The same fault was in shots E to L (the hero's arm through the woman he holds).
- gates/blocking.py: rule BLK-08, rules version blk-5. Limits and what is not counted are in CONFIG.md.
- grey3d/figure.py: `poles`, an authored elbow direction for one arm over a time. With none authored the bake was byte-identical (checked before any was used).
- grey3d/scene34.py: the carry restaged to source panel 008_001 (arm behind the hero's neck, hero's other arm round his back); the hero's free arm no longer swings through him on arrival; the hero's elbow kept to his own side while he holds the woman's collar (E to J now pass the rule).
- STILL FAILING: shot K (hero's forearm 0.027 m from the middle of her head, frame 287) and shot L (forearm 0.027 m from the middle of her trunk, frame 331). Three restagings tried and dropped (each traded this for an elbow flip or a joint past its limit). Test SHOT-03 is left failing on purpose and names them.
- gates/blocking.py preview: overview of everyone, action-group crop, one colour per actor, three-quarter view scaled to fit, contact sheet always ends on the last frame (1920 x 720). Tests PRE-01 to PRE-03.
- regress/evidence.py: each run of regress/run.py and regress/m2.py records the sha256 of the sources and movement data it judged.
- Verified on the working machine: M2 53 of 54 (SHOT-03 fails, as above); M1 102 of 102; M0 97 public and 5 private; M3 91; M4 84; regression library 10 of 10 caught (new case REG-10). Sample through the runner: release BLOCKED; one gate FAIL (BLK-08, K and L); joints and movement pass.
- Not done: the V camera still shows the two bodies overlapping at the moment of the catch (frames 642 to 647); nothing at speed has been approved by a person.

### 2026-12-26 06:56 ET — Tracks C and D: first modules merged (design-set provenance, exposure sheets, layer stacks)
- Started at Dot's direction (06:15) as two separate workers, each on its own branch and in its own new folder, no shared file touched. I ran each suite myself on a trial merge and probed the exposure checker with sheets of my own before merging.
- Track C, commit 60412f9, merged as f7bb651: `design/provenance.py`, rules dsn-1 (DSN-01 to DSN-07), `regress/m3_design.py` 91 of 91. A design set is the pictures of one character or prop with file hashes and source panel regions; views are measured from the pixels; a model sheet must name the views its numbers come from and its bone lengths must follow from them; approval is void when any file or the set's data changes; a made-up set never passes as the design.
- Track D, commit bc46bf7, merged as d66862a: `finish/exposure.py` (exp-1, EXP-01 to EXP-06) and `finish/layers.py` (lay-1, LAY-01 to LAY-05, EXPORT-01), `regress/m4_finish.py` 84 of 84. Cadence per kind of movement, renamed copies caught, layer order, opaque background, repeatable compositing, export manifest, stale export fails.
- NOT done: none of the three is called by `studio/run.py` or the release policy yet. No real design sheet has ever been run through the design checker (none exists); its tolerances are untested on drawn art. Chin, shoulder, hip and knee are declared, not measured. The approval block is not tied to the signer. Tested only on small made-up pictures.
- Found by track D: rounding a shot's own times gives a different frame count from the film's timeline for shots B, D, M and O. Decision: the timeline is the contract (CONFIG.md).
- `.gitignore` now refuses pictures, video, audio and PDF outright.

### 2026-12-26 06:51 ET — M2: shot O reframed, shot N's knee snap removed (Dot's 06:15 comment)
- O: only the camera moved. It now stands off the hero's line to the forming figure, so the figure forms in the empty haze to his right, clear of his shoulder (before, it formed directly behind his shoulder and arm). Screen direction and eye line unchanged; nobody was moved to satisfy a score. CAM-focus and PRES-02 stay with a person, as before.
- N: the hero had 0.15 s to drag a foot 0.79 m under him (knee closing at 1222 degrees a second). He now takes 0.4 s per foot; fastest knee 779 degrees a second, fastest foot 4.8 m/s. The MOV-11 item is gone. The kneelers' feet: three do not move at all; one draws both feet up 0.16 m as he pushes onto his knees (his body is on the ground, this is the pose, not a slide); one creeps 3.7 cm over 0.6 s as he props himself up. Left as they are for Dot to judge at speed.
- Sample: no gate fails, 21 items for a person (was 22), release BLOCKED. m2 48 of 48, m1 102 of 102, m0 97 public and 5 private, regression library 9 caught on the working machine.

### 2026-12-26 06:40 ET — M2: a limb the checker cannot measure is no longer a silent pass (MOV-13, mov-8)
- Dot found it at bd19eaa: `_limb()` returned nothing for a missing joint, a bone with no length or a body with no usable frame, the limb was then skipped, and MOV-10 and MOV-11 passed on comparisons that were never made.
- Now: missing joint, no length or not-a-number is a MOV-13 FAIL; no usable body frame, or a bent limb whose turn cannot be worked out, is NEEDS REVIEW; a limb that points the opposite way in the next frame is a MOV-10 FAIL (it used to be skipped); a run with no limb compared at all is NEEDS REVIEW. The only exception is a limb bent under 15 degrees. A pass now states how many limb comparisons it rests on (the sample: 19360 over 708 frames, none skipped).
- Tests CHK-10 and CHK-11. m2 48 of 48, m1 102 of 102, m0 97 public and 5 private, regression library 9 caught on the working machine.
- Tracks C (design provenance) and D (exposure sheets, layer stacks) were started 06:32 ET as two separate workers on their own branches; nothing of theirs is merged yet.

### 2026-12-26 06:22 ET — M2: shots L (the blast) and V (the catch) posed in grey
- Shot L: all six thrown bodies now act in the air instead of being carried as one held pose. Runners: hit, thrown, reach, touch, crash, slide (`flight(seed)`, varied per seed). Hero and disciple have their own keys; he keeps hold of her until 24.12 s. Hands reach the ground while the pelvis is still 0.23 of body height up. Nobody turns head-under.
- Shot V: the falling man now drops (0.06 of his height) before he is held; before, he was lifted as he arrived. The hero sinks 0.07 of his height three frames later on a base 1.7 times as wide as his standing one, then both rise. Trunks never closer than 0.21 m.
- Tests: m2 46 of 46 (new SEQ-06 flight, SEQ-07 catch, each with a negative control; SEQ-05 now keeps the old catch staging as its case). m1 102 of 102, m0 97 public and 5 private, regression library 9 caught. Sample: no gate fails, 22 findings left for a person, release BLOCKED.
- Regression runner fixed: with no file named it now bakes the current scene itself. Before, a saved bake.json in grey3d (older than the scene) was judged in its place on the working machine, so the 'nine caught' reported from that machine in earlier entries was against stale movement; the clean-clone figures in those entries were against the real scene. REG-07 (no support) now lifts the body from the touch onward, wherever the staging puts the touch; with the catch restaged the fixed 'last 8 frames' began before the touch and the case tripped other rules but not its own.
- Falls short: every thrown body ends in the same prone, propped pose; nobody rolls. In V the hero is beside the falling man with an arm across his back, not under his chest. These are grey poses for Dot to judge at speed, not approved acting.
- Not done: bake reading rig-contract lengths, plan-authoritative presence, pinned stage inputs, tracks C and D.

### 2026-12-26 06:00 ET — M2: Dot's 05:15 follow-ups: motion across cuts, exact path acceleration, elbows that cannot flip
- Movement gate: consecutive frames are compared across cuts (only a real gap in time stops it). That found a real fault the same-shot rule hid: the hero's right elbow swung 81 degrees in one frame on a held hand, exactly on the cut into the last shot.
- Cause and repair: the arm passed through the line of its bend hint. ik() takes a second hint (`hint2`) that takes over smoothly inside 25 degrees of that line; outside it nothing changes (147 of 4848 figure-frames have an elbow that moved, nothing else moved). Legs still have one hint.
- Blocking gate blk-4, BLK-07: exact acceleration at every path key from the rig's own report (`paths` in the bake). Unplanned excess (blends shortened because keys are too close) fails; planned excess must sit inside an authored force, along it and within its size. It found blends at 7.3 to 10 m/s^2 in the sample; the paths were re-authored (two storm keys per runner are now planned at 9.5 inside the storm; one squeezed key before the blast and one at the sprint start were moved). Pelvis positions changed by at most 1.7 cm.
- Tests: m2 44 of 44 (new: CHK-08 near-straight control, CHK-09 across a cut, IK-10 elbow continuity, SEQ-05, PATH-05, PATH-06). m1 102 of 102, m0 97 public and 5 private, regression library 9 caught. Sample: no gate fails; 23 findings left for a person; release BLOCKED.
- Not done: L flight and V catch are not re-posed yet (Dot said yes to both). Bake does not read lengths from a rig contract. Actor presence is not yet read from the plan. Stage inputs are not pinned. Tracks C and D have no new commit.

### 2026-12-26 05:46 ET — M2: bend and joint-speed checker; shots N and O repaired; entrances judged
- Movement gate mov-7: MOV-10 (the side a knee or elbow bends to), MOV-11 (how fast it opens or closes), MOV-12 (the limb solve chose the bend side itself). Measured in the body's own frame, contact-aware. Calibrated per motion: the rig reports `motion` per figure per frame; in the run cycle only the review levels move (45 to 75 degrees, 1200 to 1600 degrees a second), never a FAIL limit.
- The checker found two real faults in the sample: a knee changing sides by 179 degrees in one frame (shot N) and 156 (shot O), both in the get-up of the two figures who sat up. Repaired at the source: they now rise in stages (hands and elbows, then onto the knees) with the feet staying behind. The hero's rise in N is staged too: propped on his hands, hips up, a foot brought under him, a low turn with lifted steps, then standing.
- Rig: a pose key may be marked `'step'` (fifth entry) so a low body's feet are lifted and put down instead of dragged.
- Shot O: the man in the haze walks in from 0.6 s earlier, already moving, and forms over 3 s (plan: `enter=[dict(..., forms=(27.6,30.6))]`; scene: `seen(figure,t)`; bake: rig report `seen`). He is at 0.35 strength when O ends and full only in the shot the chapter shows him in.
- Continuity gate cut-3: PRES-03, the data must show an entrance the plan says forms (FAIL if it pops). Camera gate cam-4: in the picture means at strength 0.25 or more. Blocking gate blk-3: everyone is judged for the frames they are in; before, anyone who entered part-way through a shot was never checked or drawn (a hole found while reviewing O).
- Verified by running: m2 38 of 38, m1 102 of 102, m0 97 public and 5 private, regression library 9 caught. Sample through the runner: no gate fails; movement, camera, blocking and continuity are NEEDS REVIEW (17 findings for a person); release BLOCKED.
- Not done or not judged: in O's camera view the faint shape forms close against the hero's shoulder and is partly covered (a framing choice for the reviewer). The kneeling figures' feet still creep 1.5 cm in one frame. The far figure's later walk moved by up to 1.7 cm. No later stage reads `seen` yet. The bake still does not read bone lengths from a rig contract.

### 2026-12-26 05:07 ET — Limb solve: degenerate cases fixed (found by Dot at 1898b04)
- Dot's finding, reproduced first: with the pole along the limb (parallel, antiparallel, near parallel, or no pole) or both ends in one place, ik() returned bones of the wrong length (0.435 and 0.565 for 0.6 and 0.7) and nothing in the report. Cause: a zero vector divided by 1e-9.
- grey3d/figure.py ik(): a pole that says nothing about the bend side is replaced by the first of up, x, z clearly not along the limb (flag pole 1); coincident ends take the limb to hang straight down (pole 2); the bend direction is squared up to the limb twice; `over` now reports how far the end is from the target whether too far or too near. Returns six values (pole added). The baked rig report carries `pole`.
- regress/m2.py 24 of 24: IK-06 (parallel, antiparallel, no pole, vertical, slanted), IK-07 (coincident ends), IK-08 (3000 near-singular limbs, 1e-15 to 1e-2 rad, any scale), IK-09 (continuity through clear, turned, no direction clears); each with the old solve as negative control where it applies. m1 102 of 102, m0 97 public and 5 private, regress/run.py nine caught.
- Sample: 0 of 4834 figure-frames use an arbitrary bend direction; joints differ from the previous bake by at most 0.0001 m (rounding). Gates unchanged; release BLOCKED.
- Not done yet from Dot's 04:45 and 04:30 comments: bend-flip and joint angular speed checker; bake reading bone lengths from the contract; actor presence from the plan; N and O; pinned inputs.

### 2026-12-26 04:57 ET — M2: shots D, L, M, U, V no longer fail blocking (paths and feet repaired at the source)
- Two faults in the rig caused every blocking failure in the five shots. (1) A ground path was straight lines between keys, so a body changed speed in an instant at each key. (2) A foot in a pose rode along with the body, so it slid whenever the body moved, turned or changed pose.
- grey3d/figure.py: GroundPath (the change of velocity at a key is spread over |change|/a seconds, a = 7 m/s^2; a key can be 'sharp' for a blow the plan authors; throw() and skid() give a flight at one speed and a stop by friction). Figure.feet (a planted foot stays on its mark and steps when it is too far from the pose; it slides only inside a skid the plan authors; it never jumps). No gate or threshold was changed.
- grey3d/scene34.py: the blast throw uses throw(): launched at once at 23.05, one speed in the air, lands 23.9, friction stops it. Plan skids are handed to the rig. grey3d/shots34.py: one skid authored, shot V, younghoon's feet dragging as he falls into the hero (max 0.8 m), for a person to judge.
- Sample through the runner: joints PASS, contact PASS, timeline PASS, source PASS; blocking NEEDS REVIEW (was FAIL: 19 speed and 9 sliding-foot failures, now none); movement NEEDS REVIEW (MOV-09, no rig contract); camera and continuity NEEDS REVIEW. Release BLOCKED. Nothing is approved: the review items are for a person in grey at speed (L: the blast's speed change and fast frames x10; V: the authored drag).
- Seen by me in the grey frames, not judged by any gate: in L the thrown bodies hold one crouched pose through the whole flight (stiff); in V the two bodies stand very close through the catch. Both are for Dot's review.
- regress/m2.py 20 of 20 (new: PATH-01 to PATH-04, FOOT-01 to FOOT-04, SHOT-01, SHOT-02; each repair with the old fault as negative control). regress/m1.py 102 of 102: RUN-03, RUN-06, RUN-15 assumed the sample fails blocking; they now use the sample's data with a 3 m jump planted as the failing case, and also state the unreviewed case. regress/m0.py 97 of 97 public, 5 of 5 private. regress/run.py: caught as before.
- CONFIG.md: new section on paths, feet and skids. RUNBOOK.md: m2 suite line.
- Limits: the planter does not stagger two feet that leave their marks in the same instant (both can be lifted briefly when a body drops to its knees); steps are a fixed 0.18 s; no gate checks that a step looks natural. Next: N and O, then pinned version inputs.

### 2026-12-26 04:32 ET — M1 accepted by Dot; M2 started: limb solve repaired
- Dot (Drive, on the 04:06 note): independent run of regress/m1.py at 4f083b1 from a clean archive, 92 of 92; own injection and path-clash cases pass. "Engineering M1 is accepted and closed for this scope." Proceed with M2. Dot also relayed an owner target: first complete reusable build and full 21-second review sample within 48 hours (about 2026-12-28 03:54 ET); a target, not leave to skip a gate, spend or publish.
- grey3d/figure.py: the two floor clamps after the limb solve are gone. ik() takes a floor: the bend turns about the hip-ankle (shoulder-hand) line by the least angle that clears it; if none does, Figure.at raises the whole body and solves every limb again. A target too near no longer leaves a bone the wrong length (the end moves). The rig report gains turn (degrees) and lift.
- Sample, measured by the movement gate: limb-length findings 73 before, 0 after; nothing through the floor; fastest knee and elbow unchanged (15.0 and 13.2 m/s), so no bend flips. Bend turned in 1634 of 4834 figure-frames, median 15 degrees, largest 27; body never had to rise. Pelvis, spine, head, ankles and hands identical to a solve with no floor limit, every frame.
- Sample gates now: movement NEEDS REVIEW (only MOV-09: no rig contract), blocking FAIL (D, L, M, U, V: sudden changes of speed and sliding feet), camera and continuity NEEDS REVIEW. Release BLOCKED.
- New suite regress/m2.py: 10 of 10 (IK-01 to IK-05, LIMB-01 to LIMB-05), each repair test with the old way as its negative control. regress/m1.py 102 of 102 (MOV-R1 now states the repaired sample; the old fault lives in m2 LIMB-04 and MOV-N9). regress/m0.py 97 public, 5 private. regress/run.py nine caught.
- Next: shots D, L, M, U, V (blocking), then N and O.

### 2026-12-26 04:20 ET — Rig contract: coverage gaps closed (Dot's review), model sheet approval wired
- Dot reviewed gates/rigcontract.py at 4b1affc: compare() could PASS with one bone measured, a custom skeleton could leave limbs out, the unit was declared but not used. Dot also said: build the contract-approval wiring; fixture contracts allowed for grey diagnostics, never released.
- gates/rigcontract.py rewritten (formats model-sheet-1, rig-contract-2, rig-set-2; rules rig-2, sheetdata-1). A contract names a trusted skeleton schema (SKELETONS; today humanoid, 8 bones) and cannot define its own. Units m/cm/mm declared by the contract and by the baked data and converted. Every bone must be measured in every frame the character is in, per shot: anything not measured is a FAIL. Stretch frames are whole numbers the data must have.
- grey3d/bake.py writes unit 'm' into the baked data. Movement gate is mov-6.
- Wiring: policy kinds design (gates sheetdata, and design signed by the owner) and rig (gate rig); policy `given` lists kinds a project is given as files. The runner registers a model sheet as design:NAME and runs its gates; a sheet marked fixture is registered DRAFT. `rigcontract.py extract` makes the contract set from sheets, each contract carrying the sheet file's SHA-256; gate rig passes only if every contract equals a sheet on record as its input. The movement gate reads the contract only from the rig file on record as an input of the bake; a contract in the plan is a finding.
- Tests added: RIG-N3 to RIG-N7, RIGW-01 to RIGW-05. Made-up values only. No real character has a sheet or a contract.
- Verified on the working machine: regress/m1.py 102 of 102; regress/m0.py 97 of 97 public, 5 of 5 private; regress/run.py nine caught. Sample unchanged: movement FAIL, blocking FAIL, camera and continuity NEEDS REVIEW, release BLOCKED.
- Limits: the bake does not yet take its proportions from the contract (the gate measures the result against it); the sample project has no sheet, so its MOV-09 stays NEEDS REVIEW; nobody is enrolled, so no real sheet can be approved.
- Not done: M2 limb repair (waits for Dot's check of the M1 correction). No art, spend or release.

### 2026-12-26 04:04 ET — M1 correction after Dot's independent test: publish as one switch, release boundary
- Dot ran regress/m1.py at 1bc2927 from a fresh export: 75 of 75. Dot then reproduced one defect: a two-output stage whose second file failed to move left one new file and one old file on disk (record unchanged, so it failed closed, but a good file was damaged and there was no report row). Also two output ids could point at one file.
- Fix (studio/run.py): nothing published is ever written over. Each successful attempt becomes one read-only folder OUT/.store/STAGE/VERSION/ by one rename; the manifest names that version for all of the stage's files in one write. OUT/NAME is a link to the version on record, repaired by every run. A publish failure is a FAILED row in the report; unrecorded versions are removed.
- Output paths: no two outputs the same file (tidied path, capitals, accent storage), none inside another, none on a name the runner keeps.
- Release boundary (studio/manifest.py, gateset.py): guard(...,'release') and promote() never read a machine verdict from the record. They need the checks the calling process ran itself on that exact version (problem codes UNVERIFIED, RECORD DIFFERS). The runner releases only a file made or confirmed in that run. Old-style callers (film/comp.py, film/chapter.py) release nothing.
- Tests added: TXP-01 to TXP-07, REL-04 to REL-06. RUN-19 fixture rewritten for the new layout.
- Verified on the working machine: regress/m1.py 92 of 92; regress/m0.py 97 of 97 public, 5 of 5 private; regress/run.py nine caught. Clean clone result is in the commit that follows this entry's handoff note.
- Limit stated: the links in OUT are a view. A hostile local process could swap a link between the runner's check and a command reading it; the record and the versions cannot be changed that way and any tampering shows as CHANGED.
- Not done here: rig contract coverage corrections and contract-approval wiring (next), M2 limb repair (after Dot verifies this correction). Sample still blocked. No art, spend or release.

### 2026-12-26 — Limb shrinkage diagnosed (measurement only, nothing repaired); one missed input added to the sample project
- Experiment in a scratch copy, repository untouched: the sample baked four ways and measured by the movement gate.
  - as it is: 73 limb-length findings (58 legs, 15 arms), shots D to O; 0 through-the-floor findings.
  - knee floor clamp off: 15 (arms only); 17 through-the-floor findings appear.
  - elbow floor clamp off: 58 (legs only).
  - both off: 0 limb-length findings; 17 through-the-floor findings.
- Cause, now measured: in `grey3d/figure.py` the knee and the elbow are pushed up to a floor height AFTER the limb is solved, and the limb is not solved again, so the bone is shortened. The clamps were hiding knees that the solve puts under the floor. Repair belongs to M2: keep the joint above the floor inside the solve (bend direction or hip height), never by moving one joint afterwards. No tolerance was changed.
- `projects/ch34-sample.json` now lists `grey3d/run_table.json` (the rig reads it by itself, so the import walk could not find it). Known limit, as stated: data a script opens by itself must be listed.
- Tests run: `regress/m1.py` 82 of 82.

### 2026-12-26 — Rig contract check (movement gate mov-5, MOV-09), to Dot's direction
- `animation-tools/gates/rigcontract.py`: a versioned contract per character (format `rig-contract-1`): model sheet id (required), unit, scale, skeleton (bone to two joints), separate left and right rest lengths, tolerance (at most 0.10), and declared stretch entries (bone, frames, bounds, reason). A plan gives it as `RIG`.
- MOV-09 measures every bone in every frame from the baked joints against the contract. FAIL when a limb is not its declared length outside a declared stretch. NEEDS REVIEW, never PASS, with no contract, no contract for a character, an unreadable contract, a missing rest length, no model sheet, or a tolerance above 0.10. For a character with a usable contract the contract judges limb length instead of MOV-08 (only it can allow a declared stretch).
- Fixtures (regress/m1.py): RIG-P1 control; RIG-N1 limb short in every frame (its own average cannot see it); RIG-P2 declared left/right asymmetry, both directions; RIG-P3 declared style exception inside, outside and beyond its bound; RIG-P4 bent limb keeps its length; RIG-R1 proportions never invented; RIG-N2 change of length and wrong scale still caught.
- Not done: no real character has a contract (no approved model sheets exist; numbers are not invented), so the sample's MOV-09 is still NEEDS REVIEW. This check does not decide whether the model sheet is approved; wiring the contract as a registered file with the owner's signed design approval is proposed to Dot, not built. The limb shrinkage in shots D to O is not diagnosed (M2).
- Tests actually run: `regress/m1.py` 82 of 82; `regress/m0.py` 97 of 97 public, 5 of 5 private; `regress/run.py` nine of nine caught. Sample unchanged: RELEASE BLOCKED.

### 2026-12-26 — M1 step 5 and Dot's runner review: staging, lineage, one release path, chapter names out of general tools
- Runner (`animation-tools/studio/run.py`) rewritten around a stage transaction, to Dot's static review of f3c5728:
  - every attempt writes into its own staging folder; outputs count only if that attempt wrote all of them (exit 0 with no output is a failure; an old file is never taken for new); nothing is published on failure and earlier outputs stay as they were;
  - commit under the manifest lock: inputs compared again by fingerprint AND version (changed-and-changed-back is caught), then all outputs moved into place and registered together; two runners cannot publish over each other;
  - lineage: every script a command names, and every script of these tools it imports (followed down), is an input; the resume key also binds command, working folder, outputs (id, kind, path, shot, frames), Python version and policy;
  - a diagnostic stage always makes a DRAFT; the project file is validated before anything runs (exit 2) and is no authority;
  - `--release FILE_ID DEST` is the one way out: only at the end of a run that re-ran every gate and ended clear.
- Gates: a checker that stops the process is a FAIL on record; all of a gate's evidence is kept, passes too. A gate marked not built or not wired can never be satisfied (new problem NOT BUILT). This closed a real hole: the M0 control POS-06 had been releasing a film by recording a PASS under the placeholder rule version; it now uses test stand-ins and POS-06c shows the shipped policy blocks.
- Policy moved to `studio/policy.py` (general). `studio/check.py` is the sample's own entry point only.
- Chapter names out of general tools: `grey3d/bake.py SCENE.py OUT.json` (world file, hair tie point and wind moved into `scene34.py`; baked data byte-identical before and after, same sha256); gate command lines take the plan and data as arguments (`gates/planfile.py`), no defaults. `camera_gate.py` measures at the bake's frame rate.
- Movement gate mov-4: MOV-09, a NEEDS REVIEW finding while no rig contract declares rest lengths (Dot: do not invent proportions; median stays as a supplemental check). The contract itself and the comparison are M2 / design-contract work.
- Archived (kept, unused): `archive/check3d.py`, `archive/run_all.py`.
- Added `RUNBOOK.md` and `CONFIG.md`.
- Not done: `grey3d/render.py` (the Blender guide renderer, used by neither project) still has the sample's tone table; data files a script opens by itself are not found by the import walk and must be listed.
- Tests actually run: `regress/m1.py` 75 of 75; `regress/m0.py` 97 of 97 public and 5 of 5 private; `regress/run.py` nine of nine caught. Sample: movement FAIL, blocking FAIL, camera and continuity NEEDS REVIEW; RELEASE BLOCKED; a `--release` attempt on its grey preview copies nothing.

### 2026-12-26 — M1 step 4: signed decisions (signer identity and authority boundary)
- `animation-tools/studio/signer.py`: a person's decision counts only with a signature that verifies. OpenSSH `ssh-keygen -Y sign/verify`, Ed25519, called by absolute path with an argument list; missing tool, error or timeout means nothing is accepted. Own namespace. Signature first, role second, checked separately.
- What is signed: namespace, action, project, artifact, shot, version, fingerprint, gate, rule version, finding id, decision, hash of the evidence, signer name, key id, unique event id, time. Verification rebuilds these from the record as it stands, every time a release is judged.
- Roles: owner (release permission for the source, playback and artistic acceptance; also what a reviewer may do), reviewer (resolves NEEDS REVIEW findings, records a reviewer's look; never overrides a FAIL, never grants release). Tools have no key and no role.
- Policy gained `human={'playback':'owner','review':'reviewer'}`. A verdict on such a gate, every resolution, and the source's release permission count only when signed. New problem codes UNSIGNED and BAD SIGNATURE.
- Trust registry pinned at `animation-tools/studio/trust/` (allowed_signers, roles.json, revoked). **It enrols nobody.** No owner key was created, shared or enrolled; that is the owner's own act. A registry inside a project folder is refused. Test keys are made at test time in a temporary folder (`regress/keys.py`) and are no authority under the pinned registry.
- Consequence for the real sample: nobody can resolve its review findings or record playback until a person is enrolled. RELEASE BLOCKED, as before.
- `.gitignore` now also covers `*.key`, `*.pem`, `.env*`, `id_ed25519*`, `id_rsa*`. Verified: no key file is tracked.
- Tests actually run: `regress/m1.py` 59 of 59 (adds SIG-01..14: authorised control; unsigned and typed name; wrong role; unknown key under a self-made registry; enrolled key with no role; revoked key; replay to a new version, to new rules, to another project; changed evidence; same event twice; self-enrolment; missing tool; other namespace). `regress/m0.py` 96 of 96 public and 5 of 5 private, now using signed decisions. `regress/run.py` nine of nine caught.

### 2026-12-26 — M1 step 2b: Dot's corrections to steps 1 and 2
- Movement gate is now `mov-3`. The neck (MOV-04) is measured from the baked joints (head facing against chest facing, around the spine); the rig's own neck figure is no longer used. New MOV-08: every upper arm, forearm, thigh and shin, measured from the joints, stays within 3% of that figure's usual length. MOV-00 now requires every figure in every frame to have finite joints and a complete, finite rig report. MOV-03 (reach) is labelled as the rig's own report, not an independent measurement.
- **Found by the new measurement, on the real sample:** limbs change length, by up to 21%, in shots D, E, F, G, H, J, K, L, M, N and O. The rig never reported it (its reach report passes everywhere). Likely cause, not yet confirmed: knees and elbows are pushed above the floor after the limb is solved, without solving again. The sample's movement gate is therefore FAIL. Repair belongs to M2; nothing was waived.
- Camera gate is now `cam-3`. A reason written in the plan (`ok=`) no longer passes a fault: it becomes a NEEDS REVIEW finding that a person decides against the baked frames (shot O focus). The line of action comes from the scene's own anchor (`ANCHORS=dict(axis=...)` in the plan); the built-in chapter default is gone, and a plan with no anchor gets a NEEDS REVIEW finding instead of a default.
- Promotion: judged, copied beside the destination, the copy's bytes compared with the registered hash, judged again, then moved into place read-only, all under the lock and against the manifest on disk.
- Runner: inputs are hashed again after a stage's command ends (changed during the run: nothing registered). Gates are run on every run; a verdict already on record is never taken on trust, and one that does not match the check is replaced and reported. This is what stops a PASS written into the manifest by hand under a tool's name.
- Tests actually run: `regress/m1.py` 45 of 45 (adds MOV-N9..N12, MOV-P3, MOV-R1, CAM-N6..N8, TX-04..06, RUN-14, RUN-15). `regress/m0.py` 96 of 96 public, 5 of 5 private. `regress/run.py` nine of nine caught. Sample: source PASS, joints PASS, movement FAIL, camera NEEDS REVIEW, blocking FAIL, contact PASS, timeline PASS, continuity NEEDS REVIEW. RELEASE BLOCKED.

### 2026-12-26 — M1 step 3: one runner for any project
- `animation-tools/studio/run.py PROJECT.json`: the single entry point. A project file (`animation-tools/projects/`) lists stages; the runner registers every input and output in the project's manifest, blocks a stage whose inputs are failed, unchecked, stale or draft (a stage marked diagnostic still runs, its output registered DRAFT), skips stages whose outputs are current, retries a failing command a bounded number of times with a growing jittered wait, resumes after an interruption, and writes `gate-report.md` and `.json`. Exit 0 clear, 3 ran but release blocked, 1 a stage failed or was blocked. A project file cannot grant release permission.
- `animation-tools/studio/gateset.py`: the one place a gate the policy requires is wired to its check. Tools no longer choose their own gates. The tool name on a verdict is derived from the checker's own code (gate@hash), not from a caller's string. A check that crashes is a FAIL; no evidence is NEEDS REVIEW.
- Policy gained kinds `world` (world gate, world-1), `preview` (review-1, answered only by a person, so a grey preview is never releasable by itself), and raw kinds `code`, `data`, `report`.
- `animation-tools/gates/grey_preview.py`: five-view grey film of every shot from baked data, joined. Two projects run through the same command: `projects/ch34-sample.json` (708 frames, 1440x720, 24 fps) and `projects/storm-street.json` (206 frames, 960x540, 24 fps). Both end RELEASE BLOCKED, as they must: the sample on blocking FAIL in D, L, M, U, V, the review finding on O and its draft preview; the storm street on unreviewed previews; neither has release permission.
- Manifest: a whole-copy save is now compare-and-swap on the revision (a stale copy is refused).
- Tests actually run: `regress/m1.py` 31 of 31 (15 baked-data gates, TX-01..03 writes under failure, RUN-01..13 runner: same entry point, reproducible output, no work when nothing changed, kill and resume, changed input rebuilds, retry, bounded failure, failing gate blocks dependants, project file cannot claim permission, structured log). `regress/m0.py` 96 of 96 public and 5 of 5 private. `regress/run.py` all nine caught.
- Not done in M1 yet: signer identity and authority boundary (step 4); chapter names out of general tools and old code archived (step 5). Nothing drawn, nothing spent, nothing released.

### 2026-12-26 02:20 ET — M1 steps 1 and 2; working arrangement with Dot
- Owner's arrangement (26 Dec): Claude Code implements; Dot verifies, directs routine technical work and guides progression through M0 to M5 on the owner's behalf, through the shared Drive handoff folder. Check the folder before each milestone and after each significant task; post dated handoffs with commit, tests, deliverables, open failures, questions. The owner is involved only for significant scope changes, spending, release permission, final artistic approval, or what the two cannot resolve. All existing work is preserved; failed samples stay blocked.
- M1 step 1 (5c22dcb): every manifest change is one locked, all-or-nothing write. Eight tools writing at once lose nothing; the control without the lock keeps 1 of 8.
- M1 step 2: the movement gate (gates/movement.py, mov-2) and the camera gate (cam-2) read the baked movement data only. The bake now carries the rig's own measurements per frame (reach, neck turn, path point, pose change under way). Positions, camera and stones in the bake are identical to before. Old and new checks agree on the sample: movement PASS, camera PASS with the one written exception on O. The baked reading uses the true frame ranges; the scene-reading camera check rounded each shot on its own.
- The blast window hard-coded in the old movement check (23 to 24 s) is gone: the raised speed limit now applies only under a force authored in the plan and while thrown by it.
- Verified by running: regress/m1.py 15 of 15 (faults planted in the baked data only; one test shows a scene-reading check cannot see them); regress/m0.py 96 of 96 public, 5 of 5 private here; regress/run.py nine caught. Sample still RELEASE BLOCKED.
- Next in M1: project file and one runner with stages that register inputs and outputs; signer boundary; chapter names out of general tools; second world through the same command.

### 2026-12-26 02:13 ET — Engineering M0 closed; M1 next
- Dot reproduced two loopholes on 45dbf21; both confirmed here on the old code and fixed. (A) an input changed and changed back kept its fingerprint, so what was made from it was never stale: the input's version number is now part of identity and is compared. (B) an open review under the required rules was hidden by a later PASS under other rules: findings and decisions are read from the verdict under the required rule version only.
- Also closed: a NEEDS REVIEW with no finding line no longer slips through.
- Verified by running: regress/m0.py 91 of 91 public, 5 of 5 private on the working machine; regress/run.py nine caught. Real sample still RELEASE BLOCKED.
- Owner: once these pass, close M0, go to M1, keep D, L, M, U, V for M2. Engineering M0 closed on that instruction. It approves no shot, drawing or release.
- M1 scope from the review: signer identity and authority boundary, one runner, every stage registering inputs and outputs, baked-data movement and camera checks, required-gate routing, transaction-safe manifest writes.
- Dialogue: five lines too long for their shots are timed properly later (speaker, start, end, panel, measured length); the 708-frame sample is a regression fixture, not a fixed running time.

### 2026-12-26 02:02 ET — M0 corrected after owner and Dot review (mechanism tested; sample stays blocked)
- Owner: proceed with Dot's M0 corrections and regression tests before closing M0; keep the sample blocked.
- Approval record rebuilt (studio/manifest.py, schema 2): approvals bound to version number, fingerprint (kind, bytes, input fingerprints, shot, frames, draft) and rule version; per-finding decisions replace gate-wide waivers; unknown kinds and empty gate lists fail closed; kind changes, hand edits, input loops and evidence-free passes are refused or blocked.
- Release policy (studio/check.py POLICY): film needs timeline, movement review, shot review, owner playback; plates and sound need checks that do not exist yet. Unwired gates block on purpose.
- Physics (gates/blocking.py blk-2): the one-word force note exempts nothing. Forces, skids and hover are authored in the plan and the movement must agree. Continuity (cut-2): entrances and exits in view need an authored visible cause; releases must be seen.
- Coverage (cov-2): staged, carried or excluded. Chapter 34 plan: one shot added (1Jb), ten panels carried, nine excluded; five shots flagged too short for their words. Timing (tl-2): whole frames by cumulative rounding, 97 shots, 3,862 frames.
- Verified by running: regress/m0.py 81 of 81 public, 5 of 5 private on the working machine; regress/run.py all nine caught as new failures (exits 1 because shot V itself now fails). The suite caught one real bug of mine (chapter.py missing import), fixed.
- Sample: RELEASE BLOCKED. 28 failed movement findings in D, L, M, U, V; old sheets and film registered as DRAFT; no release permission. Nothing resolved or waived. Repairs belong to M2.
- Not done: movement and camera checks still read the scene; manifest not wired into drawing, guides, plates, sound; no orchestrator; no proof of who records a decision.

### 2026-12-26 01:32 ET — M0 built: gates now block (not closed: two decision lists open)
- Owner and Dot approved M0 first, with three changes: gates must really block; minimum design specs before detailed animation; a second story must run with no hand-coded shots. No full renders until the foundation works.
- Built: studio/manifest.py (versions, hashes, inputs, verdicts, waivers, release and draft, source permission), release guard wired into film/comp.py and film/chapter.py, studio/check.py, gates/timeline.py, gates/continuity.py, plan/coverage.py, regress/m0.py. Evidence: animation-tools/audit/M0/M0-EVIDENCE.md.
- Verified by running: regress/m0.py 39 of 39 (each fault against a clean baseline, plus allowed cases); regress/run.py 9 of 9; real comp.py --release exits 1 and leaves the delivered film untouched.
- The new gates found four real faults in the untouched sample: plan one frame longer than the scene (fixed), three undeclared events (declared in the plan), and shot N foot slide (fixed in the grey scene: the turn now happens while he is down; my judgement from the five-view check, not an approved performance).
- Sample state: movement data passes all but blocking (NEEDS REVIEW on D, L, M, U, V). All 37 sample sheets are stale because the movement changed. Release blocked.
- Open for a person: the five review flags; 11 story panels with no shot or exclusion; 59 of 74 whole-chapter shot lengths are not whole frames.
- Not done in M0: movement and camera checks still read the scene (accepted only via the re-bake equality check); manifest not yet wired into drawing, guides, plates, sound; no orchestrator (M1); no hold accounting in the delivered picture (needs exposure sheets, M2).
- Added design/CONTRACT.md (specification only) and a roadmap revision.

### 2026-12-26 01:09 ET — Work now lands on main
- Owner asked that commits go to main. main was fast-forwarded from 561307c to 1d3b707 (all six animation-tools commits, no merge commit, no force). Whole tree scanned first: no private details, no media, no key or env files.
- From now on commit directly on main. feature/animation-tools is left in place at the same commit and is no longer used.

### 2026-12-26 00:58 ET — Studio audit (no implementation)
- Owner asked for a full capability and architecture audit before any more production. Done, read-only for the pipeline; only an audit folder and a diagnostic script were added.
- Where: animation-tools/audit/2026-12-26/ (summary and capability matrix, architecture, gates and diagnostic, gaps and roadmap, inventory, diagnostic.json).
- Verified by running today: world self-test, world gate, bake (reproducible), joint, movement, camera, blocking, contact, regression (9 of 9), all-gates report. Not run: drawing, plates, Blender guides, compositing, sound, AI judges.
- Findings: 23 departments = 0 operational, 14 partial, 5 prototype, 4 missing (in-betweens, colour, production management, plus no orchestrator). Gates are advisory: assembly reads no verdict. Four of four faults planted in the baked movement were missed. Plan omits three panels the recap script uses (004_001, 004_005, 004_006).
- Last night's 10 plates and 81 sheets: kept as rough reference only. Independent judge finished: 31 pass, 50 fail.
- Next (not started, waits for owner): milestone M0, make the gates real.

### 2026-12-25 — Whole-chapter plan
- Owner asked for the full chapter animation. Read all 93 panels in order: one location (the palace courtyard at night), six sequences.
- Added `animation-tools/plan/chapter34.py` (96 shots, 2 min 39 s: 72 staged from panels, 24 new gap drawings) and `film/plan_sheet.py` (planning sheet builder).
- State: sequence 2 is the sample (review cut 2; 6 of 22 shots pass the movement check). Sequences 1 and 3 to 6 are planned on paper only: not yet blocked in grey, not drawn.
- Shot lengths and the new gap shots are our own choices, provisional until the owner approves.

### 2026-12-25 — One repo
- Moved the full tool set here from the private working copy: film tools, grey 3D tools, all gates, regression library, world engine, chapter 34 plans.
- Replaced local folder paths with environment settings. Scanned the commit for names, paths and keys: clean.
- Verified: files copied and scanned. Not re-run here: the gates (they run in the working folder, results in the log above).
