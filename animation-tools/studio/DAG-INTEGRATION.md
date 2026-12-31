# Parallel production scheduling boundary

`dag_scheduler.py` is a coordinator consumed by the existing studio runner. It doesn't execute stage commands directly, interpret project permissions, alter gates or release assets. The existing serial runner remains unchanged until its adapter is integrated and independently tested.

## Existing runner adapter

1. Call the existing project validation and source/given registration first. Construct a typed `Stage` for each remaining stage from validated ids, needs and declared output artifact IDs/relative paths. Either represent source-only stages as already verified receipts or fold source refs into downstream snapshots; never invent a source result.
2. Configuration supplies explicit worker/CPU/GPU/provider concurrency quotas. The quotas are leases, **not spending permission**. Zero available provider capacity means don't admit a stage needing that provider; do not grant provider capacity implicitly. The adapter still checks authorization/budget before a paid request, and owner media authorization before any render/encode.
3. Supply the exact current full input closure through `Snapshot` (id/version/fingerprint/sha256 for every dependency, data file and imported code); include current policy, command, runtime, configuration and relevant gate-rule digest in the stage definition or snapshot policy key. The code must use the same registered inputs as the snapshot. The coordinator checks each dependency's output refs and transitive input refs against that snapshot.
4. `start(attempt)` produces an attempt-exclusive writable stage folder, an attempt-exclusive read-only input manifest, and one nonblocking process handle. Refactor `run.py`'s shared `stg/inputs.json` to an attempt-private path before enabling concurrency. Workers must not access writable manifest or mutable OUT aliases; pass resolved immutable input file references. Existing subprocess timeout, cancellation and process-tree cleanup remain enforced. A normal launch refusal may raise `LaunchRejected` only if no worker remains alive; another exception is ambiguous and halts scheduling.
5. The coordinator polls the handles and tracks resource leases until a terminal result/process group has been reaped. On timeout/cancellation, `cancel` synchronously terminates and reaps. No lease is released if reaping is uncertain. Private attempt directories ensure retry output cannot reuse stale files.
6. `publish` runs only in the coordinator thread. Reuse current runner's manifest lock, exact snapshot comparison and stage output validation, one rename, sealing, atomic manifest registration, views, lineage receipts and current gates. Recheck cancellation/deadline and every actual input byte immediately before publication under the transaction. Return `Published` only after the exact declared output set is registered and its current gate status determined. A gate-blocked/draft publication may feed a diagnostic stage only; no ordinary descendant. Do not make a separate publication authority. `PublishRejected` means no record changed; other exceptions are ambiguous and must be reconciled on the next run, not retried.
7. Receipts represent scheduler state, not a release or machine approval. Store them using the existing project's run/receipt accounting. A resumed receipt is advisory: `current(stage,snapshot,receipt)` must re-witness exact manifest inputs, physical output bytes, original lineage receipt, new policy and actual gates. A different registered version invalidates even byte-identical content. An unproven/stale receipt causes a rerun; a changed ancestor while a dependent is waiting blocks the dependent this run.
8. Preserve existing final release policy, owner signatures and whole-film gate coverage. Collect all stage statuses and exact reasons; ordinary output can proceed only along verified dependencies. `PUBLISH_UNCERTAIN`, `LAUNCH_UNCERTAIN`, `CANCEL_FAILED` or fatal report explicitly blocks release and requires reconciliation. Never bypass them using scheduler receipts.

Example API (adapter pseudocode; not a runnable production worker):

```python
stage = Stage(
    id="scene-layout",
    needs=("story-plan",),
    outputs=(Output("layout", "layout.json"),),
    resources=(("cpu", 1),),
    definition_sha256=exact_stage_digest,
)
report = Scheduler(validated_stages, {"workers": 2, "cpu": 2}, runner_adapter).run(
    resume=previous_scheduler_receipts,
    budget_seconds=authorized_runtime_seconds,
    cancelled=owner_stop_event.is_set,
)
```

Source stages with no subprocess can complete using a pre-registered synchronous adapter handle only after source/given byte integrity and gate checks. The adapter must supply a fresh receipt, not prefill a PASS. Resource declarations are scheduling hints; actual CPU/GPU/process/provider controls belong to runner and OS/service clients. Stage IDs/output paths are globally collision-checked (including Unicode, case and path-prefix collisions).

## Verification

Run `python3 regress/dag_scheduler.py`: pure fake handles and in-memory registered refs. Tests prove ready-queue overlap, resource throttling, dependency closure, bounded retry, cache invalidation, cancellation/deadline/reaping, ambiguity handling and conflict validation. They intentionally do not launch real workers, create media, spend, or prove subprocess integration or production throughput.

Before enabling the adapter in a real pipeline, exercise non-media Python fixture stages under the real runner: concurrent independent stages; isolated input snapshot paths; a failed stage and unrelated successful stage; mutation/re-registration during execution; external concurrent runner; interrupted stage/reap; existing gate/lineage/release contract. Keep serial mode as default until these integration tests pass.
