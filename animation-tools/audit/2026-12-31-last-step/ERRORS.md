# Faults, and why the checks missed them

How the footage was reviewed: labelled sheets were made of every frame at all three rates. I looked at one of the eleven sheets (24 fps, first half), sixty 60 fps frames around the action at reduced size, and ten 24 fps frames at full 1080p size, covering shots A, B, N, D, E, F and G, but not C or T. I did not look at every frame at full size. Astra's separate review decoded all 1,320 frames. Items marked (Astra) or (Dot) are theirs and were not measured again here.

## Fault register

| # | Time (s) | Frames at 24 / 60 | Fault | Cause |
|---|---|---|---|---|
| 1 | 1.33 to 1.67 | 32-40 / 80-100 | running character floats, no footfall | a footstep was deleted in `move.py` (`GP['L'][:-1]`) |
| 2 | 2.05 to 2.60 | 50-62 / 123-156 | "planted" feet slide 53 and 13 cm; meant as a slip, never declared | the plan gives each planted foot a different start and end |
| 3 | 2.76 to 7.90 | 67-189 / 166-474 | rescuer's feet slide 22, 14, 6 and 10 cm | same |
| 4 | 2.04 to 2.08 | 49-50 / 123-124 | elbow bent to 167 degrees | hand target too close, no joint limit |
| 5 | 2.80 | 67-68 / 167-168 | falling character turns 180 degrees in one frame, during a cutaway | facing is a switch, not a turn |
| 6 | 4.21 to 4.46 | 101-107 / 253-267 | rescuer stops from a lunge in 0.29 m | no stopping distance in the plan |
| 7 | 4.60 to 8.75, except the hand close-up | 111-134, 168-209 / 276-335, 420-524 | gripping forearms drawn about 29-30% too long | `dress.py` stretches the art to reach the grip |
| 8 | 4.62 to 8.70 | 111-208 / 278-521 | both palms up to 2.5 cm off the wrist, taking the wrist as 4.5 cm thick from its centre | both palms are set to one shared point, not to the wrists |
| 9 | 5.92 to 5.96 | 142-143 / 355-356 | hands jump to another drawing: different pose, sleeve and position | two unrelated pictures, no in-between |
| 10 | 5.8 to 6.4 | 140-153 / 350-384 | second grip takes no weight | the bodies do not react to it |
| 11 | 4.4 to 7.9 | 106-189 / 264-474 | rescuer's knee overlaps the other's skirt (Dot; visible) | fixed layer order, no body-to-body cloth contact |
| 12 | 8.1 to 8.5 | 195-204 / 486-510 | ponytail lifts and curls upward | hair follows a typed curve, not the wind |
| 13 | 8.29 | 199 / 497 | elbow snaps about 12 degrees in 1/240 s (Dot) | reach target jumps |
| 14 | 9.0 | 216 / 540 | ponytail level although the wind has settled | same as 12 |
| 15 | 9.33 to 10 | 224-239 / 560-599 | pat lands at the collar, about 17 cm from the shoulder (distance: Astra) | typed target |
| 16 | 2.29 to 2.62 | 55-62 / 138-157 | front shoe rests on empty air past the edge, with a contact shadow on the mist | "planted" ignores where the bridge ends |
| 17 | 4.62 to 8.75, wide shots | 111-134, 168-209 | fists close beside each other or on nothing; no fingers around a wrist | one ready-made fist picture is placed at the grip point |
| 18 | seen at 2.33, 4.33, 4.92, 8.46 | 56, 104, 118, 203 | shins and shoes do not join: gaps and square-cut ends at the ankle | separate cut-outs with no ankle overlap |
| 19 | seen at 7.92, 8.46, 9.58 | 190, 203, 230 | a piece of collar or neck sticks out behind both necks | head and torso cut-outs do not match |
| 20 | 9.0 to 10 | 216-239 / 540-599 | both have their eyes closed, so they never exchange the relieved look in the story | wrong face drawing chosen |
| 21 | all outdoor shots | all | characters have flat, even light while the stone is lit orange by the sunset; the stone has rough pixel edges, the characters do not | drawings ordered separately, no shared light or line rule |
| 22 | 5.92 | 142-143 / 355-356 | the arm that reaches in has no sleeve before the swap and a sleeve after it | same as 9 |
| 23 | all | all | gust and breaths are hard to read in the sound (Astra) | synthetic sound, no listening check |

Hands: in the full-size close-ups at 5.75 and 5.96 s, finger counts look normal where the hand is not cropped or covered.

Not finished: a finger-by-finger review of every frame, and an acceleration limit for hands (the studio has none; Dot measured about 1,570 m/s2 at 8.29 s).

## Why the 11 checks passed

They tested the plan against itself.

| Check | What it really measured |
|---|---|
| grip-wrist, grip-free-hand | the distance between two points that the code sets to the same place: always 0.00 cm |
| feet-planted | the foot against its *moving* target, so a planned slide is "no drift" |
| limb-lengths | the skeleton, whose lengths are fixed by construction; not the stretched drawings |
| no-teleport | speed of hands, feet and hips; not turning, heads or elbows |
| floor | soles above the deck, nothing about support |
| same-scene, video-24/48/60 | frame counts and repeated pictures; not whether the video matches the movement file |
| same-sound | that three soundtracks are equal; three files with none are also equal |

## One fault at a time

Each fault was put into a copy. Results: [fault-tests.json](fault-tests.json). Code: [faults.py](faults.py), [check2.py](check2.py).

| Fault | 11 checks | Corrected checker |
|---|---|---|
| one sample deleted at 9.8 s | 11 PASS | caught, TIME-01 |
| head turned 180 degrees for one sample | 11 PASS | caught, MOV-04 (original gate) |
| head turned 180 degrees to the end | 11 PASS | caught, MOV-04 (original gate) |
| gripped wrist moved 30 cm away | 11 PASS | caught, GRIP-01 and INT-02 (original gate) |
| rescuer flips direction in an instant | 11 PASS | caught, TURN-01 and MOV-10 (original gate) |
| planned 1.2 m foot slide | 11 PASS | caught, PLANT-01 and BLK-05 (original gate) |
| videos older than the movement | 11 PASS | caught, BIND-02 |
| grip picture replaced by the sky | 11 PASS | caught, BIND-01 |
| no sound in any file | 11 PASS | caught, SND-01 |
| picture swapped inside a steady shot | not run: needs a new video | caught, CUT-01, at 24, 48 and 60 fps, on decoded frames in memory; with the original swap taken out, it passes ([swap-test.json](swap-test.json)) |

The untouched sample already fails the corrected checker, so a fault only counts when it adds a new failure of the expected rule. Holding the feet still, removing the turn, and putting the palms on the wrists each make the matching rule pass.

Limits of the corrected checker:
- It is an audit tool, not yet part of the studio, and parts of it know this scene's names and pictures.
- Existing limits were not loosened, but some are applied in a new way: 90 degrees a frame to the whole body, 3% to drawn forearms, and a 4.5 cm wrist radius.
- BIND-01 compares with hashes recorded after delivery. It proves nothing has changed since, not how the videos were made.

## Gaps in the original gates

- BLK-05 looks at one frame at a time: it catches 2 of the 6 slides, because the others are slow.
- MOV-10 misses the 180-degree turn of the falling character: it measures knees relative to the body, which turns too.
- The movement gates know one flat floor, not a broken edge.
- TL-04 and the exposure contract are fixed at 24 fps.

## Corrections to what I reported on delivery

- "Planted feet stay put": false. There are six slides.
- "The grips hold": the check did not measure that.
- "Used the workflow": false. It was a separate pipeline.
