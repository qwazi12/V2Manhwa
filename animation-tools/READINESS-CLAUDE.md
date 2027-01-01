# Studio readiness checklist (integration QA lane)

Measured on `dot/studio-integration` at e35e2872 by `python3 studio/integration_audit.py` and the suites listed at the end.
Re-measured after a second local rebase onto 936f4a23: every finding is unchanged; the runner there has 195 worker files
and 366 modes, 531 routed gates, and 100 of 702 test files are unregistered. Figures below are the e35e2872 ones.
This file makes no readiness claim. A green suite here proves the code paths named, on synthetic text data, and nothing about
pictures, sound, film or any approval. The shared checkpoint `CLAUDE-CHECKPOINT.md` was read; its file-ownership list is why
every defect below is a proposal in `studio/integration_PENDING_FIXES.md` and not an edit.

## The one command

There is one runner and one front door, and they are not yet one command.

- Runner: `python3 studio/run.py PROJECT.json [--out DIR] [--release FILE_ID DEST]`. It runs every declared stage in
  dependency order, re-runs gates, and is the only place the release guard and promotion run. It executes whatever the
  project file declares; it does not decide what a story needs. 187 worker files, 358 coordinator modes.
- Front door: `python3 studio/studio_app.py SUBCOMMAND`: `prepare` (story to pinned project), `run-data`, `compose`,
  `run-composed-data`, `next-metadata`, `status`, `desk`, `retake`, `prepare-media`, `run-production`, plus review and
  work-order subcommands.
- What `prepare` produces from a bare story: three stages (registered source, source normalization, capability report) and
  a list of holds for everything else. Every executable stage it writes is diagnostic.
- What the front door can add by itself: `next-metadata` can declare 39 of the 358 modes. For a two-person wordless
  kitchen story with supplied characters it added nothing and reported 14 roles waiting on source or review, 3 waiting on
  dependencies and 103 needing an exact work order or a hand-written stage; for a one-person spoken mountain chapter
  18 / 3 / 102; with generated native characters about 1,700 roles, of which about 1,570 need a work order.
- What it cannot do today:
  1. `prepare` then `run-data` is refused for every unsigned story (pending fix F1, must fix).
  2. No front-door call reaches release; only `run.py --release` does (F2).
  3. One required planning role, `chapter-coverage`, cannot be declared by the department graph (F3).
  4. Departments are not ordered as a pipeline. The contract orders roles, not departments: 136 department pairs depend
     on each other in both directions (for example world and layout, visual-qc and drawing). Order is enforced per role by
     the runner's `needs`, which is correct, but "run department N after N-1" is not a thing the studio can do.

So: one command can execute a fully declared project in dependency order and block release correctly. No command yet takes
an arbitrary story to a fully declared project; between the two sit signed sources, reviews and exact work orders, most of
which are legitimately owed by people and some of which are missing automation.

## Departments

Fullest profile: chapter package, spoken, local sound effects, generated native characters, Bloodshot render, two people,
three frame rates. Smallest: typed text, wordless, procedural sound, supplied characters, one person.
"automatic" = the front door can declare the stage itself. "work order" = the department graph can declare it, but only
from an exact hand-authored request. "manual stage" = a worker exists but only a hand-written project stage reaches it.
"kind only" = the contract binds the role by output kind and names no worker. "owed input" = a source or supplied file.
Gate counts are gate obligations summed over the department's roles: machine (routed to a checker), person (owner or
reviewer signature), held (deliberately not built; nothing of that kind can be released).

