# Independent mixed-import actual source scene route proof

Frozen revision: `543777083d5b8c230cd2ed1d02e2632b31301261`. Runner SHA-256 `8fc150b0318e1da791d136ff2fc2e92fbe6eec64e186d0513acbd99163458faf` matched the frozen source and Git revision.

Command from the frozen animation-tools directory:

```sh
PYTHONPATH=.:studio:regress python3 -m unittest regress.source_location_state regress.f5_scene_assembly_routes regress.sound_contact_lifecycle
```

Observed actual result: **7/7 passed**, process exit 0, wall time reported by unittest 673.180 seconds. The mixed import sequence previously selected the regression helper in place of the studio runner. The corrected canonical runner import exercised actual independent source declarations, registered scene routes and sound contact lifecycle. No production source, rendering, media, spending or release occurred. This is a pinned numerical/source-metadata regression result, not a full episode test or runtime throughput benchmark.
