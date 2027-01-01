# Finishing duties: proposed changes to shared files (not applied)

`finish/department_duties.py` and `regress/finishing_department_duties.py` are new
files and change nothing else. The diffs below touch files owned by another lane.
None is applied. Each needs that owner's decision. Diffs 2 and 3 change what
releases today and must not be applied as a routine registration.

The blocks below are excerpts for reading. The exact patches are the files
`finish/department_duties_PENDING_1_registry.patch`, `_2_policy.patch` and
`_3_run.patch` beside this one. Each passed `git apply --check` from the
repository root on the tree this commit sits on, separately and together.
None was applied.

## 1. Register the test (no behaviour change)

```diff
--- a/animation-tools/studio/registry.py
+++ b/animation-tools/studio/registry.py
@@
     'finishing_department_chain':'regress/finishing_department_chain.py',
     'finishing_department_light_field':'regress/finishing_department_light_field.py',
+    'finishing_department_duties':'regress/finishing_department_duties.py',
+    'finishing_department_duties_coverage':'regress/finishing_department_duties_coverage.py',
     'next_metadata':'regress/next_metadata.py',
```

The suites import only `finish/department_duties.py`, `finish/department_chain.py`,
`plan/story.py`, `plan/planner.py`, `plan/schema.py` and the studio contract, policy,
gate routes and manifest. They write no file and run no checker.

## 2. Declare the two always-owed gates that do not exist (holds every film)

Today no profile has a continuity gate on the finished picture, and the default
and optical profiles have no audiovisual review gate. The helper reports these as
NO GATE DECLARED. Declaring them as `not-built` makes the studio itself hold, in
the same way other unbuilt gates do, until a real checker and review exist.

```diff
--- a/animation-tools/studio/policy.py
+++ b/animation-tools/studio/policy.py
@@
   'film':  {'timeline':timeline.RULES,'final-decoded':FIN.RULES,
             'sequence':SEM.RULES,                 # exact semantic scope of actual decoded source; independent review mandatory
             'shot':SEM.RULES,
+            'continuity':'not-built',            # finished picture against the plan's state from shot to shot; no checker exists
+            'audiovisual-review':'not-built',    # independent review of picture with sound, or with the declared silence
             'playback':'owner-playback-2'},                # the owner watches the whole film at speed; only a person can record this
```

and, in the `human=` table of the same file, `'audiovisual-review':'reviewer'`
(in the patch file; the line is too long to show here).

Effect: every `film`, in the default profile too, gains two gates that cannot
pass. This is a change to today's behaviour and is the owner's call, not a
registration. The helper already ignores `not-built` gates, so its own output
does not change.

## 3. Make the release boundary name them (holds every release)

```diff
--- a/animation-tools/studio/run.py
+++ b/animation-tools/studio/run.py
@@ def release_target(P,release,POL):
     film_gates=POL.get('gates',{}).get('film',{})
     if (POL.get('human',{}).get('playback')!='owner' or film_gates.get('playback')!='owner-playback-2'
-        or any(not film_gates.get(k) or film_gates[k]=='not-built' for k in ('timeline','final-decoded','sequence','shot'))):
+        or any(not film_gates.get(k) or film_gates[k]=='not-built' for k in ('timeline','final-decoded','sequence','shot','continuity','audiovisual-review'))):
         return issue('final film policy is missing mandatory decoded-film, semantic or owner playback gates')
```

Only meaningful together with diff 2 and a built gate. Until then it refuses
every release target.

## 4. Optical profile

* `studio/optical_profile.py` gives its delivery roles the department
  `finishing` where the other two profiles use `final`; the diff is item 3 of
  `finish/department_PENDING_REGISTRATIONS.md` and is still open.
* `production-optical-independent-review` has the gate
  `independent-optical-production-review`. Its name does not say whether the
  reviewer hears the sound. If it does, say so in the gate name or add
  `'optical-audiovisual-review'` beside it; if it does not, optical owes the same
  new gate as diff 2. No diff is offered because the answer is a fact about that
  review, not about this code.

## 5. Contract: conditional duties have no role to land on (no diff)

`studio/production_contract.py` `requirements(...)` takes the source mode, sound
mode, cast, rates and render profile, not the plan. So a plan with weather, a
lighting change or overlapping bodies gets the same roles as a plan without.
What exists today, on a required finishing role on the way to delivery:

| duty | default (bloodshot) | optical | ordinary-prop |
|---|---|---|---|
| continuity | none | none | none |
| shot or sequence | `film` sequence, shot | `film` sequence, shot | `actor-sequence-semantics` |
| audiovisual review | none | none | `ordinary-prop-audiovisual-review` |
| lighting change | none | light design and physical light gates | none |
| effects and weather | none | none | none |
| occlusion | none | `native-occlusion` | prop amodal gates |

Continuity gates do exist on planning and world records (`approved-*-continuity`,
`native-continuity-proof`). They judge the source, not the finished picture, and
are not counted. Whether a source-side continuity proof is enough for delivery
is a decision, not a rename.

A diff here would add a parameter to `requirements` and new roles in three
profiles; that is a design change for the contract's owner. The helper can be
called as it is from a preflight with the selected plan and needs no contract
change to report.

## What the helper reads from the plan (for review of the field choice)

* weather and air: `opening.world.wind`, `opening.world.sky`,
  `beats[].state.world` and world actions whose verb has channel `wind` or `sky`
  in `plan/actions.json`.
* lighting change: `opening.world.light_level`, the same beat states, world
  actions on channel `light`, and `shots[].light` differing between shots.
* occlusion: `props[]`, set surfaces other than the ground in
  `opening.world.surfaces`, and more than one present body in a shot
  (`presence` against `shots[].f`, less `shots[].off_camera`).
* unknown: `status` other than `COMPLETE`, any `unresolved[]` row, a plan that
  does not match its own `plan_sha256`, a missing field, or a word the plan
  format does not define.

Occlusion is read conservatively: any prop, or any second body in a shot, owes
the check, whether or not they overlap on screen, because the plan does not
record screen overlap.