| Department | Entry roles (fullest profile) | Roles: fullest / smallest | How the one command reaches them (fullest) | Gates owed (fullest): machine / person / held | Worker files named, present |
|---|---|---|---|---|---|
| intake | none required | 27 / 7 | 11 owed input, 7 optional, 4 automatic, 4 work order, 1 manual stage | 12 / 0 / 0 | 6, 6 |
| planning | reading-comparison | 11 / 9 | 4 work order, 3 automatic, 2 optional, 1 not declarable, 1 manual stage | 10 / 0 / 0 | 8, 8 |
| character-design | design-tool-provider-executable, design-tool-provider-config, design-tool-provider-command | 1490 / 5 | 1327 work order, 96 owed input, 59 kind only, 8 manual stage | 1380 / 143 / 0 | 17, 17 |
| layout | metric-source-work-order | 63 / 15 | 38 work order, 11 owed input, 8 optional, 6 automatic | 52 / 16 / 0 | 10, 10 |
| motion | none required | 37 / 1 | 35 optional, 1 owed input, 1 automatic | 41 / 4 / 2 | 21, 21 |
| animation | exposure | 1 / 1 | 1 manual stage | 1 / 0 / 0 | 1, 1 |
| camera | camera | 1 / 1 | 1 automatic | 1 / 0 / 0 | 1, 1 |
| world | world-source-evidence, actor-visibility, source-continuity-requirements | 75 / 28 | 40 optional, 19 automatic, 10 owed input, 5 manual stage, 1 work order | 59 / 2 / 7 | 25, 25 |
| background | background-layout-authoring, environment-tool-provider-command, environment-tool-provider-model | 35 / 8 | 15 kind only, 14 work order, 3 optional, 2 manual stage, 1 automatic | 38 / 16 / 0 | 11, 11 |
| drawing | art-provider-executable, art-provider-config, art-provider-command | 32 / 32 | 20 kind only, 7 work order, 2 owed input, 2 manual stage, 1 optional | 29 / 12 / 0 | 5, 5 |
| effects | none required | 4 / 0 | 4 optional | 2 / 0 / 0 | 2, 2 |
| lighting | none required | 2 / 1 | 2 optional | 3 / 2 / 0 | 2, 2 |
| render | render-request | 13 / 10 | 8 work order, 2 optional, 2 owed input, 1 automatic | 15 / 3 / 0 | 8, 8 |
| compositing | picture, native-raster-plan, actor-raster | 10 / 10 | 5 optional, 3 work order, 2 manual stage | 16 / 4 / 0 | 4, 4 |
| sound | audio-intent, sound-plan | 19 / 5 | 7 optional, 5 owed input, 5 work order, 2 manual stage | 18 / 3 / 0 | 10, 10 |
| visual-qc | preview-alignment@24:physical, preview-alignment@24:drawing, preview-alignment@48:physical | 62 / 25 | 37 work order, 23 optional, 2 owed input | 75 / 21 / 0 | 18, 18 |
| quality | native-obligation-intent | 6 / 11 | 5 optional, 1 work order | 6 / 7 / 0 | 4, 4 |
| final | mux-intent@24, mux-intent@48, mux-intent@60 | 6 / 6 | 6 work order | 15 / 6 / 0 | 1, 1 |

The optical render profile replaces `final` with a `finishing` department of 6 work-order roles.
Every worker file a role names exists; every coordinator mode a role expects is known to the runner; every role's
department is a declared department; every output kind has policy gates. Across all 52 valid profile combinations there is
no policy gate without either a routed checker, a named human signer or an explicit hold.

### What is proven, what is owed, what blocks

| Department | Reachable from the one command | Proven by code tests here | Still owed (not a defect) | Concrete blockers |
|---|---|---|---|---|
| intake | partial: registration and normalization automatic | pinned source accepted, changed source refused, tampered graph refused, in two unrelated stories | owner signature on each source; chapter pages and reading for chapter packages | F1 stops the run before normalization |
| planning | partial | a changed story re-runs every dependent stage | reviewed reading, narration timing review | `chapter-coverage` not declarable (F3) |
| character-design | work orders only for generated characters | contract scales with cast size, not with sample names | owner art approval, provider authorization, reference art | about 1,300 work-order roles per two-person story have no automatic composer |
| layout | partial | none beyond the contract tables | metric sources, owner layout review | work orders |
| motion | automatic for the base role; all else optional | none beyond the contract tables | measured source authority for jumps, turns, seats | held gates: seat-cycle-proof and elevated-step-proof source authority; F5 rows for jump and turn authority |
| animation, camera | manual stage / automatic | none beyond the contract tables | none listed | `exposure` needs a hand-written stage |
| world | mostly automatic | none beyond the contract tables | source continuity evidence | held gates: precipitation (4), source-continuity native proof, continuity-world-compile native visual proof, prop-continuity production |
| background | work orders; 15 roles bound by kind only | none beyond the contract tables | owner environment art approval, provider authorization | held gate: background-projection-preflight actual raster (16 profiles need it); supplied-background modes are in the runner but no contract role uses them yet |
| drawing | work orders; 20 roles bound by kind only | a machine PASS on an unsigned design sheet still blocks its consumer | owner art approval, art provider authorization and billing records | none in code found |
| effects, lighting | optional only | none | owner review where used | native effect and optical modes exist in the runner but no contract role uses them |
| render | work orders | none here (no renderer may be invoked) | approved media run, isolated backend guard | receipt-binding rows in F4 for observed-render and preview media |
| compositing | work orders and manual stages | none here | observer deliveries, independent masks | F5 rows for the three native observation roles |
| sound | work orders | the spoken story's narration branch is not re-run by a picture-side retake | listening review, rights documents, voice sources | F5 row for local sound-effect sources; F4 rows for sound-master and sound-stems |
| visual-qc, quality | work orders | diagnostic consumer of a failed input runs only as a draft and never clears release | independent observations, reviewer signatures | none in code found |
| final / finishing | work orders; release only through `run.py --release` | the release guard refuses on stale, failed, draft, unsigned and unwitnessed records; a non-film target is refused before any stage runs | owner playback signature, decoded-film checks on a real master | F2; F8 |

