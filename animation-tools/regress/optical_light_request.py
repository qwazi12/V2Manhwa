"""Two source-derived numerical layouts and disposable signed records only."""
import copy,os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_light_authoring as NL,environment_frame_plan as E,environment_light_calibration as LC,optical_light_request as R,optical_physical_light as O
from regress.f6_motion import fixture,numeric_skeleton,S
from world import native_layout_authoring as NLA,environment_art_jobs as EJ,background_gate as BG,source_proof as SP,background_plan as B
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
from character.common import signed
import keys

class Tests(unittest.TestCase):
    def test_two_source_cycles(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'})
                m=Manifest(home/'manifest.json',project='native-light-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                P,_,St=fixture(k);paths={n:numeric_skeleton(base,n) for n in ('small','tall')}
                # Original synthetic numerical material assumptions only.
                for f in St['surfaces']:f['material']='fixture-stone' if not k else 'fixture-wood'
                for r in St['things']:r['material']='fixture-wood'
                M,C,why=S.solve_bundle(St,paths,width=160,height=120);self.assertIsNotNone(M,why)
                Pic=dict(format='picture-plan-2',size=[160,120],fps=[24,48,60],shots=[dict(id=q['id'],i=q['i']) for q in C['shots']])
                def put(i,kind,d,parents=(),draft=False):
                    path=str(Path('.store')/(i+'-stage')/'fixture-generation'/NL.declaration(i)['path']) if kind==NL.REQUEST else i+'.json';f=home/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(d if type(d) is bytes else W.canon(d)+b'\n');m.register(i,kind,path,parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
                put('source','data',dict(format='fixture-source-root',text=P['source']))
                put('story','story-source',P['source'],['source']);put('plan','plan-2',P,['story']);put('source-record','original-story-source-record',dict(format='original-story-source-record-1',fixture=True),['story','plan'])
                put('stage','stage',St,['plan']);put('motion','motion',M,['stage']);put('camera','camera',C,['motion','stage']);put('picture','picture-plan',Pic,['motion','camera'])
                put('world-proof','world-source-evidence',dict(format='fixture-world-source-evidence',fixture=True),['source','plan','stage'])
                put('directives','world-directives',dict(format='world-directives-1',fixture=True),['plan','stage','world-proof'])
                source=['story','plan','stage','motion','camera','picture','directives','source-record']
                m.source('DISPOSABLE synthetic numerical source grant',True,people['owner'])
                loc=P['places'][0]['id'];materials={s['material'] for s in M['surfaces']}
                L=dict(format=B.LAYOUT,scene='fixture-scene',parents={k:BG.pin(m.d['artifacts'][i]) for k,i in (('motion','motion'),('camera','camera'),('plan','picture'))},
                    locations=[dict(id=loc,palette={mat:[80,90,100] for mat in materials},sky=None,states=[dict(i=i,id='fixture-day',weather='fixture-calm',lighting='fixture-daylight') for i in range(M['samples_n'])])],
                    objects=[dict(id=o['id'],location=loc,role='prop' if o['id'] in M['things'] else 'set-static') for o in M['objects']],
                    surface_materials={s['id']:s['material'] for s in M['surfaces']},anchors=[],shots=[dict(id=q['id'],location=loc) for q in C['shots']])
                # Actual layout authoring signatures on the existing request.
                # Only upstream actor/source standing is simulated, never
                # actual physical/visual measurements or owner keys.
                with patch.object(PC,'approved'):
                    def layout():
                        live,c,rec=CW.selected_tree(m,ROOT,project,source,[]);req=NLA.request(live,c,rec,source,[])
                        _,_,_,clock,units,first,shots,*_=NLA.numeric_context(live,c,rec,source,[])
                        put('layout-request',NLA.REQUEST,req,source)
                        u=min(first,key=lambda z:first[z]);text=units[u]['text'];expected,values=NLA.expected(L,clock.terminal_i,shots)
                        packet=dict(format=NLA.PACKET,request=PC.pin(m.d['artifacts']['layout-request']),author='owner',layout=L,
                                    claims=[dict(**x,relation='engineering-assumption',evidence=dict(artifact=req['context']['story'],unit=u,span=[0,len(text)],quote=text,method='author-choice',units=SP.field_units(key,values[key]),reason='explicit disposable fixture numeric layout; no real artwork')) for key,x in sorted(expected.items())])
                        m.record('layout-request',NLA.OWNER,'PASS',NLA.owner_evidence(packet),NLA.OWNER_RULE,by=people['owner'])
                        m.record('layout-request',NLA.REVIEW,'PASS',NLA.reviewer_evidence(packet),NLA.REVIEW_RULE,by=people['reviewer'])
                        live,c,rec=CW.selected_tree(m,ROOT,project,['layout-request'],[]);d=NLA.result(live,c,rec,['layout-request'],[])
                        put('layout-result',NLA.RESULT,d,['layout-request'])
                        ids=['motion','camera','picture','layout-request','layout-result'];live,c,rec=CW.selected_tree(m,ROOT,project,ids,[]);raw=EJ.layout_adopt(live,c,rec,ids,[])
                        return put('layout','background-layout',raw,ids)
                    old=layout();oldpin=PC.pin(m.d['artifacts']['layout']);oldraw=old.file.read_bytes();event=m.d['source']['event']
                    states=[dict(location=loc,state='fixture-day',lighting='fixture-daylight',toward_world=[0,1,0],opacity_u8=100,
                                receivers=sorted(s['id'] for s in M['surfaces'] if s['object'] not in M['things']),
                                casters={s['id']:dict(material=s['material'],opacity='opaque') for s in M['surfaces']})]
                    oldintent=dict(format=E.LIGHT+'-1',layout=oldpin,sources=[PC.pin(m.d['artifacts']['world-proof'])],states=states,authority='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE',owner=None,reviewer=None)
                    for role in ('owner','reviewer'):oldintent[role]=signed(E.light_facts(m.project,oldintent,m.d['artifacts']['layout'],role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                    E.verify_light_signatures(m,oldintent,m.d['artifacts']['layout'])
                    put('legacy-late-intent',E.INTENT,oldintent)
                    self.assertFalse(m.source_ok())
                    m.source('DISPOSABLE regrant exposes late raw root cycle',True,people['owner']);self.assertTrue(m.source_ok());self.assertNotEqual(event,m.d['source']['event'])
                    now=layout();current=PC.pin(m.d['artifacts']['layout'])
                    self.assertEqual(oldraw,now.file.read_bytes());self.assertNotEqual(oldpin,current)
                    with self.assertRaises(ValueError):E.verify_light_signatures(m,oldintent,m.d['artifacts']['layout'])
                    # New actual current layout request is derived metadata,
                    # hence does not enlarge the owner source grant.
                    rids=['layout','world-proof'];o=NL.declaration('light-request');project['stages'].append(dict(id='light-request-stage',run=['{py}',NL.WORKER,NL.REQUEST],inputs=rids,makes=[o]))
                    out=home/'.staging'/('fixture-'+str(os.getpid()))/'light-request-1';out.mkdir(parents=True)
                    source_before=copy.deepcopy(m.d['source'])
                    from studio import run as RUN
                    self.assertEqual(RUN.coordinator_mode(project['stages'][-1]),NL.REQUEST);self.assertFalse(RUN.media_stage(project['stages'][-1]))
                    RUN.coordinator_call(NL.REQUEST,m,project,rids,[],out,declared=o)
                    ctx=put('light-request',NL.REQUEST,(out/o['path']).read_bytes(),rids)
                    self.assertTrue(m.source_ok());self.assertEqual(m.d['source'],source_before)
                    self.assertEqual(NL.gate(ctx)[0]['verdict'],'PASS')
                    pp=dict(format=NL.PACKET,request=PC.pin(m.d['artifacts']['light-request']),author='owner',states=states,physical=None)
                    lid,_,layout_now,_=NL.layout_context(*CW.selected_tree(m,ROOT,project,rids,[]),rids,[])
                    legacy=['layout','legacy-late-intent','world-proof'];ll,cc,rr=CW.selected_tree(m,ROOT,project,legacy,[])
                    with self.assertRaisesRegex(ValueError,'late native light authoring request'):E.selected_light(cc,ll,rr,legacy,layout_now)
                    ids=['layout','light-request','world-proof'];live,c,rec=CW.selected_tree(m,ROOT,project,ids,[])
                    with self.assertRaises(PC.Hold):E.selected_light(c,live,rec,ids,layout_now)
                    m.record('light-request',NL.OWNER,'PASS',NL.owner_evidence(pp),NL.OWNER_RULE,by=people['owner'])
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,ids,[])
                    with self.assertRaises(PC.Hold):E.selected_light(cc,ll,rr,ids,layout_now)
                    m.record('light-request',NL.REVIEW,'PASS',NL.reviewer_evidence(pp),NL.REVIEW_RULE,by=people['owner'])
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,ids,[])
                    with self.assertRaises(ValueError):E.selected_light(cc,ll,rr,ids,layout_now)
                    m.record('light-request',NL.REVIEW,'PASS',NL.reviewer_evidence(pp),NL.REVIEW_RULE,by=people['reviewer'])
                    lo=dict(id='light',kind=E.LIGHT,path=E.LIGHT_PATH);folder=home/'.staging'/('fixture-'+str(os.getpid()))/'light-1';folder.mkdir(parents=True)
                    project['stages'].append(dict(id='light-stage',run=['{py}','render/environment_frame_plan.py','environment-light-design'],inputs=ids,makes=[lo]))
                    self.assertEqual(RUN.coordinator_mode(project['stages'][-1]),'environment-light-design');self.assertFalse(RUN.media_stage(project['stages'][-1]))
                    RUN.coordinator_call('environment-light-design',m,project,ids,[],folder,declared=lo)
                    ctx=put('light',E.LIGHT,(folder/E.LIGHT_PATH).read_bytes(),ids);doc=E.RPV.jd({ctx.id:(ctx.file,m.d['artifacts'][ctx.id])},ctx.id)
                    self.assertEqual(doc['format'],NL.FORMAT);self.assertEqual(doc['layout'],current);self.assertIsNone(doc['physical'])
                    self.assertTrue(m.source_ok());self.assertEqual(m.d['source'],source_before)
                    self.assertEqual(E.light_gate(ctx)[0]['verdict'],'PASS');self.assertEqual(LC.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                    def optics():
                        pin=lambda i:PC.pin(m.d['artifacts'][i]);shot=C['shots'][0]['id'];i=0
                        camera=pin('camera');camera['fingerprint']=camera.pop('fp')
                        # Downstream art/receiver records are explicitly synthetic
                        # metadata controls: no observer, media or measurement is
                        # supplied; only real source-grant/layout/light replay.
                        put('render', 'renderrequest',dict(inputs={'camera':camera},rates={'24':{'frames':[{'shot':shot,'i':i}]}}),['camera','light'])
                        put('package',O.ER.KIND,dict(fixture=True),['render','layout'])
                        row=dict(request=pin('render'),package=pin('package'),rate='24',shot=shot,i=i)
                        put('observation',O.EV.KIND,row,['render','package'])
                        put('depth',O.N.KIND,dict(row,environment_observation=pin('observation')),['render','package','observation'])
                        return ['render','package','observation','depth','camera','light'],shot
                    base_ids,shot=optics();o=dict(id='physical-proof',kind=O.KIND,path='optical-light/physical-proof.json',fps=24,shot=shot,frames=[0,0],logical='all')
                    oldpins=[PC.pin(m.d['artifacts'][x]) for x in base_ids]
                    late=dict(format=O.INTENT+'-1',output=o,inputs=oldpins,capability='UNENROLLED',measurement={},owner=None,reviewer=None)
                    for role in ('owner','reviewer'):late[role]=signed(O.facts(m,late,role),people[role],'2027-01-01T00:00:00Z',uuid.uuid4().hex)
                    O.OP.signatures(m,late,O.facts)
                    put('legacy-physical-root',O.INTENT,late);self.assertFalse(m.source_ok())
                    m.source('DISPOSABLE physical measurement root regrant',True,people['owner'])
                    layout()
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,rids,[]);req=NL.request(ll,cc,rr,rids,[])
                    put('light-request',NL.REQUEST,req,rids)
                    pp['request']=PC.pin(m.d['artifacts']['light-request'])
                    m.record('light-request',NL.OWNER,'PASS',NL.owner_evidence(pp),NL.OWNER_RULE,by=people['owner'])
                    m.record('light-request',NL.REVIEW,'PASS',NL.reviewer_evidence(pp),NL.REVIEW_RULE,by=people['reviewer'])
                    ll,cc,rr=CW.selected_tree(m,ROOT,project,ids,[]);_,_,layout_now,_=NL.layout_context(*CW.selected_tree(m,ROOT,project,rids,[]),rids,[])
                    doc,_,_,_=NL.result(ll,cc,rr,ids,layout_now);put('light',E.LIGHT,doc,ids)
                    base_ids,shot=optics();newpins=[PC.pin(m.d['artifacts'][x]) for x in base_ids]
                    self.assertNotEqual(oldpins,newpins);self.assertNotEqual(oldpins[0]['fp'],newpins[0]['fp'])
                    with self.assertRaises(ValueError):O.intent_shape(late,o,newpins)
                    ro=R.declaration('measurement-request',24,shot,0)
                    project['stages'] += [dict(id='measurement-request-stage',run=['{py}',R.WORKER,R.KIND],inputs=base_ids,makes=[ro]),dict(id='physical-proof-stage',run=['{py}',O.WORKER,O.KIND],inputs=[*base_ids,ro['id']],makes=[o])]
                    source_before=copy.deepcopy(m.d['source'])
                    output=home/'.staging'/('fixture-'+str(os.getpid()))/'measurement-1';output.mkdir(parents=True)
                    from studio import run as RUN
                    self.assertEqual(RUN.coordinator_mode(project['stages'][-2]),R.KIND);self.assertFalse(RUN.media_stage(project['stages'][-2]));self.assertTrue(RUN.media_stage(project['stages'][-1]))
                    RUN.coordinator_call(R.KIND,m,project,base_ids,[],output,declared=ro)
                    path=str(Path('.store')/'measurement-request-stage'/'fixture-generation'/ro['path']);target=home/path;target.parent.mkdir(parents=True);target.write_bytes((output/ro['path']).read_bytes())
                    m.register(ro['id'],R.KIND,path,parents=base_ids,shot=shot,frames=[0,0]);ctx=Ctx(ROOT,project,target,m=m,id=ro['id'])
                    self.assertEqual(R.gate(ctx)[0]['verdict'],'PASS');self.assertEqual(m.d['source'],source_before);self.assertTrue(m.source_ok())
                    from studio import policy as PL
                    import gateset as GS
                    self.assertEqual(GS.run_gates(m,ro['id'],PL.POLICY,ctx).get('physical-light-request'),'PASS')
                    rpin=PC.pin(m.d['artifacts'][ro['id']]);packet=dict(format=R.PACKET,request=rpin,output=o,capability='UNENROLLED',measurement={})
                    allids=[*base_ids,ro['id']]
                    def qualify():
                        ll,cc,rr=CW.selected_tree(m,ROOT,project,allids,[])
                        return O.qualify(ll,cc,rr,allids,o)
                    with self.assertRaisesRegex(PC.Hold,'owner/reviewer'):qualify()
                    m.record(ro['id'],R.OWNER,'PASS',R.owner_evidence(packet),R.OWNER_RULE,by=people['owner'])
                    m.record(ro['id'],R.REVIEW,'PASS',R.reviewer_evidence(packet),R.REVIEW_RULE,by=people['owner'])
                    with self.assertRaises(ValueError):qualify()
                    m.record(ro['id'],R.REVIEW,'PASS',R.reviewer_evidence(packet),R.REVIEW_RULE,by=people['reviewer'])
                    with patch.object(O,'exact_frame_sources',side_effect=AssertionError('instrument unavailable, no measurement access')):
                        with self.assertRaisesRegex(PC.Hold,'instrument not enrolled'):qualify()
                    bad=copy.deepcopy(packet);bad['request']['id']='foreign'
                    m.record(ro['id'],R.OWNER,'PASS',R.owner_evidence(bad),R.OWNER_RULE,by=people['owner'])
                    m.record(ro['id'],R.REVIEW,'PASS',R.reviewer_evidence(bad),R.REVIEW_RULE,by=people['reviewer'])
                    with self.assertRaises(ValueError):qualify()
                    m.source('DISPOSABLE revoked grant',False,people['owner'])
                    self.assertEqual(R.gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                    m.source('DISPOSABLE renewed grant',True,people['owner'])
                    self.assertEqual(R.gate(ctx)[0]['verdict'],'FAIL')
                    print('PHYSICAL MEASUREMENT SOURCE CYCLE',k,oldpins[0]['fp']!=newpins[0]['fp'],flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
