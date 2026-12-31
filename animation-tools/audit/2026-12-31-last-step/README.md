# Audit: The Last Step (24, 48 and 60 fps)

Audited code: commit `109178e` (branch `hybrid-pipeline`). Original studio: main at `60dae44`. No picture or video was made for this audit. The three videos are unchanged (hashes in [file-manifest.json](file-manifest.json)).

## The answer

1. **Did the sample follow our production system? No.** It came from a separate pipeline written for this one scene (`hybrid/last_step/`). It never called `studio/run.py`, and no original gate ran while it was made. The only original code used was the `ask()` helper in `gate/common.py`, called in a way that skipped the drawing gates around it.
2. **Can every decision be traced? No.** The receipt records only times and the hashes of the three videos. Rebuilding shows that movement, sound and art parts come out byte-identical, and the scene files match except for file paths. Nothing recorded at the time ties the videos to those inputs. The exact image model was not recorded.
3. **Can it do another story? No.** The feet, cameras, faces, hair, grip times and picture cut-outs are typed in for this scene. A new chapter would need all of it written again.
4. **Would our studio have stopped it? Yes.** Put through `studio/run.py` afterwards, the 24 fps film is **BLOCKED** ([runner result](#original-studio-on-this-sample)).

Other files: [COMPONENTS.md](COMPONENTS.md) every component · [RULES.md](RULES.md) every rule · [HISTORY.md](HISTORY.md) stages, tools, cost · [ERRORS.md](ERRORS.md) faults and false passes · [ROADMAP.md](ROADMAP.md) fixes and acceptance tests.

## The studio we built

Solid = connected to the runner. Dashed = built and tested, but not connected.

```mermaid
flowchart TD
  CH[Chapter panels and script] --> IN[series: intake, registry, shot seed]
  IN -.->|camera, timing and action left blank: a person fills them| PL[Shot plan]
  PL --> RUN{{studio/run.py: hashes inputs, blocks failed or stale work}}
  RUN --> COV[Plan gates: coverage, frames]
  COV --> BAKE[grey3d: movement and camera]
  BAKE --> G[Bake gates: joints, movement, camera, blocking, contact, timeline, continuity, actors, composition]
  G -->|fail| STOP[Blocked]
  G --> FILM[Film: timeline gate, owner playback]
  FILM --> REL[Owner-signed release]
  DES[design: model sheets, provenance] -.-> DRAW[gate/draw.py and art_worker]
  G -.-> GUIDE[guides] -.-> DRAW -.-> CEL[exposure, layers, assemble] -.-> FILM
  AIR[world/air: wind, hair, cloth, leaves] -.-> CEL
  QA[observer, sequence and shot judges] -.-> FILM
```

## What actually ran (AS-IS)

```mermaid
flowchart TD
  T[Typed story] --> C[Claude wrote choreography, shots and drawing orders by hand]
  C --> D[draw.py: 13 image orders to Codex, DRAFT sheets as reference]
  C --> M[move.py: 2,401 samples at 240 a second]
  D --> A[art.py: cut-outs]
  M --> B[stage3d.py: Blender grey preview and camera]
  M --> SND[sound.py]
  A --> DR[dress.py: bends the cut-outs over the skeleton]
  B --> DR
  DR --> BS[Bloodshot: 24, 48, 60 fps]
  BS --> FF[FFmpeg adds sound]
  SND --> FF
  FF --> K[check.py: 11 new checks]
  K --> V[Three videos, DRAFT]
  C -->|about 18 look-and-edit rounds| DR
  ST[studio/run.py, original gates, approvals] -. never called .- K
```

## Proposed (TO-BE)

Bloodshot is one rendering department. Everything else stays.

```mermaid
flowchart TD
  S1[Chapter panels] --> IN[series intake and seed]
  S2[Typed story] --> PLN[NEW planner: beats, shots, actions, actor states]
  IN --> PLN
  PLN --> RUN{{studio/run.py and manifest}}
  RUN --> PG[Plan gates]
  PG --> MO[Movement and camera from plan actions]
  MO --> BG[Original bake gates plus slide, turn, grip rules]
  BG -->|pass| GU[Guides]
  DS[Approved design set] --> AW[Drawing worker behind the plan and image gates]
  GU --> AW
  AW --> EX[Exposure and layers]
  AI[Wind, hair, cloth, leaves] --> EX
  EX --> R[Bloodshot render stage]
  SO[Sound stage] --> AS[Assemble]
  R --> AS
  AS --> FG[Film gates: file, sequence, shot, sound]
  FG -->|pass| OW[Owner playback and signature]
  BG -->|fail: named shot and frames| MO
  FG -->|fail: named layer| AW
```

## Original studio on this sample

The movement was converted by [adapter.py](adapter.py) without changing it. Converting needed stand-ins (depth, floor height, a minimal rig report), and [plan.py](plan.py) is a plan reconstructed afterwards.

| Runner stage | Result |
|---|---|
| inputs | registered, 3 files |
| bake | made; source and timeline PASS; joints, movement, camera, blocking, contact, continuity, actors FAIL; composition needs review |
| film | **BLOCKED** |
| release | **BLOCKED** |

Not all of these failures are real faults. The continuity failure and the "0.35 m" contact failure come from the adapter's stand-in depth, and disappear when both hands are put at the same depth. The "through the floor" failures are a character hanging over the broken edge, which the gate cannot represent. The confirmed ones are in [ERRORS.md](ERRORS.md). Only the 24 fps version went through the runner; the movement gates were run at all three rates.

The studio itself still works: its public suites were run again on clean code, 526 passed, 11 skipped (private files not present).

## A different chapter tomorrow

- **Last Step code:** nothing usable without rewriting it.
- **Original studio:** chapter 34, with its existing panel records, gives 76 draft shots from 84 panels (6 more panels carried, 3 excluded). For every shot, `camera, move, angle, duration, beat, why` are blank, and no figure was matched to a named character in this run (no cast file was given). Without panel records it gives 0 shots. It cannot read a typed story at all.

## Not proven

- **That the studio can drive the next sample from a story input.** It cannot today: the planner and the drawing, layer, render and sound stages are missing or unconnected. The roadmap defines the test.
- Which image model drew the art.
- Claude's own usage cost for the session.
