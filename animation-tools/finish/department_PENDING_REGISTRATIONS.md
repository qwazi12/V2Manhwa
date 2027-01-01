# Finishing department: pending changes to files another lane owns

Nothing below has been applied. Each item is a proposed edit to an existing
file that the integration coordinator owns, with the reason and the test that
needs or proves it. The new files in this lane work without any of them.

New files in this lane (no existing file edited):

- `finish/department_chain.py` — read-only link-by-link finishing view over the
  production contract, policy, routes and manifest record pins.
- `regress/finishing_department_chain.py` — 35 paired data-only tests in two
  unrelated made-up productions.
- `regress/finishing_department_light_field.py` — 3 tests, inert-data
  reproducer for item 2.

## 1. Register the two new suites (`studio/registry.py`)

Reason: the suites are not in `SUITES`, so the registry and the active gate
audit do not know they exist. They run without this.

```diff
--- a/animation-tools/studio/registry.py
+++ b/animation-tools/studio/registry.py
@@ SUITES = {
     'next_metadata':'regress/next_metadata.py',
+    'finishing_department_chain':'regress/finishing_department_chain.py',
+    'finishing_department_light_field':'regress/finishing_department_light_field.py',
```

Test: `python3 regress/finishing_department_chain.py`,
`python3 regress/finishing_department_light_field.py`.

## 2. Per-frame physical light: require one shared field (`render/optical_physical_light.py`)

Reason: `qualify()` holds each incident probe and each receiver to its own
marginal interval only (`assess`). The source-stage calibration checker
(`render/environment_light_calibration.py`, rule version
`environment-source-physical-light-2`) additionally refuses measurements that
no single ambient/direct field can explain (`joint_irradiance`). The per-frame
caller passes the same shapes, so the same check applies unchanged: receivers
are always a subset of the finite geometry, and actors enter only as casters.

The change only adds a refusal. `assess` still runs first, so an unknown
shadow, a grazing receiver, unbounded uncertainty, a missing material or a
foreign probe is held or refused exactly as today, and the function still ends
in the existing hold for the instrument that is not enrolled. It confers no
instrument, material or visibility authority.

```diff
--- a/animation-tools/render/optical_physical_light.py
+++ b/animation-tools/render/optical_physical_light.py
@@ def qualify(m,c,rec,ids,o):
     p=d['measurement'];PC.keys(p,'light materials receivers instrument_receipt','calibrated independent physical sample measurement')
     samples=assess(p['light'],p['materials'],p['receivers'],g,actors,state['receivers'],src,state['toward_world'])
+    # The same ambient and direct light must explain every probe and receiver
+    # of this frame. Necessary feasibility only; imported late because the
+    # calibration module imports this one.
+    from render import environment_light_calibration as ELC
+    ELC.joint_irradiance(dict(light=p['light'],materials=p['materials'],receivers=p['receivers']),state,g,samples)
     # Independent instrument readback/enrollment is a separate unavailable
     # real capability. A numerical match never confers physical approval.
     raise PC.Hold('actual independently verified calibrated instrument readback not implemented')
```

If the coordinator prefers no late import, move `_clip` and `joint_irradiance`
into `optical_physical_light.py` and have the calibration module call them
there; the check itself is unchanged. The rule version of the physical light
gate should be raised with either form, since the checker refuses more.

Test: `regress/finishing_department_light_field.py` — 12 contradictory
measurement sets (three kinds, lit and occluded receivers, two unrelated
source fields) are accepted by today's per-frame call and refused by the
proposed one; 4 consistent sets pass both with identical samples; shadow,
uncertainty, receiver and material refusals are unchanged.

## 3. One name for the delivery department (`studio/optical_profile.py`)

Reason: the contract puts `mux-intent@rate` and `film@rate` in department
`final` for the bloodshot and ordinary-prop profiles and in department
`finishing` for the optical profile. Anything that groups roles by department
sees the optical delivery as a different department. `department_chain.py`
reads both names as the one delivery link so that it does not hide the optical
delivery roles; the contract itself still disagrees with itself.

```diff
--- a/animation-tools/studio/optical_profile.py
+++ b/animation-tools/studio/optical_profile.py
@@ (two lines, inside the per-rate loop)
-        intent=r(f'mux-intent@{f}','finishing',OM.INTENT,direct=(admission,'sound-master'),rate=f,workers=(WORKERS[OM.INTENT],),exact_parents={OR.ADMISSION:1,sound:1})
-        r(f'film@{f}','finishing','film',direct=(intent,admission,'sound-master'),rate=f,workers=(WORKERS[OM.MASTER],),exact_parents={OM.INTENT:1,OR.ADMISSION:1,sound:1})
+        intent=r(f'mux-intent@{f}','final',OM.INTENT,direct=(admission,'sound-master'),rate=f,workers=(WORKERS[OM.INTENT],),exact_parents={OR.ADMISSION:1,sound:1})
+        r(f'film@{f}','final','film',direct=(intent,admission,'sound-master'),rate=f,workers=(WORKERS[OM.MASTER],),exact_parents={OM.INTENT:1,OR.ADMISSION:1,sound:1})
```

Not applied and not trivially safe: `production_contract.examine` refuses a
stage whose declared department differs from the role's, so every optical
project file and optical test fixture that says `finishing` has to change in
the same commit. Test that shows the two names:
`Refusals.test_delivery_department_has_one_link_in_every_render_profile`.

## 4. Findings with no diff: decisions for the owner of the contract

Read from the contract and policy by `department_chain.canonical`,
`registration` and `owed_qc`; rerun those to see the current state. None of
these is reported as clear by the new module.

- Bloodshot profile: no required role in the lighting or effects departments,
  and occlusion and effects kinds appear only on optional roles. A project
  that binds none of them satisfies the contract. If a story owes an effect,
  a light change or an occluder, something outside the contract has to say so.
- Bloodshot profile: no gate named for continuity and none for an independent
  audiovisual review is owed on the delivery role or on anything it is made
  from. Delivery owes final-decoded, timeline, sequence, shot and owner
  playback; the only review role after delivery is diagnostic and optional.
- Optical profile: no independent audiovisual review gate is owed on the way
  to delivery. Ordinary-prop profile: no gate named `shot` is owed.
- `background-projection-preflight` owes gate `actual-raster` with rule
  version `not-built`. The role is diagnostic, so it does not enter a
  production chain; it cannot be checked until that gate is built.
- `finish/README.md` still says nothing there is wired into the studio runner
  or the release policy. That is no longer true of the exposure sheet, layer
  plan and later modules, which the policy and routes now name.
