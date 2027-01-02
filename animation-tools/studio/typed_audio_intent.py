"""One original audio intent for a typed source, plus its factory check.

Only an explicit, source-bound profile can supply the narration decision.
The check carries hashes, never a second intent, words, music or permission.
The ordinary voice gate and every independent sound review remain required.
"""
from pathlib import Path

INTENT = 'audio-intent'
KIND = 'typed-audio-intent-check'
RULES = 'typed-audio-intent-check-1'
WORKER = 'studio/project_factory.py'
MODULE = 'studio/typed_audio_intent.py'
CODE = [MODULE,WORKER,'studio/department_work_roster.py','plan/story.py','gates/voice.py']
ROOTS = ('src-audio-intent','src-department-profile','src-story')
LABEL = 'audio-intent.json'


def need(ok,why):
    if not ok:raise ValueError(why)


def _profile(profile_raw,story_raw):
    from plan import story
    from studio import project_factory as PF, department_work_roster as DW
    text,_ = PF.source_text(story_raw,'typed-text')
    p = PF.W.exact_json(profile_raw,'typed department profile')
    DW.pinned_profile(p,story.text_source(text,'typed story')['sha256'],
                      p['reading_sha256'],p['plan_scope_sha256'])
    need(p['source_mode']=='typed-text' and p['audio_mode'] in ('spoken','wordless')
         and p['character_mode'] in ('native-generated','native-reuse')
         and p['sound_mode'] in ('procedural','local-sfx')
         and all(PF.W.ishex(p[k]) for k in ('reading_sha256','plan_scope_sha256')),
         'current native typed profile with explicit narration and effects required')
    return p


def _intent(raw,mode):
    from studio import project_factory as PF
    d = PF.json_candidate(INTENT,raw)
    need(d['narration']==mode and 'mix_requirements' not in d and d.get('fixture') is not True,
         'audio intent conflicts with the explicit profile or requires an unsupported global mix')
    speech = d.get('source_speech')
    need(speech in (None,'narrator_only','diegetic_dialogue','silent_source')
         and (speech!='narrator_only' or mode=='spoken')
         and (speech!='silent_source' or mode=='wordless'),'inconsistent explicit source speech')
    return d


def _default(mode):
    need(mode in ('spoken','wordless'),'explicit narration choice missing')
    return dict(format='audio-intent-1',narration=mode,effects=True,
                reason='The pinned department profile explicitly selects '+mode+' narration.')


def _read(ref,home,label):
    from studio import project_factory as PF
    need(type(ref) is dict and type(ref.get('path')) is str,'exact local reference required for '+label)
    path = Path(ref['path'])
    need(path.is_relative_to(Path(home).resolve()) and
         path.suffix.lower() in (('.txt','.md','.json') if label=='story' else ('.json',)),
         'project-local source text or JSON required for '+label)
    return PF.ref_bytes(ref,home,label)


def _active(fs,home):
    if (fs.get('typed_scene_source_authority') is not True or
        fs['source']['format']!='typed-text' or 'department_profile' not in fs):
        return None
    from studio import project_factory as PF
    raw = _read(fs['department_profile'],home,'department profile')
    if PF.W.exact_json(raw,'typed profile')['character_mode']=='supplied':return None
    profile = _profile(raw,_read(fs['source']['ref'],home,'story'))
    need(fs['typed_scene_pipeline'] is True and profile['rates']==sorted(fs['fps']),
         'typed audio profile differs from source-local route or delivery rates')
    if profile['audio_mode']=='wordless':
        need(fs.get('narration') is None and not fs.get('retime_narration'),
             'wordless source cannot supply spoken narration or retiming')
    return profile


def prepare(fs,home,write):
    """Called by the entry before its factory preview and original grant."""
    profile = _active(fs,home)
    if not profile:return
    if 'audio_intent' not in fs:
        fs['audio_intent'] = write(LABEL,_default(profile['audio_mode']))
    _intent(_read(fs['audio_intent'],home,INTENT),profile['audio_mode'])


