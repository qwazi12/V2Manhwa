# Pixel output (pix-1)

A second, interchangeable way to turn a movement file into pictures. It reads the same movement
contract as the grey blocking renderer and the drawn-art pipeline; nothing upstream changes.

    python3 pixel/run.py pixel/projects/ch34-catch.json --bake MOVEMENT.json --out OUT_DIR \
        --blender BLENDER [--panels SOURCE_PANEL_DIR] [--grey BLOCKING_FRAME_DIR]

Stages: plan (drawing cadence) -> passes (Blender, low resolution id / light / shadow) ->
pixelize (palette, bands, outlines, faces, sky, dust) -> encode -> checks -> sheets.
`OUT_DIR/receipt.json` records every input and output by sha256, tool versions and timings.

- Canvas 384x216, enlarged x5 by whole pixels to 1920x1080, 24 fps.
- The camera is snapped so the place sits on whole pixels; the remainder is applied after
  enlargement, so camera moves are smooth and pixel edges do not crawl.
- Figures, costumes and colour ramps come from a kit (`kits/*.json`). A project file
  (`projects/*.json`) names the frame range, cast, contact groups and check limits.
- `checks.py` rules PIX-01..PIX-10 return PASS / NEEDS REVIEW / FAIL with expected and observed.
  A failed check is a failed clip; limits are in the project file and are not to be loosened to pass.

Status (first proof, catch sequence, 110 frames): runs end to end in about 17 s on a 10-core
laptop with no manual step. PIX-03 (shading flicker on figures and drifting sky) and PIX-10
(two head-frames without own hair colour) FAIL. Figures are still simple kit bodies; faces
and costume detail are not yet at source likeness. Not approved by anyone.

No movement files, panels, renders or video are kept in this repository.
