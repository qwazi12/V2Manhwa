"""PLAN TO MOVEMENT. One general engine: a typed stage (stage-1) in, canonical movement (motion-3, 240 Hz) out.

  stage.py     the typed input, its checks, and the adapter from a plan-2 plan
  actions.py   reusable actions, each made of named phases with constraints
  solve.py     the solver:  python3 motion/solve.py STAGE_OR_PLAN.json SKELETONS... OUT.json
  camera.py    a camera for every shot of the stage
  preview.py   plain grey diagnostic frames from a motion-3 file on record

Nothing about any story, person or place is in this folder: every number comes from the request, the body or the world."""
VERSION = 'mot-1'