def attach(spec,home,source_stage,typed,stages,department,sr):
    """Factory reads the pinned original, then uses its existing adopt CLI."""
    profile = _active(spec,home)
    if not profile:return False
    need(department and spec.get('audio_intent'),'missing original typed audio-intent input')
    ref = spec['audio_intent']
    _intent(_read(ref,home,INTENT),profile['audio_mode'])
    root = source_stage(INTENT,ref,INTENT,given=True,department='sound')
    typed(KIND,'sound',KIND,root,bound=(department,sr))
    stages[-1]['diagnostic'] = False
    return True


def verify_prepared(spec,report,home):
    """Reconcile the original caller choice, generated output and factory."""
    if spec['mode']!='typed-text' or spec['factory'].get('typed_scene_source_authority') is not True:
        return
    from studio import project_factory as PF
    outputs = report['outputs']
    fs = PF.W.exact_json(_read(outputs['factory-spec.json'],home,'factory'),'factory spec')
    profile = _active(fs,home)
    if not profile:
        need(LABEL not in outputs,'unexpected generated audio choice')
        return
    explicit = 'audio_intent' in spec['factory']
    need((LABEL in outputs)!=explicit,'missing or substituted typed audio-intent reference')
    ref = spec['factory']['audio_intent'] if explicit else outputs[LABEL]
    need(ref==fs['audio_intent'] and fs['source']['ref']==spec['source']['ref'],
         'original intent or story pin changed after prepare')
    raw = _read(ref,home,INTENT)
    _intent(raw,profile['audio_mode'])
    if not explicit:
        need(raw==PF.canon(_default(profile['audio_mode'])),'generated audio intent changed')


def _check(raw,profile_raw,story_raw):
    from studio import project_factory as PF
    profile = _profile(profile_raw,story_raw)
    _intent(raw,profile['audio_mode'])
    return PF.canon(dict(format=RULES,audio_mode=profile['audio_mode'],
                         intent_sha256=PF.sha(raw),profile_sha256=PF.sha(profile_raw),
                         story_sha256=PF.sha(story_raw),provider_authorized=False,
                         production_release=False))


def adopt(records,source_id,raw,bound,get):
    """Registered factory snapshot. Its caller checks freshness before writing."""
    from studio import project_factory as PF
    (pi,ph),(si,sh) = bound
    ids = [source_id,pi,si]
    need(len(set(ids))==3 and set(ids)=={i for i,r in records.items() if r['kind']!='code'}
         and [records[i]['kind'] for i in ids]==[INTENT,'data','data']
         and PF.sha(raw)==records[source_id]['sha256']
         and all(records[i]['draft'] is False and not records[i]['parents']
                 and not records[i].get('guard_parents') for i in ids),
         'three exact original typed sound inputs required')
    return _check(raw,get(pi,ph),get(si,sh))


def _roots(project,home=None):
    """Identify factory slots by role and recover their exact runner IDs."""
    from studio import run as RUN, production_contract as PC
    from series import original_source_record as OS
    by = {s['id']:s for s in project['stages']}
    need(len(by)==len(project['stages']) and project.get('source',{}).get('origin')==OS.ORIGIN
         and set((*ROOTS,KIND))<=set(by),'missing or repeated typed audio source/check stage')
    if home is None:home = Path(by[ROOTS[1]]['files'][0]).parent
    result = []
    for sid,kind,department in zip(ROOTS,(INTENT,'data','data'),('sound','planning','intake'),strict=True):
        s = by[sid]
        path, = s['files']
        key, = RUN.stage_artifact_ids(s,home)
        digest = s['assets'][path]['sha256']
        need(s==dict(id=sid,kind=kind,department=department,
                     files=[path],assets={path:{'sha256':digest,'is':'exact caller-pinned '+sid[4:]}})
             and Path(path).is_absolute() and '=' not in key and PC.hash_ok(digest),
             'wrong original typed audio source declaration '+sid)
        result.append((key,path,digest))
    need(len({i for i,_,_ in result})==len({p for _,p,_ in result})==3,
         'aliased typed audio source or profile')
    return result


