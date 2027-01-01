# Studio-wide gate inventory (code-only)

Frozen revision: `b8a0cc7b96b088d230afef1b53145f5cb98db71e`. Read-only audit command: `PYTHONPATH=.:studio:regress python3 studio/active_gate_audit.py --json` from animation-tools. No media or providers invoked. Raw report SHA-256: `095c29849b0a406f4b458e85063522cfc1eaf7428ed88da13cfced9555ffc872`. Audit disposition **BLOCKED** (process exit 1 by design).

| Policy route classification | Count |
|---|---:|
| MACHINE | 480 |
| SIGNER | 102 |
| MISSING_ROUTE | 52 |

| Evidence disposition | Count |
|---|---:|
| TEST_METADATA_GAP | 123 |
| SIGNER_REQUIRED | 102 |
| DEFERRED_CURRENT_EVIDENCE | 357 |
| MISSING_ROUTE | 52 |

Zero missing callback source-closure/mapping module errors, zero unused callback routes. The 52 intentionally listed absent/legacy conditional routes are not passed. No authorized current production test result is implied.

## Distinct mapped rule identities by implementing code department

These are 773 distinct rule/checker identities, mapped across 480 machine routes (934 rule-to-route mappings). They are not 773 passing unit tests or a promise that every input is supported. The rule definitions operate on the typed project, actor, prop, world, image, sound, timeline or release scope; there is no sample/chapter whitelist. See the individual checker and actual regression controls for exact applicability and limits.

| Code department | Distinct rules |
|---|---:|
| `gates/` | 146 |
| `render/` | 146 |
| `world/` | 129 |
| `finish/` | 104 |
| `motion/` | 72 |
| `assets/` | 50 |
| `studio/` | 35 |
| `film/` | 22 |
| `character/` | 21 |
| `plan/` | 16 |
| `grey3d/` | 15 |
| `series/` | 12 |
| `narration/` | 5 |

## What the audit proves and does not prove

- It maps policy routes to concrete current checker code and named controls/faults. Missing control metadata, stale/absent evidence and signer-required roles remain visible.
- A rule mapped to an actual function is not a verified production outcome. Multiple rules can apply to one artifact and repeat across actor/shot/frame/rate scopes.
- Exact source/approval and unknown world, anatomy, visual or acoustic evidence remain held; numbered regression successes cannot waive missing source permission or failures.
- Production art, physical calibration, actual independent frame/audio review, actual rendering and owner release remain held. No sample or chapter render was made.
