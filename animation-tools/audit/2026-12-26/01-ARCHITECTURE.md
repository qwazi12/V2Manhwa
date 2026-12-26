# Architecture: as it is, as it should be, dependencies, data contracts, performance

## AS-IS (verified by execution today unless marked)
```mermaid
flowchart TD
  SRC[(Recap project folder<br/>crops, pages, audio)] --> AN[analyse_chapter.py<br/>Codex vision]
  AN --> REC[(records/*.json<br/>87 panels)]
  REC --> MS[make_sheets.py] & MC[make_characters.py] & AR[world/asset_register.py]
  MC --> CS[(22 character collages)]
  AR --> AS[(assets.json, 128 assets)]
  AS -. nothing reads it .-> X1[ ]
  H1{{Claude types:<br/>world_ch34.py}} --> WE[world/engine.py + qa.py]
  H2{{Claude types:<br/>scene34.py, shots34.py}} --> BK[grey3d/bake.py]
  WE -->|loose stones only| BK
  BK --> BJ[(bake.json<br/>708 frames, all joints, camera)]
  H2 --> C3[check3d.py] & CG[camera_gate.py]
  BJ --> JC[joint_check.py] & BL[gates/blocking.py] & IC[gates/interaction_check.py] & RG[regress/run.py]
  BJ --> GD[film/sheets.py guide<br/>Blender]
  GD --> GU[(pose guides + cell windows)]
  H3{{Claude types:<br/>jobs.py briefs}} --> DR[film/sheets.py draw<br/>Codex image tool]
  GU --> DR
  CS -. by hand-picked crops in film/refs .-> DR
  DR --> SH[(sheets, 6 drawings each)]
  SH --> SG[sheet_gate.py + repair.py<br/>AI judge]
  BJ --> PL[film/plates.py] --> PT[(painted plates)]
  SH --> CP[film/comp.py]
  PT --> CP
  BJ --> CP
  CP --> FM[(film-silent.mp4)]
  BJ --> SD[film/sound.py] --> WV[(sound.wav)]
  FM --> SQ[sequence_gate.py, shot_gate.py<br/>AI judge] --> RA[gates/run_all.py<br/>report only]
  JC & C3 & CG & BL & IC & RG --> RA
  SG -. verdict not read .-> CP
  RA -. BLOCKED does not stop anything .-> FM
```
Dashed lines are the breaks: the asset library feeds nothing, character sheets reach the drawing step only through crops Claude picked by hand, and no verdict gates assembly.

Second, parallel route added last night (`film/chapter.py`): plan rows → 10 plates from text → 81 six-drawing sheets from panels → AI judge → rough cut. It bypasses world, rig, bake, layout and every deterministic check. It is kept as rough reference only.

### One job traced (the catch, shot V)
`scene34.py` hero path and pose keys → `bake.py` → frames 617 to 647 of `bake.json` → `interaction_check.py` reads `meet=[(hero,Rhand),(younghoon,neck)]` from `shots34.py` and reports INT-01..05 PASS → `blocking.py` reports NEEDS REVIEW (foot drag 0.070 m and 0.058 m) → `sheets.py guide` renders poses at 12 times listed in `jobs.py` → `sheets.py draw` → `sheet_gate.py`: V_pair1 PASS, V_pair2 FAIL → `repair.py` three rounds, first version kept, still FAIL → `comp.py` used it anyway → `sequence_gate.py` on the film: FAIL. The chain ran end to end; the failing drawing was never stopped.

### Who decides what
| Kind | Where |
|---|---|
| Deterministic arithmetic | world engine, rig, bake, camera path, joint, movement, blocking, contact, regression, compositing, sound |
| Simulation | loose stones and wind in the world engine only |
| AI reading | panel analysis, sheet gate, sequence gate, shot gate, judge |
| AI image generation | plates, every drawing |
| Human (Claude) | world file, scene, shot plan, cameras, pose keys, drawing briefs, reference picks, running order, keep-or-redo decisions |

### Orchestration
There is none. Stages were run by hand or by one-off shell scripts (`second.sh` to `fifth.sh`). Parallelism is a thread pool of 5 to 8 inside single scripts. A failed Codex call raises and that item is skipped; there is no retry, no resume record beyond "file exists", and no isolation between a failed stage and the next.

### Persistent state
- Positions, facing, contact: held in `bake.json`, consistent by construction within the sample.
- Character appearance: text descriptions in `jobs.py` / `chapter.py` plus reference crops. No identity ID links a drawing to a design version.
- Environment damage, light, weather: in the world file for the sample; not connected to the painted plates.

## TO-BE
```mermaid
flowchart TD
  M[(Production manifest<br/>one record per artifact:<br/>id, version, hash, inputs, gate verdict, approval)]
  O[Orchestrator<br/>runs stages by dependency,<br/>retries, resumes, refuses blocked inputs]
  O <--> M
  subgraph Pre-production
   I[1 Intake + provenance] --> S[2 Screenplay + coverage check] --> D[3-4 Design: turnarounds, expressions, colour models] --> A[5 Asset library]
   S --> W[6 World file + map]
  end
  subgraph Movement first
   W --> SB[7-8 Storyboard + camera plan] --> L[9 Layout] --> R[10 Rigs: people, props, creatures] --> PV[11 Previs bake at fine time steps] --> PH[12 Physics + contact gates]
  end
  subgraph Drawing
   PH --> K[13 Keys + exposure sheet] --> SV[14 Supervision] --> IB[15 In-betweens to cadence] --> CL[17 Colour check against models]
   L --> BG[16 Backgrounds from layout + world state]
   PH --> FX[18 Effects]
  end
  subgraph Finish
   CL & BG & FX --> CO[19 Compositing] --> ED[20 Edit + sound] --> QA[21 Full review at 24 fps + regression] --> EX[22 Video, contact sheets, layered export]
  end
  D --> K
  A --> L
  O -. every arrow passes through the manifest:<br/>no PASS + matching hash, no hand-off .-> QA
```
The change is the manifest and the orchestrator. Most stage tools already exist in some form; what is missing is that every hand-off is recorded and enforced.

