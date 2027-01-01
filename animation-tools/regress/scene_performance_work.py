"""Actual independent source comparison + numeric actor metadata controls.
No media, model, provider, real owner or reviewer signature.
"""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'character')]
from assets import scene_performance_work as P
from plan import story,readings as RD,story_scene_assembly as SA,schema as X
from regress.scene_intrinsic_binding import fixture,pin
from character import fixture as FX,skeleton as SK
from f_component_jobs import data
from motion import worker as W
T='2027-01-01T06:00:00Z'

def source(name,other,loc,dest,word):
    text=f'In a {loc}, {name} waits. In the {loc}, a clerk waits. {name} smiles. {name} says "{word}" to the clerk. In a {dest}, {other} waits.'
    def rows(prefix):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=prefix+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        put('loc','entity',1,'a '+loc,what='place',name=loc);put('speaker','entity',1,name,what='person',name=name);put('wait','event',1,'waits',verb='wait',actor=prefix+'speaker',places=[['in',prefix+'loc']])
        put('locref','reference',2,'the '+loc,means=[prefix+'loc'],among=[prefix+'loc']);put('listener','entity',2,'a clerk',what='person',name='clerk');put('listenerwait','event',2,'waits',verb='wait',actor=prefix+'listener',places=[['in',prefix+'loc']]);put('smileref','reference',3,name,means=[prefix+'speaker'],among=[prefix+'speaker']);put('smile','event',3,'smiles',verb='smile',actor=prefix+'speaker');put('ref','reference',4,name,means=[prefix+'speaker'],among=[prefix+'speaker']);put('listenref','reference',4,'the clerk',means=[prefix+'listener'],among=[prefix+'listener']);put('say','event',4,'says "'+word+'" to the clerk',verb='speak',actor=prefix+'speaker',target=prefix+'listener',places=[['to',prefix+'listener']],says=word)
        put('dest','entity',5,'a '+dest,what='place',name=dest);put('other','entity',5,other,what='person',name=other);put('otherwait','event',5,'waits',verb='wait',actor=prefix+'other',places=[['in',prefix+'dest']])
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg);return text,story.text_source(text,'typed story'),C['reading']

