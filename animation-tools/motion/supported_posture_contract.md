# Supported posture: native diagnostic numerical action

`supported_posture.py solve(spec, exact_skeleton_file)` and CLI
`python3 motion/supported_posture.py SPEC.json SKELETON.json --output NEW.json`
produce actual native motion-3 only when independent temporal/support/grasp
checks have no FAIL and the bounded provisional finite contact wrench is
feasible. No output on a refusal. No visual media is made.

Inputs: explicit actor and skeleton SHA; native clock; seated_idle or
sit_to_stand; exact fixed world objects and finite horizontal chair/floor
surfaces with material friction; support IDs and world seat and sole
anchors; facing; source-authored trunk lean, breathing amplitude/period,
seat/lean/rise whole native tick phases and upright root target; separate
normal-load capacities for both soles and seat; a minimum initial seat
load fraction. No guessed furniture geometry or support.

The optional character sheet `seat_contact` gives the actual calibrated
downward pelvis contact patch center/half-width/half-depth, and exact source
kind/reference/hash. The original rear-facing `seat` patch is unchanged.
Old skeletons work exactly as before but cannot execute seated support.
Fixture contact calibration is synthetic-only. Real sheet calibration
truth still requires independent registered source evidence; the existing
sheet gate marks the missing calibration nonwaivable review.

A supported rise moves the torso forward while actual seat and feet are
fixed, then lifts the pelvis by full native leg IK with both ankle poses
unchanged. Actual contact windows are derived from FK patch polygons;
chair release is measured, not set by text labels. Independently measured
COM and finite support contact geometry supply force/moment feasibility
with explicit normal capacities. Provisional dH/dt interval is the same
engineering allowance as existing support code; it is not a measured
angular-momentum model. Per-support forces are feasible allocation
witnesses, not physiological measurements or owner approvals.

Validation: two different body sizes/chair heights, translated/rotated
elevated location, exact 240 native ticks and 24/48/60 export alignment,
different support-to-standing durations; independent F3 rejects planted
pose faults. Invalid chair anchors, missing contact calibration/capacity
and overloaded supports refuse. Fast rise or unsuitable chair geometry
can be refused by original strict gates or IK; no thresholds relaxed.

Outstanding: connect supported posture to the source-driven plan/layout
and registered multi-actor motion worker, validate approved human-specific
seat/contact calibration, independent angular momentum dynamics, artistic
performance and world occlusion; no automatic production PASS.