def exact_stage(project,home=None):
    roots = _roots(project,home)
    original,profile,story = roots
    folder = 'typed-'+KIND
    expected = dict(id=KIND,department='sound',needs=list(ROOTS),diagnostic=False,
                    run=['{py}',WORKER,'adopt','--inputs','{inputs}','--source',original[0],
                         '--sha256',original[2],'--kind',KIND,'--output','{stage}/'+folder,
                         '--bound',profile[0]+'='+profile[2],'--bound',story[0]+'='+story[2]],
                    makes=[dict(id=KIND,kind=KIND,path=folder+'/'+KIND+'.json')])
    stages = project['stages']
    need([s for s in stages if s['id']==KIND]==[expected] and
         [s['id'] for s in stages if s.get('kind') in (INTENT,KIND)]==[ROOTS[0]] and
         [s['id'] for s in stages for o in s.get('makes',[]) if o['kind'] in (INTENT,KIND)]==[KIND],
         'exact single given audio intent and factory validation record required')
    return expected


def bindings(project,by,out,home,profile):
    """Only the original factory bindings can enter the typed work scope."""
    from series import original_source_record as OS
    if profile.get('source_mode','typed-text')!='typed-text' or profile.get('character_mode','supplied')=='supplied':
        return {}
    if KIND not in by and ROOTS[0] not in by and project.get('source',{}).get('origin')!=OS.ORIGIN:
        return {}
    exact_stage(project,home)
    roots = _roots(project,home)
    raw = []
    for sid,label,(key,path,digest) in zip(ROOTS,(INTENT,'profile','story'),roots):
        o, = out[sid]
        need(o.get('source') and (o['id'],o['path'],o['hash'])==(key,path,digest),
             'typed audio source changed '+label)
        raw.append(_read(dict(path=path,sha256=digest),home,label))
    actual = _profile(*raw[1:])
    need(all(profile[k]==actual[k] for k in ('audio_mode','character_mode','render_mode','sound_mode'))
         and actual['rates']==sorted(project['fps']),'production and original audio profile differ')
    _intent(raw[0],actual['audio_mode'])
    return {INTENT:[ROOTS[0]],KIND:[KIND]}


def verify_scope(project,scope,home,by,out):
    if scope['source_mode']!='typed-text' or scope.get('character_mode','supplied')=='supplied':return
    if not ('character_order_scope' in project or KIND in by or ROOTS[0] in by):return
    expected = bindings(project,by,out,home,scope)
    bound = scope['bindings']
    need({k:bound[k] for k in (INTENT,KIND) if k in bound}==expected,
         'missing or swapped typed audio role binding')
    if expected:
        need(bound.get('department-work-profile')==[ROOTS[1]] and bound.get('source')==[ROOTS[2]]
             and out[ROOTS[2]][0]['hash']==scope['source_sha256'],'foreign typed audio profile binding')