## Stale, failed and retake behaviour (observed, real runner)

`regress/studio_integration_stale_retake.py`, two stories, text fixtures, the real `run.run` and `manifest.guard`:

- A changed unit source makes that unit and everything made from it STALE INPUT; the release guard raises; on the next run
  only that unit, the composite and the final re-run. The plan and the sibling unit stay CURRENT with the same version,
  hash and fingerprint. In the spoken story the narration and voice branch also stays CURRENT.
- A changed story re-runs every dependent stage.
- A failed command marks its stage FAILED and every dependent BLOCKED ("did not complete"); the previous final is not
  overwritten; after the fix only the failed branch re-runs.
- A failed gate on a design sheet blocks the stages that consume it while unrelated stages still run. The paired valid
  sheet passes its machine gate and its consumer is still BLOCKED because the human design gate has no verdict.
- A diagnostic consumer of a failed input runs only as a draft; release stays blocked.

Limit: this proves the runner's generic mechanism on a nine-stage synthetic graph. It does not exercise the real
department workers; per-department scoped-retake behaviour rests on each department's own suites.

## Adaptive behaviour

No sample-story name, cast id, prop id or shot id occurs in the runner, contract, policy, gate routing, registry or
department graph. The contract was evaluated for arbitrary cast ids in all 52 profiles with identical structure.
Eleven unfenced production-path files still name the sample stories (F6); ten are real, one is a generic word.

## Tests run on e35e2872

| Command | Result | Time |
|---|---|---|
| `python3 studio/integration_audit.py` | exit 1 by design: 9 unresolved finding groups | 8 s |
| `python3 regress/studio_integration_audit.py` | 10 tests, OK | 22 s |
| `python3 regress/studio_integration_source_pairs.py` | 8 tests, OK, 1 expected failure (F1) | 4 s |
| `python3 regress/studio_integration_stale_retake.py` | 5 tests, OK | 8 min (7 min when run alone) |
| `python3 regress/studio_app.py` (existing) | 8 tests, 2 errors: defect F1 | 3 s |
| the same suite against F1's one-line patch held in memory | 8 tests, OK | about 4 min |
| `python3 regress/next_metadata.py` (existing) | 4 tests, OK | 1 s |
| `python3 studio/active_gate_audit.py --json` (existing, at ea4f72ae) | exit 1 by design: 663 policy pairs; 370 deferred to current evidence, 130 test-metadata gaps, 111 signer required, 52 holds; no module errors, no unused routes | 1 min |

Not run: the other registered suites (several hundred), any renderer, encoder, provider or media tool.

## Remaining work for this lane

1. F1 to F9 need their owners. F1 first: until it lands no new story runs through the front door.
2. Paired absent/present contract tests for the seven optional roles in F5, with each department's fixtures.
3. One look per mode in F4.
4. A front-door composer for work-order roles is the largest distance between "one command" and today's studio. Whether
   that is to be automated or stays a person's work order is an owner decision, not a defect.
