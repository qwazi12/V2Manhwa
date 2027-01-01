"""Data-only exact source-local light request and imported design.
Current numeric geometry and independent source claims are real fixture
calculations; signer/owner/approval standing explicitly inert mocks only.
No physical calibration, media, real signatures or provider.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_light_authoring as NL,environment_frame_plan as EF
from world import native_layout_authoring as NLA,source_proof as SP,background_plan as B,background_gate as BG
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as CAM,scene_ordinary_geometry as OG,worker as W
from studio import scene_ordinary_plan as OP
from series import scene_asset_source as SA
from regress.scene_ordinary_geometry import docs
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import pin
from plan import readings as RD,story
from regress.f5_source_plan_effects import entity,event

def material_source(k):
    a,b,c,d,ma,mb=('Nia','Sol','gallery','workshop','stone','wooden') if not k else ('Ivo','Uma','station','library','brick','marble')
    text=f'In a {ma} {c}, {a} waits. In a {mb} {d}, {b} waits.'
    def rows(p):
        return [dict(entity(p+'room',1,'a '+ma+' '+c,'place',c),traits=[ma]),entity(p+'actor',1,a,'person',a),event(p+'wait',1,'waits','wait',p+'actor',places=[['in',p+'room']]),dict(entity(p+'otherroom',2,'a '+mb+' '+d,'place',d),traits=[mb]),entity(p+'otheractor',2,b,'person',b),event(p+'otherwait',2,'waits','wait',p+'otheractor',places=[['in',p+'otherroom']])]
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text);raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for x in raw:RD.register(reg,x,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']

class Tests(unittest.TestCase):
    def test_two_source_local_light_contexts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n in (0,1):
                h=Path(tmp)/str(n);h.mkdir();text,src,reader=material_source(n);args=case(text,h,scene_index=n,source_pair=(src,reader))
                from motion import layout_requirements as Q,stage as ST,solve as SOL
                from plan import story_scene_assembly as SSA
                from regress.f6_motion import numeric_skeleton
                # Actual approved local metric pipeline currently refuses the
                # exact material evidence. Keep this as a negative. The pure
                # numerical control below uses explicit fixture geometry only.
                self.assertRaises(Q.Hold,docs,args,explicit=True)
                scene=SSA.compile(src,reader)['scenes'][n];P=scene['plan'];who=P['characters'][0]['id'];face=P['places'][0]['surfaces'][0]['id'];name='tall' if n==0 else 'small'
                layout0=dict(people={who:dict(skeleton=name,at=[0,0],surface=face,facing=0)},surfaces={face:dict(object='floor',friction=dict(value=.8,source='explicit fixture engineering'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='floor',static=True,p=[0,0,0],q=[1,0,0,0])],requests={})
                S=ST.from_plan(P,layout0);self.assertFalse(S['unresolved'],S['unresolved'])
                M,C,ref=SOL.solve_bundle(S,{name:numeric_skeleton(h,name)},width=160,height=120);self.assertIsNotNone(M,ref)
                rec={};A={};stages=[]
                def put(i,k,d,parents=()):
                    b=W.canon(d)+(b'' if k=='plan-2' else b'\n');f=h/(i+'.json');f.write_bytes(b);a=dict(pin(i,k,W.sha(b)),draft=False,parents=[{'id':j} for j in parents]);rec[i]=(f,a);A[i]=a;return SP.pin(a)
                raw=h/'original.txt';raw.write_text(text);A['raw']=dict(pin('raw','data',W.sha(raw.read_bytes())),draft=False,parents=[]);rec['raw']=(raw,A['raw'])
                si=put('story','story-source',src,['raw']);ri=put('reading','story-reading',reader,['raw','story']);source_event='fixture-grant'
                au=put('authority',SA.SOURCE,dict(fixture=True),['raw','story','reading'])
                rt=put('runtime',RT.PLAN,dict(fixture=True),['authority','story','reading']);pi=put('plan','plan-2',P,['runtime']);sp=put('stage','stage',S,['plan'])
                mi=put('motion','motion',M,['stage']);put('camera','camera',C,['motion','stage'])
                projection=dict(runtime=rt,source=si,reading=ri,scene=scene['id'],source_event=source_event,source_units=scene['source_units'],global_frames=scene['global_frames'],global_native_range=scene['window']['native_range'])
                Pic=dict(format='picture-plan-2',size=[160,120],fps=[24,48,60],shots=[dict(id=x['id'],i=x['i']) for x in C['shots']]);put('picture','picture-plan',Pic,['motion','camera'])
                put('directives','world-directives',dict(format='world-directives-1',fixture=True),['plan','stage','motion'])
                stages.extend([dict(id='op',run=['{py}',OP.WORKER,OP.MODE],makes=[OP.declaration('plan')],inputs=['runtime']),dict(id='og',run=['{py}',OG.WORKER,OG.STAGE],makes=[OG.declaration(OG.STAGE,'stage')],inputs=['plan','layout','runtime-stage']),dict(id='sa',run=['{py}',SA.WORKER,SA.SOURCE],makes=[SA.declaration(SA.SOURCE,'authority')],inputs=['raw','story','reading'])])
                def up(i):
                    seen=set()
                    for x in A[i]['parents']:seen.add(x['id']);seen.update(up(x['id']))
                    return seen
                m=NS(d=dict(artifacts=A,source=dict(event=source_event,scope={},origin='original-typed-story',by='fixture-owner',key_id='fixture-owner-key')),source_ok=lambda:True,_upstream=up,verdict=lambda *a:True)
                c=NS(root=ROOT,project={'stages':stages},m=m);sel=['story','plan','stage','motion','camera','picture','directives','authority']
                with patch.object(SP.MA,'stage_scope',side_effect=lambda *a,**k:nullcontext()),patch.object(SP.MA,'active'),patch.object(OP,'gate',return_value=[{'verdict':'PASS'}]),patch.object(SA,'gate',return_value=[{'verdict':'PASS'}]),patch.object(NLA.PC,'approved'):
                    values,clock,units,first,shots=SP.numeric_context_values(dict(story=scene['source'],plan=P,stage=S,motion=M));C0=dict(story=si,plan=pi,stage=sp,motion=mi);req=dict(context=C0,source_projection=projection)
                    rp=put('layout-request',NLA.REQUEST,req,sel);loc=P['places'][0]['id'];materials={s['material'] for s in M['surfaces']}
                    self.assertEqual(materials,{'stone'} if n==0 else {'marble'})
                    layout=dict(format=B.LAYOUT,scene=scene['id'],parents={k:BG.pin(A[i]) for k,i in [('motion','motion'),('camera','camera'),('plan','picture')]},locations=[dict(id=loc,palette={mat:[90,100,110] for mat in materials},sky=None,states=[dict(i=i,id='fixture-state',weather='fixture-state',lighting='fixture-light') for i in range(M['samples_n'])])],objects=[dict(id=o['id'],location=loc,role='set-static') for o in M['objects']],surface_materials={s['id']:s['material'] for s in M['surfaces']},anchors=[],shots=[dict(id=x['id'],location=loc) for x in C['shots']])
                    u=min(first,key=first.get);t=units[u]['text'];want,vals=NLA.expected(layout,clock.terminal_i,shots)
                    packet=dict(format=NLA.PACKET,request=rp,author='fixture-owner',layout=layout,claims=[dict(**v,relation='engineering-assumption',evidence=dict(artifact=si,unit=u,span=[0,len(t)],quote=t,method='author-choice',units=SP.field_units(k,vals[k]),reason='explicit numeric fixture design only')) for k,v in sorted(want.items())])
                    _,claims=NLA.claims(packet,req,values,clock,units,first,shots,{})
                    d=dict(context=C0,source_projection=req['source_projection'],claims=[claims[k] for k in sorted(claims)],layout=layout)
                    put('layout-result',NLA.RESULT,d,['layout-request']);lp=put('layout','background-layout',layout,['layout-request','layout-result','motion','camera','picture'])
                    # Signed NLA result standing mocked only; actual source
                    # claims and all-rate finite geometry above independently computed.
                    with patch.object(NLA,'authored',return_value={'ledger':d}):
                        q=NL.request(m,c,rec,['layout','story'],[]);self.assertEqual(q['source_projection'],req['source_projection']);self.assertEqual(q['sources'],[si]);self.assertGreater(q['source_claim_count'],0);self.assertFalse(q['physical_light_verified'])
                        self.assertRaises(ValueError,NL.request,m,c,rec,['layout','raw'],[])
                        self.assertRaises(ValueError,NL.request,m,c,rec,['layout','raw','story'],[])
                        bad=copy.deepcopy(d);bad['claims']=[x for x in bad['claims'] if '/states/' not in x['path']];self.assertRaises(ValueError,NL.local_claim_scope,bad,layout,si)
                        bad=copy.deepcopy(d);rr=next(x for x in bad['claims'] if '/states/' in x['path']);rr['evidence']['unit']='foreign';self.assertRaises(ValueError,NL.local_claim_scope,bad,layout,si)
                        _,_,L,_=NL.layout_context(m,c,rec,['layout','story'],[]);qid=put('light-request',NL.REQUEST,q,['layout','story'])
                        face=next(iter(layout['surface_materials']));states=[dict(location=loc,state='fixture-state',lighting='fixture-light',toward_world=[0,1,0],opacity_u8=120,casters={face:dict(material=next(iter(materials)),opacity='unknown')},receivers=[face])]
                        p=dict(format=NL.PACKET,request=qid,author='fixture-owner',states=states,physical=None);owner=dict(by='fixture-owner',key_id='fixture-owner-key',event='owner-fixture',evidence=NL.owner_evidence(p));reviewer=dict(by='fixture-reviewer',key_id='fixture-reviewer-key',event='review-fixture',evidence=NL.reviewer_evidence(p))
                        with patch.object(NL,'signed',side_effect=lambda *a:owner if a[-1]=='owner' else reviewer):
                            z,ss,_,_=NL.result(m,c,rec,['layout','light-request','story'],L);self.assertEqual(z['format'],NL.LOCAL_FORMAT);self.assertEqual(z['source_projection'],q['source_projection']);self.assertIsNone(z['physical']);self.assertEqual(ss[(loc,'fixture-state')]['casters'][face]['opacity'],'unknown')
                        with patch.object(NL,'signed',side_effect=lambda *a:owner if a[-1]=='owner' else dict(reviewer,by=' Fixture-owner ')):
                            self.assertRaises(ValueError,NL.result,m,c,rec,['layout','light-request','story'],L)
    def test_exact_scoped_light_design(self):
        from studio import run as RUN,department_graph as DG,role_output as RO
        for i in ('first','second'):
            w,d,o=DG.declaration(EF.LIGHT,i,{'output_id':i,'scoped':True});s=dict(id=i,run=['{py}',w,EF.LIGHT],inputs=['layout','request','story'],makes=o)
            self.assertEqual(RUN.coordinator_mode(s),EF.LIGHT)
            s['makes'][0]['path']=RO.scoped('other',EF.LIGHT_PATH);self.assertRaises(ValueError,RUN.coordinator_mode,s)
if __name__=='__main__':unittest.main()