def control(case,mode):
    name,other,loc,dest,word,phone,shape=case;text,S,R=source(name,other,loc,dest,word);assert not R['unresolved'],R['unresolved']
    work,wp,actor,ap,prop,pp=fixture(text,S,R);sp=pin('source','story-source');rp=pin('reading','story-reading');work.update(normalized=sp,reading=rp)
    assets={}
    for ix,a in enumerate(actor['actors']):
        ss,*_=data();b=FX.BODIES[shape if ix==0 else 'small'];ss.update(character=a['asset_actor'],height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(ss,a['sheet']['sha256'],1);a.update(source_geometry_sha256=W.sha(W.canon(K)),height_m=ss['height'])
        def ref(space,k):return dict(id=space+':'+a['asset_actor']+'-'+k,sha256=W.sha((space+k+a['asset_actor']).encode()))
        ex={k:ref('design',k) for k in ('neutral','head-turn','head-tilt','eyes-open')}
        p=dict(format='actor-asset-pack-1',actor=a['asset_actor'],active_state=a['state'],sheet={'sha256':a['sheet']['sha256']},skeleton={'sha256':a['rig']['sha256']},source_views={'turnarounds':{v:dict(yaw=y,**ref('design',v)) for v,y in [('front',0),('side',90),('back',180),('threequarter',45)]},'expressions':ex,'hands':[dict(side=s,face=f,pose='open',**ref('hand',s+f)) for s in 'LR' for f in ('palm','back')]})
        assets[a['source_entity']]=dict(pack=p,rig=K)
    z=P.I.combine(work,wp,actor,ap,prop,pp);ip=pin('intrinsic',P.I.KIND);local=P.M.compile(S,R,sp,rp,work,wp,z,ip);assembly=SA.compile(S,R);original=assembly['scenes'][0]['plan'];p=copy.deepcopy(original)
    local_ids={a['id'] for a in p['characters']};assets={i:x for i,x in assets.items() if i in local_ids}
    e=P.SP.roster(p)[0];a,h=e['frame_window'];events=[dict(**e,word_range=[0,1],samples=[a*2000,h*2000],phones=[dict(word=0,phone=phone,viseme=P.SP.PHONE[phone],samples=[a*2000,h*2000])])] if mode=='diegetic_dialogue' else []
    intent=dict(format='audio-intent-1',narration='spoken',effects=True,reason='inert source performance fixture',source_speech=mode);rows=P.MS.requirements(p,P.SP.treatment(p,intent),events);rw='a'*64;req=dict(format=P.MS.RULES,review_sha256=rw,requirements=rows,provider_authorized=False,art_approved=False,production_release=False)
    pins={'intrinsic':ip,'local_work':pin('local-work',P.M.KIND),'plan':pin('local-plan','plan-2'),'mouth_requirements':pin('mouth',P.MS.KIND),'audio_intent':pin('audio-intent','audio-intent'),'narration':pin('narration','narration')}
    return [z,local,original,p,intent,req,events,rw,pins,assets]

class Tests(unittest.TestCase):
    def test_two_local_source_contracts(self):
        for case in [('Nia','Oren','greenhouse','workshop','Hello','EH','tall'),('Ivo','Sol','library','station','Stop','S','small')]:
            for mode in ('diegetic_dialogue','narrator_only'):
                a=control(case,mode);before=copy.deepcopy(a[-1]);d=P.prepare(*a);self.assertEqual(a[-1],before);self.assertFalse(d['base_asset_replacement']);self.assertFalse(d['provider_authorized']);self.assertFalse(d['performance_verified'])
                mouth=[j for h in d['actors'] for j in h['jobs'] if j['role'].startswith('mouth:')]
                self.assertEqual(len(mouth),3 if mode=='diegetic_dialogue' else 0)
                faces=[j for h in d['actors'] for j in h['jobs'] if j['role']=='expression:smile'];self.assertEqual(len(faces),1);self.assertEqual(faces[0]['disposition'],'NEW_INDEPENDENT_EXPRESSION_REFERENCE_REQUIRED');self.assertTrue(faces[0]['source_actions'])
                if mouth:
                    self.assertTrue(all(j['source_events']==[a[6][0]['event']] and j['source_entity']==a[6][0]['actor'] and j['mouth_geometry'] is None and j['viseme']==P.SP.PHONE[case[5]] for j in mouth))
                for fault in ('foreign-scene','foreign-binding','source-event','plan-actor','wrong-pack','mouth-role','review','wrong-speaker','wrong-clock','wrong-phone'):
                    if not mouth and fault in ('wrong-speaker','wrong-clock','wrong-phone','mouth-role'):continue
                    b=copy.deepcopy(a)
                    if fault=='foreign-scene':b[2]['plan_sha256']='f'*64
                    elif fault=='foreign-binding':b[8]['intrinsic']['id']='foreign'
                    elif fault=='source-event':b[0]['source_event']='foreign'
                    elif fault=='plan-actor':b[3]['characters'][0]['id']='foreign';b[3]['plan_sha256']=X.sha({k:v for k,v in b[3].items() if k!='plan_sha256'})
                    elif fault=='wrong-pack':next(iter(b[9].values()))['pack']['actor']='foreign-same-shape'
                    elif fault=='mouth-role':next(v for v in b[5]['requirements']['actors'].values() if v).pop()
                    elif fault=='review':b[7]='b'*64
                    elif fault=='wrong-speaker':b[6][0]['actor']='foreign'
                    elif fault=='wrong-clock':b[6][0]['samples'][1]+=100000
                    elif fault=='wrong-phone':b[6][0]['phones'][0]['samples'][0]+=1
                    with self.subTest(case=case[0],mode=mode,fault=fault):self.assertRaises((ValueError,P.PC.Hold),P.prepare,*b)
    def test_no_private_scope(self):
        with patch.object(P.MA,'active',side_effect=P.MA.Refused('no current owner scope')),patch.object(P.PC,'exact') as read,patch.object(P.TREE,'selected_tree') as tree:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=P.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x');self.assertEqual(P.gate(c)[0]['verdict'],'NEEDS REVIEW')
            with self.assertRaises(ValueError):P.stage(None,None,None,[],[],None,{},approved_media=True)
            read.assert_not_called();tree.assert_not_called()
        self.assertTrue(P.roles(P.ROLES));self.assertFalse(P.roles([*P.ROLES[:-1],'scene-narration-reviewed-global']))
        x=dict(id='local-mouth-A',kind=P.MS.KIND,path=P.RO.scoped('local-mouth-A',P.MS.KIND+'.json'));y=dict(id='local-mouth-B',kind=P.MS.KIND,path=P.RO.scoped('local-mouth-B',P.MS.KIND+'.json'))
        self.assertNotEqual(P.MS.declaration(x)['path'],P.MS.declaration(y)['path']);self.assertEqual(P.MS.declaration(dict(x,path=P.MS.KIND+'.json'))['path'],P.MS.KIND+'.json')
        with self.assertRaises(ValueError):P.MS.declaration(dict(x,path=y['path']))
    def test_exact_private_runner_and_receipts(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,policy as POL,gateset as GS,lineage as LN
        self.assertEqual(RUN.SCENE_PERFORMANCE_WORK_MODE,P.MODE)
        self.assertIn(P.MODE,RUN.MEDIA_MODES);self.assertIn(P.MODE,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(P.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(POL.POLICY['gates'][P.KIND],{'performance-asset-work':P.RULES})
        g,code=GS.routed(P.KIND,'performance-asset-work');self.assertIs(g,P.gate);self.assertIn(P.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
        o=P.declaration('scene-performance');ids=['input-'+str(n) for n in range(len(P.ROLES))]
        st=dict(id='performance-stage',run=['{py}',P.WORKER,P.MODE],inputs=ids,makes=[o])
        self.assertEqual(DG.declaration(P.MODE,st['id'],dict(output_id=o['id'])),(P.WORKER,'character-design',[o]))
        self.assertEqual(RUN.coordinator_mode(st),P.MODE);self.assertEqual(RUN.coordinator_execution(P.MODE),'in-process-metadata')
        self.assertTrue(RUN.media_stage(st));self.assertEqual(P.MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],P.MODE)
        with patch.object(P.PC,'exact',side_effect=AssertionError('unexpected private read')) as read:
            with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(P.MODE,None,{'stages':[st]},ids,[],None,declared=o)
            with self.assertRaises(ValueError):RUN.coordinator_call(P.MODE,None,{'stages':[st]},ids,[],None,declared=o,approved_media=True)
            with self.assertRaisesRegex(ValueError,'local speech and actor ancestry'):APP.verify_data_graph({'stages':[st]})
            read.assert_not_called()
        for change in (dict(diagnostic=True),dict(guard_inputs=['foreign']),dict(inputs=ids[:-1]),dict(inputs=ids[:-1]+ids[:1])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**change))
        rows=[pin(i,k) for i,k in zip(ids,P.ROLES)];files={o['path']:dict(sha256='b'*64,bytes=123)}
        w=dict(format=P.RULES,mode=P.MODE,output=dict(o,sha256='b'*64),selected=rows,guards=[],provider_authorized=False,production_release=False)
        self.assertTrue(LN.scene_performance_work_matches(st,w,files,rows,[]))
        for fault in ('foreign','stale','missing','draft','guard','release'):
            bad=copy.deepcopy(w);b=copy.deepcopy(st)
            if fault=='foreign':bad['selected'][-1]['kind']='scene-narration-reviewed-global'
            elif fault=='stale':bad['selected'][0]['sha256']='f'*64
            elif fault=='missing':bad['selected'].pop()
            elif fault=='draft':b['diagnostic']=True
            elif fault=='guard':bad['guards']=[bad['selected'].pop()]
            else:bad['production_release']=True
            self.assertFalse(LN.scene_performance_work_matches(b,bad,files,rows,[]))
        # Real local mouth source work could not publish through the previous
        # observed-render-only receipt adapter. Both legacy and scoped forms
        # now publish only a typed, private metadata receipt.
        self.assertEqual(RUN.coordinator_execution(P.MS.KIND),'in-process-metadata')
        code_guard=pin('code:source','code');source=sorted([pin('plan','plan-2'),pin('audio','audio-intent'),pin('voice','narration')],key=lambda x:x['id'])
        for n in ('scene-one-mouth','scene-two-mouth'):
            worker,dept,outs=DG.declaration(P.MS.KIND,n,dict(output_id=n,scoped=True));out=outs[0];q=dict(id=n,run=['{py}',worker,P.MS.KIND],makes=outs,inputs=['plan','audio','voice'])
            self.assertEqual(out['path'],P.RO.scoped(n,P.MS.KIND+'.json'));self.assertEqual(RUN.coordinator_mode(q),P.MS.KIND)
            fs={out['path']:dict(sha256='a'*64,bytes=321)};proof=dict(format=P.MS.RULES,mode=P.MS.KIND,output=dict(out,**fs[out['path']]),selected=source,guards=[code_guard],provider_authorized=False,release=False)
            self.assertFalse(LN.visual_finish_matches(q,proof,fs)) # previously no valid receipt publication
            self.assertTrue(LN.mouth_source_work_matches(q,proof,fs,source,[code_guard]))
            self.assertFalse(LN.mouth_source_work_matches(q,proof,fs,source,[]))
            bad=copy.deepcopy(proof);bad['output']['bytes']+=1;self.assertFalse(LN.mouth_source_work_matches(q,bad,fs,source,[code_guard]))
            bad=copy.deepcopy(proof);bad['selected'][0]['kind']='data';self.assertFalse(LN.mouth_source_work_matches(q,bad,fs,source,[code_guard]))
        self.assertEqual(DG.declaration(P.MS.KIND,'legacy',dict(output_id='legacy'))[2][0]['path'],P.MS.KIND+'.json')
        with self.assertRaises(ValueError):DG.declaration(P.MS.KIND,'legacy',dict(output_id='legacy',scoped=False))
if __name__=='__main__':unittest.main(verbosity=2)