def _replay(m,project):
    """Validate live inputs and actual factory output, including the receipt.
    The record itself never grants sound access or a review verdict.
    """
    from finish import production_cels as CEL
    from studio import lineage
    from gateset import Ctx
    from studio import production_contract as PC
    st = exact_stage(project)
    roots = _roots(project)
    ids = [i for i,_,_ in roots]
    records = m.d['artifacts']
    check = records[KIND]
    need(m.source_ok() and check['kind']==KIND and check['draft'] is False
         and {i for i,a in records.items() if a['kind']==INTENT}=={ids[0]}
         and {i for i,a in records.items() if a['kind']==KIND}=={KIND}
         and lineage.proven(m,KIND,st),'missing current source grant, unique intent or factory receipt')
    selected = [i for i in CEL.selected(check) if records[i]['kind']!='code']
    need(selected==ids and not CEL.guarded(check),'wrong selected typed intent, profile or original story')
    for kind,(i,path,digest) in zip((INTENT,'data','data'),roots):
        a = records[i]
        need(a['kind']==kind and a['draft'] is False and not CEL.selected(a) and not CEL.guarded(a)
             and a['sha256']==digest and m.file(i).resolve()==Path(path),
             'changed global audio source or unauthorized parent')
    CEL.approved(None,m,ids)
    context = Ctx(PC.ROOT,project,m.file(KIND),m=m,id=KIND)
    rec = CEL.exact(m,context,KIND)
    raw = [rec[i][0].read_bytes() for i in ids]
    need([PC.sha(blob) for blob in raw]==[v[2] for v in roots]
         and rec[KIND][0].read_bytes()==_check(*raw)
         and _profile(*raw[1:])['rates']==PC.rates_of(project)
         and m.source_ok() and CEL.exact(m,context,KIND)==rec,
         'factory output differs from the current original, profile or delivery clock')


def before_use(m,project,stage,dependency_ids,made):
    """Runner boundary, after dependency resolution and before dispatch.

    The private workers have closed selected/guard input schemas. Enforce the
    extra prerequisite here without adding an audio alias or hidden worker input.
    """
    from series import original_source_record as OS
    if stage['id']==KIND or any(o['kind']==KIND for o in stage.get('makes',())):
        need(stage==exact_stage(project),'foreign typed audio check producer')
        return
    typed = (project.get('source') or {}).get('origin')==OS.ORIGIN
    if not typed and not any(s['id']==KIND for s in project['stages']):
        return
    records = m.d['artifacts']
    roots = {i for i,a in records.items() if a['kind']==INTENT}
    if not roots or not any(i in roots or not roots.isdisjoint(m._all_upstream(i))
                            for i in dependency_ids):
        return
    need(made.get(KIND)==[KIND] and KIND in records,'typed sound requires the current factory audio check')
    from finish import production_cels as CEL
    _replay(m,project)
    CEL.approved(None,m,[KIND])


def gate(c):
    def result(verdict,reason):
        a = c.m.d['artifacts'][c.id]
        ok = verdict=='PASS'
        return [dict(rule='TAIC-01',verdict=verdict,entity=c.id,shot='all',unit='artifact',
                     units=[c.id] if ok else [],missing_units=[] if ok else [c.id],
                     observed=str(reason)[:220],
                     expected='one original audio intent matching the pinned typed story and department profile',
                     evidence=dict(kind='measured',source='current factory receipt and exact source bytes',
                                   checker=MODULE,checker_version=RULES,artifact=c.id,
                                   version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        from manifest import Manifest
        need(c.id==KIND and c.file.resolve()==c.m.file(KIND).resolve(),'foreign factory audio check')
        live = Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        need(live.d==c.m.d,'current source records changed before audio validation')
        _replay(live,c.project)
        return result('PASS','Original narration choice and effects requirement match the typed story profile')
    except (Exception,SystemExit) as error:
        return result('FAIL',error)


REGISTRY = [dict(id='TAIC-01',family='typed-audio-intent',department='sound',
                 purpose='Check the single original narration decision against the exact typed profile',
                 applies_to=['studio'],inputs=[INTENT,'data',KIND],unit='artifact',
                 tolerance='exact source, profile and intent hashes, narration mode and required effects',
                 tolerance_source='original typed story and explicit source-bound production profile',
                 severity='blocking',checker=MODULE+':gate',
                 controls=['typed_audio_intent:test_two_stories','typed_audio_intent:test_explicit_original'],
                 faults=['typed_audio_intent:test_wrong_original','typed_audio_intent:test_removed_check',
                         'typed_audio_intent:test_wrong_factory_inputs'])]
