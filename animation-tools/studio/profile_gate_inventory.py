"""Canonical production profile obligations, not proof, not a completion score.

Separates mandatory vs optional declared roles and externally supplied
human/source evidence from missing machine routes. Counts exact artifact-kind
gate instances across the chosen project shape, never treats a diagnostic
stage, an existing file, a signature role or a wired callback as proof.
Pure code inspection: no project/media/provider access.
"""
import sys,argparse,json
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import production_contract as PC,policy as PL,gateset as GS

def inventory(source,audio,cast,rates,sound,character,render,*,environment=None,policy=PL.POLICY,routes=GS.ROUTES):
    environment=PC.environment_profile(character,render,environment)
    roles=PC.requirements(source,audio,cast,rates,sound,character,render,environment)
    kinds=defaultdict(list);missing=[];workerless=[];counts=Counter();route_counts=Counter();mode_counts=Counter()
    for name,v in sorted(roles.items()):
        bucket='optional' if v.optional else 'mandatory';mode_counts[bucket+':'+v.mode]+=1
        if v.mode in ('production','diagnostic') and not v.workers:
            workerless.append(dict(role=name,mode=v.mode,optional=v.optional,kinds=dict(v.kinds)))
        for kind,n in v.kinds:
            required=PC.GATE_FLOOR.get(kind,set())|set(policy['gates'].get(kind,{}))
            for gate in sorted(required):
                rv=policy['gates'].get(kind,{}).get(gate);route=routes.get(kind,{}).get(gate)
                if rv is None:state='MISSING_POLICY'
                elif str(rv).startswith('not-'):state='DECLARED_HOLD_NO_IMPLEMENTATION'
                elif gate in policy.get('human',{}):state='HUMAN_CURRENT_SIGNATURE_REQUIRED' if route is None else 'INCONSISTENT_HUMAN_MACHINE_ROUTE'
                elif route is None:state='MISSING_MACHINE_ROUTE'
                else:state='WIRED_NOT_VERIFIED'
                counts[bucket+':'+state]+=n
                x=dict(role=name,kind=kind,gate=gate,rule_version=rv,mode=v.mode,optional=v.optional,instances=n,state=state)
                kinds[(kind,gate)].append(x)
                if state not in ('WIRED_NOT_VERIFIED','HUMAN_CURRENT_SIGNATURE_REQUIRED'):missing.append(x)
    # Unique kind/gate is useful for implementation backlog; many roles/rates
    # may instantiate one shared code route. Never conflate with instances.
    for (kind,gate),rs in kinds.items():
        states={r['state'] for r in rs};assert len(states)==1
        route_counts[next(iter(states))]+=1
    legacy_projection=None
    if character=='supplied' and 'background-projection' in roles:
        from finish import background_projection_work_order as LPW
        legacy_projection=dict(status='HELD_ACTUAL_RASTER_AND_INDEPENDENT_SOURCE_OBSERVER_REQUIRED',
          metadata_work_order=LPW.WORKER,work_order_kind=LPW.KIND,selected_source_roles=LPW.TYPES,
          required_actual_roles=['environment-layer-rgba','environment-layer-measurement','environment-layer-observation','native-occlusion-observation'],
          actual_raster_policy=policy['gates'].get('background-projection-preflight',{}).get('actual-raster'),
          renderer_requirement='independently verified reprojected layer consumer (not same-view copy)' if render=='bloodshot' else 'current exact optical source and independent observer',
          advisory_only=True,production_eligible=False)
    supplied_successor=None
    if environment=='supplied-source':
        from world import supplied_background_frame_proof as SBFP
        role=roles[SBFP.KIND]
        supplied_successor=dict(status='CURRENT_INDEPENDENT_ACTUAL_SOURCE_FRAME_WITNESS_REQUIRED',required_roles=list(role.direct),guarded_consumers=[k for k,v in roles.items() if SBFP.KIND in v.guard_direct],actual_raster_policy=policy['gates'][SBFP.KIND][SBFP.KIND],production_eligible=False)
    return dict(format='canonical-profile-gate-inventory-1',status='READINESS_NOT_ESTABLISHED',
      profile=dict(source=source,audio=audio,cast=cast,rates=rates,sound=sound,character=character,render=render,environment=environment),
      role_count=len(roles),role_modes=dict(mode_counts),unique_gate_counts=dict(route_counts),gate_instances=dict(counts),
      missing_or_held_roles=missing,workerless_declared_roles=workerless,legacy_projection_successor=legacy_projection,supplied_projection_successor=supplied_successor,source_or_media_opened=False,production_ready=False,
      limitations=['structural inventory only: does not certify any actual project, source permission, media, independent witnesses, quality, runtime or release',
      'workerless roles may require externally signed inputs or actual executor evidence; not automatically missing code',
      'optional diagnostic successor may become mandatory when exact source/action triggers it; static count is not a completion percentage'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',choices=['chapter-package','typed-text'],default='chapter-package');p.add_argument('--audio',choices=['spoken','wordless'],default='spoken');p.add_argument('--cast',nargs='+',required=True);p.add_argument('--fps',type=int,nargs='+',default=[24,48,60]);p.add_argument('--sound',choices=['procedural','local-sfx'],default='local-sfx');p.add_argument('--character',choices=['supplied','native-generated','native-reuse'],default='native-generated');p.add_argument('--render',choices=['bloodshot','optical'],default='bloodshot');p.add_argument('--environment',choices=['legacy-supplied','native-generated','supplied-source']);a=p.parse_args()
    print(json.dumps(inventory(a.source,a.audio,a.cast,a.fps,a.sound,a.character,a.render,environment=a.environment),indent=2))
if __name__=='__main__':main()
