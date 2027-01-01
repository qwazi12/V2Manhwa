"""Two source-derived numerical layouts and disposable signed records only."""
import copy,os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_light_authoring as NL,environment_frame_plan as E,environment_light_calibration as LC
from regress.f6_motion import fixture,numeric_skeleton,S
from world import native_layout_authoring as NLA,environment_art_jobs as EJ,background_gate as BG,source_proof as SP,background_plan as B
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
from character.common import signed
import keys

class Tests(unittest.TestCase):
    def test_named_room_transition_unresolved(self):
        # Actual original source planner currently leaves the symbolic
        # support in the prior room on both of these explicit enter events.
        # This is not a production motion fixture and must remain held.
        for k,text in [(0,'A guard walks along a corridor. The guard enters a hall.'),(1,'In a station, a clerk waits by a wooden counter. The clerk enters a room.')]:
            from plan import schema as PS
            P,_,St=fixture(k,text);clock=B.MotionClock(St['hz'],St['samples_n'])
            units={u['id']:u for u in P['source']['units']};first={}
            for sh in P['shots']:
                for u in sh['units']:first.setdefault(u,sh['f'][0]*10)
            for ac in P['actions']:
                if ac['unit'] in first:first[ac['unit']]=max(first[ac['unit']],P['timing']['actions'][ac['id']]['f'][0]*10)
            V=PS.View(P);entry=[a for a in P['actions'] if a['verb']=='enter'][0]
            self.assertNotEqual(V.after[entry['id']]['people'][entry['actor']]['support'],entry['target']+'_ground')
            loc=P['places'][0]['id'];M={'objects':[{'id':o['id']} for o in St['objects']+St['things']],'surfaces':St['surfaces']}
            L={'objects':[dict(id=o['id'],location=loc) for o in M['objects']],'shots':[dict(id=q['id'],location=loc) for q in P['shots']]}
            with self.assertRaisesRegex(NLA.Hold,'cross-location transition lacks resolved native destination support'):
                NLA.source_locations(P,M,L,units,first,clock)

    def test_two_native_layouts_source_grant_lifecycle(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t).resolve();home=base/'project';home.mkdir();trust,people=keys.make(base/'keys',{'owner':'owner','reviewer':'reviewer'})
                m=Manifest(home/'manifest.json',project='native-light-fixture-'+str(k),trust=trust);project=dict(name=m.project,stages=[])
                P,_,St=fixture(k,None if k==0 else 'In a station, a clerk waits by a wooden counter. The clerk looks at a clock.');paths={n:numeric_skeleton(base,n) for n in ('small','tall')}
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
                        def review(p):
                            m.record('layout-request',NLA.OWNER,'PASS',NLA.owner_evidence(p),NLA.OWNER_RULE,by=people['owner'])
                            m.record('layout-request',NLA.REVIEW,'PASS',NLA.reviewer_evidence(p),NLA.REVIEW_RULE,by=people['reviewer'])
                        # Prior response allowed a separately authored adjacent
                        # room with valid geometry and signed assumptions to
                        # contradict the exact source-named room.
                        for fault in ('set','shot',*(['prop'] if k else [])):
                            wrong=copy.deepcopy(L);room='fixture-other-room'
                            wrong['locations'].append(dict(copy.deepcopy(wrong['locations'][0]),id=room))
                            if fault=='set':next(o for o in wrong['objects'] if o['role']=='set-static')['location']=room
                            elif fault=='prop':next(o for o in wrong['objects'] if o['role']=='prop')['location']=room
                            else:wrong['shots'][0]['location']=room
                            for rate in Pic['fps']:B.Layout(M,wrong,Pic,C,clock,B.export_rate(rate),*Pic['size'])
                            ww,vv=NLA.expected(wrong,clock.terminal_i,shots)
                            bad=dict(packet,layout=wrong,claims=[dict(**x,relation='engineering-assumption',evidence=dict(artifact=req['context']['story'],unit=u,span=[0,len(text)],quote=text,method='author-choice',units=SP.field_units(key,vv[key]),reason='explicit disposable numeric alternate room hypothesis')) for key,x in sorted(ww.items())])
                            # These exact signatures and field claims are valid
                            # structurally but cannot override source location.
                            review(bad)
                            live,c,rec=CW.selected_tree(m,ROOT,project,['layout-request'],[])
                            with self.assertRaisesRegex(ValueError,'contradictory location'):
                                NLA.result(live,c,rec,['layout-request'],[])
                        review(packet)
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
                    from studio import policy as PL
                    import gateset as GS
                    self.assertEqual(GS.run_gates(m,'light-request',PL.POLICY,ctx).get('light-authoring-request'),'PASS')
                    self.assertEqual(PL.POLICY['human'][NL.OWNER],'owner');self.assertEqual(PL.POLICY['human'][NL.REVIEW],'reviewer')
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
                    bad=copy.deepcopy(pp);bad['request']['id']='foreign'
                    m.record('light-request',NL.OWNER,'PASS',NL.owner_evidence(bad),NL.OWNER_RULE,by=people['owner'])
                    m.record('light-request',NL.REVIEW,'PASS',NL.reviewer_evidence(bad),NL.REVIEW_RULE,by=people['reviewer'])
                    self.assertEqual(E.light_gate(ctx)[0]['verdict'],'FAIL')
                    m.record('light-request',NL.OWNER,'PASS',NL.owner_evidence(pp),NL.OWNER_RULE,by=people['owner'])
                    m.record('light-request',NL.REVIEW,'PASS',NL.reviewer_evidence(pp),NL.REVIEW_RULE,by=people['reviewer'])
                    # No current source grant => no source light metadata,
                    # and renewal cannot transfer a stale signed request.
                    m.source('DISPOSABLE source permission withdrawn',False,people['owner'])
                    self.assertEqual(E.light_gate(ctx)[0]['verdict'],'NEEDS REVIEW')
                    m.source('DISPOSABLE source scope renewed',True,people['owner'])
                    self.assertEqual(E.light_gate(ctx)[0]['verdict'],'FAIL')
                    print('NATIVE LIGHT SOURCE CYCLE',k,oldpin['version'],current['version'],oldpin['sha256']==current['sha256'],oldpin['fp']!=current['fp'],flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
