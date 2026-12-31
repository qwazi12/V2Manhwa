"""Synthetic authorized chapter intake source controls (no provider/fetch/render)."""
import copy,json,struct,sys,tempfile,unittest,zlib,subprocess,os
from pathlib import Path
R=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R))
from series import intake,registry as REG,reader_bridge as B
from series.core import sha_obj
from plan import readings

def raw(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def write(p,x):p.write_bytes(raw(x));return p
def png():
    def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',4,3,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes(12))*3))+chunk(b'IEND',b'')

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
    def tearDown(self):self.tmp.cleanup()
    def chapter(self,series,chapter,who,prop):
        d=self.root/f'{series}-{chapter}'
        for sub in ('records','crops'): (d/sub).mkdir(parents=True)
        ds=[];script=[];segs=[]
        for n in (1,2):
            pid=f'page001_panel_{n:03d}';P=f'001_{n:03d}'
            desc=dict(panel_id=pid,width=4,height=3,file=pid+'.png',role='art',visual_description=f'{who} moves.',ocr_text='',lines=[])
            ds.append(desc);(d/'crops'/desc['file']).write_bytes(png())
            record=dict(panel=P,size_px=[4,3],summary=f'{who} walks.',setting='A workshop.',characters=[dict(who=who,action_now='walks',confidence='certain')],
                        elements=[dict(kind='prop',name=prop)],text=[],unsure_about=[])
            write(d/'records'/f'{P}.json',record)
            script.append(dict(scene_id=n,panel_ids=[pid],text=f'Recap: {who} is moving.'))
            segs.append(dict(seg_index=n-1,panel_id=pid,start=n-1,end=n,beats=[]))
        write(d/'descriptions.json',ds);write(d/'script.json',script);write(d/'segments.json',segs)
        write(d/'project.json',dict(series=series,url=f'https://example.test/comics/{series}/chapter/{chapter}',chapter=str(chapter),duration=2,n_segments=2))
        return intake.manifest(d,records=d/'records'),d
    def fixture(self,series='copper',who='Mira',prop='cup',prior=False):
        prev=None
        if prior:prev,_=self.chapter(series,1,who,prop)
        M,d=self.chapter(series,2 if prior else 1,who,prop)
        reg=REG.Registry(self.root/'registry',series)
        if prev:reg.register_chapter(prev)
        reg.register_chapter(M)
        p=M['panels'][0]
        ev=[dict(chapter=M['chapter'],panel=p['id'],kind='crop',sha256=p['crop']['sha256'])]
        for name,kind in [(who,'character'),(prop,'prop'),('Wrong Person','character'),('workshop','location')]:
            G,_=reg.put(dict(id=series+':'+name.lower().replace(' ','-'),kind=kind,name=name,status='source-confirmed',level=1 if kind=='character' else None,evidence=ev))
            self.assertFalse(any(g['verdict']=='FAIL' for g in G),G)
        asset=self.root/f'{series}-asset.txt';asset.write_text('synthetic asset evidence')
        reg.add_asset(series+':'+who.lower(),dict(asset_id='draft-1',files=[dict(role='sheet',path=str(asset),sha256=B.sha(asset.read_bytes()))],provenance='source-confirmed'))
        reg.save();D=reg.d
        prior_refs=[]
        if prev:
            path=write(self.root/f'{series}-prior-manifest.json',prev)
            prior_refs=[dict(chapter=1,path=str(path),sha256=B.sha(path.read_bytes()))]
        S=dict(format='chapter-reading-scope-1',version=1,series_id=M['series_id'],chapter=M['chapter'],variant=M.get('variant'),edition=M.get('edition'),
               ordered_panels=[p['id'] for p in M['panels']],manifest_sha256=M['manifest_sha256'],registry_sha256=D['registry_sha256'],
               registry_as_of_chapter=M['chapter'],prior_manifests=prior_refs,
               cast_bindings=[dict(panel=p['id'],figure=0,entity=series+':'+who.lower())])
        return M,D,S,d,asset
    def build(self,m,r,s):
        data=tuple(raw(x) for x in (m,r,s));return B.build(*data,{k:B.sha(v) for k,v in zip(('manifest','registry','scope'),data)},[self.root])
    def reseal(self,m,r,s):
        m['manifest_sha256']=sha_obj({k:v for k,v in m.items() if k!='manifest_sha256'});s['manifest_sha256']=m['manifest_sha256']
        r['registry_sha256']=sha_obj({k:v for k,v in r.items() if k not in ('revision','registry_sha256')});s['registry_sha256']=r['registry_sha256']
    def test_01_two_unrelated_chapters_exact_orders_and_context(self):
        for series,actor,prop in [('copper','Mira','cup'),('river','Niko','lantern')]:
            m,r,s,_,_=self.fixture(series,actor,prop);out=self.build(m,r,s)
            req=out['request'];ctx=req['chapter_context']
            self.assertEqual(ctx['ordered_panels'],s['ordered_panels'])
            self.assertEqual([p['panel'] for p in ctx['panels']],s['ordered_panels'])
            self.assertEqual(req['source_sha256'],B.sha(req['text'].encode()))
            self.assertEqual(req['request_sha256'],readings.X.sha({k:v for k,v in req.items() if k!='request_sha256'}))
            self.assertEqual(ctx['context_sha256'],sha_obj({k:v for k,v in ctx.items() if k!='context_sha256'}))
            self.assertTrue(out['production_blocking'])
            self.assertEqual(ctx['panels'][0]['figures'][0]['entity'],series+':'+actor.lower())
            self.assertEqual(ctx['panels'][0]['elements'][0]['entity'],series+':'+prop)
            self.assertEqual(ctx['panels'][0]['location']['entity'],series+':workshop')
            self.assertEqual(ctx['narration']['script'][0]['text'],f'Recap: {actor} is moving.')
            self.assertNotIn('Recap:',req['text'])
            for panel in ctx['panels']:
                for s_ in panel['spans']:
                    self.assertEqual(req['text'][slice(*s_['at'])],s_['text'])
            self.assertEqual({x['panel'] for x in ctx['reader_unit_map']},set(s['ordered_panels']))
            self.assertEqual(B.canon(out),B.canon(self.build(m,r,s)))
    def test_02_dropped_or_reordered_panel_refused_even_resealed(self):
        m,r,s,_,_=self.fixture();m['panels'].pop();m['counts']['panels']=1;self.reseal(m,r,s)
        with self.assertRaises(B.BridgeError):self.build(m,r,s)
        m,r,s,_,_=self.fixture('river','Niko','lamp');s['ordered_panels'].reverse()
        with self.assertRaisesRegex(B.BridgeError,'ordered source inventory'):self.build(m,r,s)
    def test_03_wrong_cast_binding_and_ambiguous_identity(self):
        m,r,s,_,_=self.fixture();s['cast_bindings'][0]['entity']='copper:wrong-person'
        with self.assertRaisesRegex(B.BridgeError,'wrong cast binding'):self.build(m,r,s)
        m,r,s,_,_=self.fixture('river','Niko','lamp');s['cast_bindings'][0]['figure']=7
        with self.assertRaisesRegex(B.BridgeError,'stale cast binding'):self.build(m,r,s)
    def test_04_stale_panel_analysis_crop_and_asset_bytes(self):
        for i,which in enumerate(('analysis','crop','asset')):
            m,r,s,d,a=self.fixture('x'+str(i),'Mira','cup')
            path=Path(m['panels'][0]['analysis']['path']) if which=='analysis' else Path(m['panels'][0]['crop']['path']) if which=='crop' else a
            path.write_bytes(path.read_bytes()+b'changed')
            with self.subTest(which=which),self.assertRaises(B.BridgeError):self.build(m,r,s)
    def test_05_wrong_source_byte_pin_and_narration(self):
        m,r,s,d,_=self.fixture();data=tuple(raw(x) for x in (m,r,s));pins={k:B.sha(v) for k,v in zip(('manifest','registry','scope'),data)}
        with self.assertRaises(B.BridgeError):B.build(*data,{**pins,'scope':'0'*64},[self.root])
        (d/'script.json').write_text('[]')
        with self.assertRaisesRegex(B.BridgeError,'stale or mismatched'):self.build(m,r,s)
    def test_06_frozen_prior_chapter_current_vs_stale(self):
        m,r,s,_,_=self.fixture(prior=True)
        out=self.build(m,r,s);self.assertEqual(out['request']['chapter_context']['chapter'],2)
        old=Path(s['prior_manifests'][0]['path']);obj=json.loads(old.read_bytes());obj['series_title']='updated';obj['manifest_sha256']=sha_obj({k:v for k,v in obj.items() if k!='manifest_sha256'})
        write(old,obj);s['prior_manifests'][0]['sha256']=B.sha(old.read_bytes())
        with self.assertRaisesRegex(B.BridgeError,'stale registry manifest'):self.build(m,r,s)
    def test_07_future_registry_claim_blocks_before_context_exposed(self):
        m,r,s,_,_=self.fixture()
        e=r['entries']['copper:mira'];e['last_seen']=99;e['sha256']=sha_obj({k:v for k,v in e.items() if k not in REG._VOL});self.reseal(m,r,s)
        with self.assertRaisesRegex(B.BridgeError,'future'):self.build(m,r,s)
    def test_08_missing_analysis_is_explicit_not_silent_dropped_panel(self):
        m,r,s,d,_=self.fixture()
        # Independently authorized new manifest version with text-only panel.
        p=m['panels'][1];p['analysis']=None;m['counts']['analysis_records']-=1
        self.reseal(m,r,s);r['chapters']['1']['manifest_sha256']=m['manifest_sha256'];self.reseal(m,r,s)
        o=self.build(m,r,s);ctx=o['request']['chapter_context']
        self.assertEqual(len(ctx['panels']),2);self.assertEqual(o['status'],'BLOCKED')
        self.assertIn('MISSING_PANEL_ANALYSIS',[u['code'] for u in ctx['unresolved']])
    def test_09_authorized_root_boundary(self):
        m,r,s,_,_=self.fixture();data=tuple(raw(x) for x in (m,r,s))
        outside=self.root/'other-root';outside.mkdir()
        with self.assertRaisesRegex(B.BridgeError,'outside authorized roots'):B.build(*data,{k:B.sha(v) for k,v in zip(('manifest','registry','scope'),data)},[outside])

    def test_10_cli_exact_enriched_request_and_wrong_pin(self):
        m,r,s,_,_=self.fixture()
        cmd=[sys.executable,'-m','series.reader_bridge']
        for k,v in zip(('manifest','registry','scope'),(m,r,s)):
            p=write(self.root/(k+'.json'),v);cmd.extend(['--'+k,str(p),'--'+k+'-sha256',B.sha(p.read_bytes())])
        cmd.extend(['--authorized-root',str(self.root)])
        proc=subprocess.run(cmd,cwd=R,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(proc.returncode,1,proc.stderr.decode())
        self.assertEqual(json.loads(proc.stdout),self.build(m,r,s))
        cmd[cmd.index('--scope-sha256')+1]='0'*64
        proc=subprocess.run(cmd,cwd=R,capture_output=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(proc.returncode,2)
        self.assertEqual(proc.stdout,b'')

if __name__=='__main__':unittest.main(verbosity=2)
