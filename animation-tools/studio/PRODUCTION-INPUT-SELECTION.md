# Necessary runner input-selection and guard boundary

The stage contract demonstrates a concrete blocked integration, not a new
worker. Native motion/guide stages can co-produce numeric results and receipts;
sound-worker produces effects, voice, mix, report, soundtrack as one atomic
attempt. Final mux/decoded gates require exact named roles and reject all
unrelated non-code parents. Stage-wide needs currently expands every sibling,
which is not the same as a selected direct data-input set.

## Proposed exact interface

Keep stage needs as the ordering and dependency guard graph. Add optional
inputs: ["artifact-id", ...] on command stages. When absent, preserve the
legacy all-sibling input behavior. When present, require a unique exact subset
of actual outputs/given/source IDs from declared direct needs; every need
must contribute at least one selected artifact. Code closure remains the
runner's independently discovered and registered direct code input. Do not
accept undeclared IDs, an unrelated artifact, hidden source path or duplicate.
Never relabel evidence as code to satisfy exact role gates.

For example, a mux intent selects motion, shot-plan, render request,
candidate, rendered evidence, sound plan, sound-worker report, sound master
and **mix.wav** specifically. Effects/voice/soundtrack sibling outputs and
motion diagnostic receipt are not additional direct media roles. They are
not silently ignored as guards.

## Preserve all guards and evidence

For each declared dependency, re-witness actual current gates for the entire
producer stage's outputs and ancestry, including unselected siblings. Normal
work cannot proceed on a failed, stale, unmeasured or missing guard; the
existing explicit diagnostic exception stays draft-only. If a sibling cannot
be a production guard, split it into a separate diagnostic stage, not a
selection loophole.

The selected direct input snapshot and the full required guard snapshot are
different sets. Exact role-specific gate helpers (parent, typed direct role
selectors, mux roles) see only direct selected input refs + registered code.
The scheduler tracks the **full** selected+guard closure, including ancestor
refs and all required dependency receipt scopes. Existing DAG adapter should
receive separate selected-direct and guard-root callbacks; no mutable shared
input paths.

**Manifest signature/version seam:** Manifest._register currently reuses
the same version if bytes and the direct-parent fingerprint are unchanged.
A guard-only sibling can change while selected bytes remain identical. Merely
checking omitted sibling gates at dispatch or adding a log line would leave
old artifact approval/signature current. Introduce separate immutable
guard_parents refs (artifact ID, exact version/fingerprint/sha256) included
in the artifact fingerprint/version when nonempty, but NOT in parents used
by exact direct-role validators. Legacy records with no guard refs keep their
existing fingerprint. Extend manifest cycle/staleness/problem/unwitnessed/
release closure traversal to include guards separately, and bind the full
guard snapshot to the existing lineage receipt, cache key and publication
transaction. Never allow a signature to survive guard change-and-revert.
Gate-specific data provenance still distinguishes actual direct data input
from guard relationship. Do not copy unselected siblings into direct roles or
invent a wrapper parent to satisfy strict mux gates.

The existing release path must also require all canonical required stages,
actual gate witnesses, independent review and owner signatures. A low-level
record-only path is not a substitute.

## Non-media acceptance cases

- Sound-worker co-produces three WAV kinds (data-only test placeholders only),
  report and soundtrack. A strict mux-role fixture selects only mix/report,
  not effects/voice/descriptor; exact role validator sees expected kinds.
- Motion result plus diagnostic receipt: selecting only receipt while omitting
  required motion fails. Unknown/duplicate/unrelated artifact, empty selection,
  omitted need, wrong actor/shot/rate/source or wrong PCM identity fail.
- All specified need-stage outputs still receive their real gates; an
  unselected failed/stale sibling prevents ordinary downstream work, and
  diagnostic output remains draft if intentionally permitted.
- Changing an unselected guard input while the work runs blocks publication.
  Changing it and restoring bytes but with new version invalidates cache and
  old signature; old result cannot be released using selected parents alone.
- Source/code-closure registration remains exact; stage grouping and cycle
  validation unchanged. Independent ready stages continue after a failed
  unrelated guard. Concurrent output conflict/reaping rules unchanged.
- Resume rechecks all current selected and guard versions/bytes and actual
  gate witnesses. Lineage review detects absent/forged guard receipt refs;
  existing legacy project with no inputs field still sees all siblings.
- Exercise actual runner source/given registration, strict final/mux direct
  role scope and full release refusal using only non-media synthetic data.
  No new media or paid work until owner separately authorizes it.

production_contract.py already validates the proposed static artifact
selection, exact role kinds and mix identity; its report explicitly keeps
actual runner integration and guard-proof acceptance held. It does not
implement this manifest or runner migration.
