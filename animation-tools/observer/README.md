# Independent observer acquisition lane (not enrolled)

Pinned integration basis: ae7a55c71f2454995258e2e6126d6856619ce44e. New files only. PROVISIONAL schema, no signature, no enrollment, no production approval. This is a runnable pixel acquisition + diagnostic worker, not real visual anatomy recognition.

## Use

```
python3 animation-tools/observer/acquisition.py request.json inputs.json receipts/
python3 animation-tools/regress/f8_observer_diagnostics.py
```

`request.json` (replace placeholder SHA with independently expected immutable artifact hash):
```json
{
  "format": "pixel-acquisition-request-1",
  "artifact_id": "synthetic-project-shot",
  "artifact_version": 1,
  "clock": {"hz": 240, "samples_n": 241},
  "fps": 24,
  "start_frame": 0,
  "end_frame": 1,
  "frames": [
    {"frame": 0, "i": 0, "width": 320, "height": 320, "source_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}
  ]
}
```
`inputs.json`:
```json
[{"frame": 0, "file": "authorized-final-frame.png"}]
```
File paths are relative to the explicit input list (absolute paths also supported). There is no directory scan. Optional per-frame `decoded_bgr_sha256` is an independently supplied expected decoded BGR digest, checked if available; the receipt records whether it was checked. A source digest is mandatory. For real integrity, the runner must provide a separately trusted immutable expected manifest, not hashes written from an untrusted candidate after delivery. A replaced image and replaced expected hashes are not distinguishable from valid inputs by this worker alone.

Use strict JSON ints for frame, i, dimensions and artifact version, or MotionClock exact rational pairs for hz/fps. Export cadence only 24/48/60; range is global half-open, validated against native clock with terminal excluded. Unknown or duplicate metadata fields are rejected. An incomplete expected or actual input list produces REVIEW evidence for missing frames. Only bounded non-interlaced final 8-bit RGB or opaque RGBA PNG accepted; animated, alpha-translucent, malformed, mismatched, oversized or hash-invalid inputs are refused. CRCs, PNG ending, strict IHDR/optional PLTE/consecutive IDAT/IEND order and bounded exact inflated scanline sizes are checked; all other ancillary extensions are refused by this narrow profile. Exact decoded bytes use contiguous BGR. A PNG's scheduled frame metadata is not measured video PTS; no actual video timing is asserted.

`run(request, {global_frame: image_bytes})` is library entrypoint and separates acquisition from observation. Only decoded BGR ndarray is passed to `pixel_diagnostics.observe`, never guides, expected joints, masks, artifact names or other labels. Every receipt records input identity and exact request hash, scheduled frame/native tick/PTS, expected file and optional decoded digest, actual encoded/decoded hashes, decoded type/shape, decoder/version/build hash, method and module/code digests, coverage and evidence limitations. Implementations are local existing Python, NumPy, OpenCV and `grey3d.motion3_clock`. Identical input and implementation produce repeatable receipt bytes. Content-addressed receipt writes use exclusive linking, never overwrite an existing record and refuse same hash-name with corrupted bytes. Output is always unsigned, `status: REVIEW`, `production_pass: false`, `approval: false`. CLI exit zero denotes successful complete acquisition, **NOT artistic approval**. CLI exits 2 for invalid/incomplete acquisition. Writer requires independently supplied trusted request and source bytes, recomputes exact evidence and verifies loaded module identity before/after observation. Content addressing detects accidental mutation, not an adversarial signer; runner attestation remains necessary.

## Benchmark results and limits

Synthetic developmental fixtures only; 23 acquisition/observation integration tests passed and 17 existing MotionClock tests passed. Exact 24-case observer matrix (ground-truth rows, predicted columns):

| Expected | CONTROL_MATCH | FLAG | UNCERTAIN |
|---|---:|---:|---:|
| CONTROL_MATCH | 7 | 0 | 0 |
| FLAG | 1 | 10 | 0 |
| UNCERTAIN | 0 | 2 | 4 |

All seven normal palette/background/position/scale controls matched. Ten of eleven known faults flagged (detached hand/boot/neck, missing/extra limbs, internal hole); hidden internal bad-joint patch with unchanged silhouette not detected. Four of six intentionally ambiguous cases abstained. Same-colored obstruction and cast shadow flagged only as review leads, not proven anatomy defects. The detached boot's nearest foreground distance is to the unrelated other shoe, not to its own shin: semantic ownership cannot be inferred by component distance. All three output categories require REVIEW; CONTROL_MATCH can never satisfy an artistic check. This dataset was jointly developed, not blinded; these rates do not transfer to actual anime footage.

Current silhouette diagnostics use border color estimate, foreground threshold, connected components, nearest component pixel-center distances, enclosed holes and branch counts for a narrow upright spread-arm silhouette. They cannot prove semantic anatomy, gaze, correct feet/hand count, identity/left-right ownership, cloth, form, depth, hidden geometry, contact, off-camera movement, scene realism or narrative quality. Similar colors, multiple actors, arbitrary poses or backgrounds, motion, framing, negative spaces and cast shadows create ambiguity. Add independent real-world segmentation/landmarks/semantic part parsing, calibrated confidence and a blinded authorized holdout corpus before enrollment.

## Integration boundary

This lane is not called by the existing studio runner and is not an accepted checker. The future runner provides trusted independent expected bytes hash and requested shot range, verifies actual video frame PTS separately via exact display-order decode using MotionClock, records video source and decoded frame provenance, and promotes an immutable complete receipt only after acquisition. A separate adjudicator compares frozen independent observations with approved expected design, skeleton, movement, camera, masks and artifact versions. It must refuse missing, stale, fabricated or inconclusive evidence and prohibit self-certification. No observation from an expected guide is admissible as independent picture evidence. Require semantic part coverage, confirmed joint/seam ownership, multi-actor handling, temporal observations and independent real-art quality tests before production eligibility. Do not mark REVIEW as PASS and do not treat a complete requested range as complete full-film coverage unless the runner separately verifies all required ranges.
