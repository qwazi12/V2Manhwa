"""Declare the existing original narrator review chain before source approval.

Only the alignment JSON is inspected here. The original recording is an
unverified path and hash until separate source preflight and authorization.
The private review and local timing stages always travel with its declaration.
"""
from pathlib import Path

from motion import worker as W
from narration import scene_local_timing as L, scene_narration_pre_native as PN
from plan import story, story_scene_assembly as SA, story_scene_jobs as SJ
from studio import department_work_roster as DW
from studio import department_graph as DG, production_contract as PC, project_factory as PF
from studio import reader_stage_requests as RS, run as RUN, typed_audio_intent as TAI

G, J, need = L.G, PN.J, PF.need
META = 'narration-metadata'
AUDIO = 'narration-audio'


def requested(spec):
    """Legacy single-plan narration sets remain unapplied on this route."""
    n = spec.get('narration')
    return spec.get('typed_scene_source_authority') is True and type(n) is dict and 'metadata' in n


def _references(n,home,project):
    need(set(n)=={'metadata','audio'}, 'exact original narration metadata and audio pins required')
    used = {Path(f).resolve() for s in project['stages'] for f in s.get('files',())}
    for key,suffix in (('metadata','.json'),('audio','.wav')):
        ref = n[key]
        need(type(ref) is dict and set(ref)=={'path','sha256'} and type(ref['path']) is str
             and W.ishex(ref['sha256']), 'expected pinned original narration '+key)
        p = Path(ref['path'])
        need(p.is_absolute() and p.is_relative_to(home) and str(p)==ref['path'] and p.resolve()==p
             and p.suffix.lower()==suffix and PF.ID.fullmatch(p.stem) and p not in used,
             'distinct project-local original narration '+key+' required')
        used.add(p)
    need(Path(n['metadata']['path']).stat().st_nlink==1,'aliased original narrator document')
    raw = PF.ref_bytes(n['metadata'],home,META)
    md = W.exact_json(raw,META)
    need(type(md) is dict and type(md.get('alignment')) is dict
         and md['alignment']['input_sha256']['audio']==n['audio']['sha256']!=n['metadata']['sha256'],
         'original alignment does not identify this recording')
    return md


def _predecessors(spec,project,home):
    TAI.exact_stage(project,home)
    roots = TAI._roots(project,home)
    need([dict(path=p,sha256=h) for _,p,h in roots]==
         [spec['audio_intent'],spec['department_profile'],spec['source']['ref']],
         'foreign original narration profile, intent or source')
    need(RS.prepared_bindings(project,home).get('reading-comparison')==[RS.READ],
         'original narrator requires the complete native reader protocol')
    by,out,_,_,selected,guards = PC.project_structure(project,RUN.PL.POLICY,DG.ROOT,home)
    kinds = [o['kind'] for items in out.values() for o in items]
    need(not set(kinds).intersection((G.R.SOURCE,G.AUDIO,G.R.KIND,PN.KIND,G.KIND,L.KIND)),
         'duplicate or conflicting original narrator evidence')
    expected = ['story-source','story-reading']
    for mod in (J.SR,L.JR,J):
        sid = mod.KIND
        st = by[sid]
        need(kinds.count(sid)==1 and st.get('diagnostic') is True and not guards[sid]
             and st['run']==['{py}',mod.WORKER,mod.MODE] and st['makes']==[mod.declaration(sid)]
             and list(selected[sid])==expected, 'foreign original narrator scene chain')
        expected = [sid]
    return out[TAI.ROOTS[0]][0]['id']


def attach(spec,project,home,source_stage,inputs,hold,text,reading):
    """Factory hook after its reader graph, audio intent and other source roots."""
    if not requested(spec):
        return
    home = Path(home).resolve()
    profile = TAI._active(spec,home)
    need(profile and profile['audio_mode']=='spoken' and not spec.get('retime_narration'),
         'original spoken typed source required without retiming')
    intent_id = _predecessors(spec,project,home)
    intent = TAI._intent(TAI._read(spec['audio_intent'],home,TAI.INTENT),'spoken')
    n = spec['narration']
    md = _references(n,home,project)
    src = story.text_source(text,'typed story')
    assembly = SA.compile(src,reading)
    jobs = SJ.compile(src,reading,assembly)
    join = J.JOIN.compile(src,reading,assembly,jobs)
    DW.pinned_profile(profile,src['sha256'],join['reading_sha256'],join['join_sha256'])
    try:
        req = PN.requirements(src,reading,assembly,jobs,join,md,intent)
    except (ArithmeticError,AttributeError,IndexError) as e:
        raise PF.FactoryError('invalid original narration alignment') from e
    need(not req['review_scope']['gap_ownership']['missing_local_source_fragments']
         and req['source_quote_ownership_complete'] is True
         and req['source_dialogue_review_scope']['source_timing_relation_identity_complete'] is True,
         'unresolved original scene gap, speaker or source timing ownership')
    meta = source_stage(META,n['metadata'],G.R.SOURCE,given=True,department='sound')
    # The generic factory hashes even a given file. Defer the recording's
    # bytes to the existing exact preflight, source grant and private runner.
    path = n['audio']['path']
    audio = dict(id='src-'+AUDIO,kind=G.AUDIO,department='sound',files=[path],
                 assets={path:{'sha256':n['audio']['sha256'],'is':'exact caller-pinned '+AUDIO}})
    aid, = RUN.stage_artifact_ids(audio,home)
    requests = []
    for mod,deps,ids in (
            (PN,[J.KIND,meta['stage'],TAI.ROOTS[0]],[J.KIND,meta['id'],intent_id]),
            (G,[PN.KIND,audio['id']],[PN.KIND,aid]),
            (L,[G.KIND,L.JR.KIND],[G.KIND,L.JR.KIND])):
        requests.append(dict(id=mod.KIND,mode=mod.MODE,needs=deps,inputs=ids,params=dict(output_id=mod.KIND)))
    stages = project['stages']
    result = DG.extend(dict(project,stages=stages+[audio]),requests,home)
    tail = result['project']['stages'][len(stages):]
    need(len(tail)==4 and tail[0]==audio and all(s.get('diagnostic') is True for s in tail[1:])
         and [RUN.media_stage(s) for s in tail[1:]]==[False,True,True],
         'original narrator stages must retain diagnostic and private scope')
    stages.extend(tail)
    inputs[AUDIO] = dict(n['audio'],id=aid,stage=audio['id'])
    hold(G.REVIEW,'Original audio pin is unverified. Current source and private grants and independent '
         'listening, transcript, gap and source review are required.')
    hold('SNL-02','Diagnostic narrator timing only. Local speech and native action review are still required.')
