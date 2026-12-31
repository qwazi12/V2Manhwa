# Bounded vertical arrest: authoring and remaining coupled-physics contract

`vertical_arrest.py` is a real, standalone one-dimensional point-mass force
kernel, **not** a replacement for `motion-3`, a new media worker, or a release
approval. It solves one suspended grip from downward velocity to a rest hold,
with no upward rebound or release. `support()` deliberately refuses this
case in the coupled stage even when a valid diagnostic record is supplied.
The existing horizontal supported catch is unaffected.

## Input: `vertical-arrest-1`

All values use right-handed y-up SI units. The exact rational native clock
declares the complete scene length; contact samples are the inclusive absolute
ticks from `acquire_i` through `hold_end_i` at the terminal. Positive duration
between acquire and arrest end; the native solver policy is 120, 240 or 480 Hz
and a bounded maximum 30s. No inferred interpolation or frame-count rounding.

- Contact: exact grip ID, distinct holder and held actor IDs, holder hand
  (Lhand/Rhand), held part and named material patch; single suspended grip;
  source/record hash and exact native contact boundaries.
- Bodies: exact skeleton SHA-256, positive mass with evidence per actor.
- Holder support: explicitly declared fixed ground surface and world SHA,
  independently sourced support evidence, complete native vertical holder COM
  acceleration track. There is no assumed ground or invented holder reaction.
- Physical envelope: independently supplied gravity, grip capacity in N,
  force-rise capacity in N/s, holder ground reaction capacity in N and
  unobstructed clearance in metres; every quantity has a source and hash.
- Incoming state: COM y, strictly downward vertical velocity, zero horizontal
  velocity. Any nonzero horizontal incoming impulse requires a coupled solver.
- Terminal: suspended, no release. Multiple grips, landing, body repositioning
  over the edge and pulling up vertically are not represented.
- Evidence kind: synthetic fixture or calibration record. A hash is a reference,
  not authentication; the kernel cannot approve real-world measurements.

## Solver and independent numerical witness

The force is a nonnegative continuous polynomial, starts at zero at contact,
ends at body weight, and exactly integrates the impulse needed to arrest the
incoming downward velocity. The velocity/position trajectories are integrated
analytically. Continuous polynomial extrema bound peak force/rise rate,
strictly non-reversing descent, and clearance. A conservative between-tick
bound plus every native tick checks holder normal reaction, including the
equal/opposite downward load. Out-of-capacity inputs refuse, not clamp.

The diagnostic trace contains native COM y, velocity, acceleration, equal and
opposite vertical contact forces, holder ground force, exact source digest,
peak force/rate and travel. Independent serialized-trace validation checks
clock coverage, binding, signed Newton balance, reaction, bounded finite-
difference impulse/displacement residuals from the declared derivative
envelopes, capacity, clearance, terminal hold, and summary. It always reports
NEEDS REVIEW and explicitly requires coupled 3-D geometry. It does not rely
on a duplicate solver replay or infer source truth.

## Required real-worker integration (not implemented)

Before accepting a released vertical catch, a production worker must consume
the registered source plan, actor state, skeletons, contact material and world
geometry with immutable exact lineage. Required independently measured inputs:

1. Complete pre-contact falling body pose/COM linear and angular velocity,
   acceleration from the actual world field, and the exact reach/contact
   acquisition tick. Finite world support before flight, actual empty space
   during flight, no below-floor or hidden support shortcuts.
2. Articulated inertias and body-segment masses with calibration or explicit
   reviewer-supported uncertainty; physical grip strength, deformation and
   compliance bounds, friction, force-rate and any medical/strength limits.
   One material patch and actual per-frame fingers/thumb closure. Multi-grip
   load sharing is a distinct coupled problem, not duplicated force.
3. Solve the two actors' 3-D poses and shared material contact simultaneously;
   propagate gravity, equal/opposite reactions at the same material point,
   friction cones, force and moment about each body's COM, and angular momentum.
   The held body's downward load increases the holder's required ground
   reaction. Every sample must satisfy/record the articulated and finite
   ground-support wrench constraints. Never fit each body independently and
   force a hand onto the result with limb stretch.
4. Keep the contact state through suspension; lift-up or release only after
   explicitly scheduled, physically verified new support and a reachable
   settling/weight-transfer trajectory. The model must retain world/actor
   identities, support surfaces and obstruction geometry across cuts.
5. Independent native QA judges actual serialized FK, geometric contact
   materials, force/torque evidence, continuous timing, subsequent artwork
   and composite. Plant/refuse opposing force errors, arbitrary extra grip,
   absent support, excessive strength/rate, collision, wrong vertical
   direction, release before supported recovery, dropped/skipped ticks and
   stale source/evidence. Keep unresolved calibration and physics as REVIEW.

Numerical acceptance in this branch: two distinct masses and three native
clock rates agree on the continuous arrest; positive force and displacement,
capacity/clearance/response refusal, native trace tamper cases, and a direct
test that even a valid 1-D contract cannot silently enter the 3-D worker.
No footage or actual character proportions are used.

Standalone use: `python3 motion/vertical_arrest.py SOURCE.json NEW_TRACE.json`
writes a new diagnostic artifact only; it refuses overwrite. `--validate
SOURCE.json TRACE.json` validates existing serialized evidence, including
the independently integrated continuous force polynomial, reconstructed
continuous extrema, boundary conditions and exact native force/position
consistency. The trace is still REVIEW, not a coupled scene output.