## Dependency graph (what each stage needs before it can start)
| Stage | Needs |
|---|---|
| Panel analysis | crops, cast description |
| Character sheets, asset register | panel records |
| World file | panel records, asset register (today: typed by hand) |
| Shot plan, camera | screenplay, world |
| Scene (paths, poses) | shot plan, world, rig |
| Bake | scene, shot plan, world |
| Joint, blocking, contact, regression | bake (+ shot plan for contacts) |
| Movement check, camera gate | scene and shot plan modules directly, not the bake |
| Guides | bake, Blender |
| Drawings | guides, briefs, references |
| Plates | bake cameras (sample) |
| Composite | bake, cells, plates |
| Sound | bake, recap audio |
| Sequence and shot gates | composite |

## Data contracts
| Data | Format today | Survives the hand-off? |
|---|---|---|
| Panel record | `SCHEMA.py`, JSON schema enforced on the Codex reply | yes |
| Character identity | free text name at the start of a record; `cast-*.json` levels | weak: matched by name prefix, no ID |
| Asset ID | `assets.json` | not consumed by anything |
| World coordinates | metres, x right, y up, z away, stated in every header | yes, one system |
| Camera path | `cam=(eye, look, fov, roll)`, `to=`, `over=` in the shot plan; baked per frame | yes |
| Poses, joints | `bake.json` frames: `t, n, J[who][joint]=[x,y,z]` | yes; but `check3d.py` and `camera_gate.py` read the scene module instead, so a bake can differ from what they checked |
| Contacts | `meet=[(who,hand),(other,joint)]` on the shot where contact is made | only for that shot: a hold that continues into the next shot is not tracked |
| Timing | times typed into `shots34.py`, `jobs.py`, `plan/chapter34.py` separately | no single source; whole-chapter cut is 3,820 frames against a plan of 3,826 |
| Drawings | PNG sheet, cut into six cells; window per cell in `guides/NAME.json` | yes for placement |
| Exposures (which drawing on which frame) | computed inside `comp.py` | not stored anywhere |
| Approvals | `gate/NAME.json` with a file hash (sample sheets); no hash in `chapter.py` verdicts | not read by assembly |

## Performance
**Measured**
| Step | Measured |
|---|---|
| Bake, 708 frames | 3.9 s |
| Joint, movement, camera, blocking, contact, regression | 0.4, 0.8, 0.9, 2.9, 0.1, 3.1 s |
| All gates report | 8.1 s |
| Composite 708 frames | 51 s (earlier run) |
| 10 background plates | about 5 minutes wall time, 2 then 8 in parallel |
| 81 six-drawing sheets | 41 minutes wall time, 8 in parallel (about 4 minutes each) |
| AI judge of 81 sheets | 3 minutes spread of finish times, 8 in parallel |
| Storage | 2.0 GB working folder; 5.7 MB bake; 18 MB sample film; 58 MB rough cut |
| Human authoring for the 29.5 s sample | about 1.5 days of sessions (from the project log, not timed) |
| Model cost | not measured: drawings go through the Codex subscription; no per-call price recorded |

**Projected (not measured)**: at 12 drawings a second with six drawings a sheet, drawing calls needed are seconds × 2 per animated layer.
| Length | Sheets (one layer) | Drawing wall time at 8 parallel, 4 min each | Checks |
|---|---|---|---|
| 21 s | 42 | about 25 minutes | seconds |
| 5 minutes | 600 | about 5 hours | under a minute |
| 22 minute episode | 2,640 | about 22 hours | minutes |
These assume one pass with no repairs. Last night 62 percent of sheets failed the judge, and repairs have not converged for contact shots, so real figures are several times higher until that is fixed. The bottleneck is not compute. It is hand authoring of scenes and the failure rate of drawings.

## Maintainability findings
- Chapter-specific names inside general tools: `shots34`/`scene34` imported (or used as the default) by `comp.py`, `sheets.py`, `sound.py`, `story_sheet.py`, `interaction_check.py`, `run_all.py`; T0 = 10.2 typed in three files.
- Three generations of gates overlap: `gate/` (plan gate, image gate, lock), `film/*_gate.py`, `gates/`. The lock (`gate/lock.py`) is used only by the first shot test.
- Two drawing routes (`sheets.py` + `jobs.py`, and `chapter.py`) with different rules and no shared library.
- One-off files still in the tree: `film/fix*.py`, `grey3d/fix*.py`, `second.sh` to `fifth.sh`, `shot-test-01/`, `scene34_v1.py`, `third.py`.
- Tests: only `gate/test_plan_gate.py`, `world/test_world.py` and `regress/run.py`. No tests for rig, bake, camera path, compositing, sound or any drawing tool.
- `gates/run_all.py` copies one sequence-gate verdict into seven rows, so its table overstates failures.
