"""Inert data-only F4 actual receipt writer/readback checks on two contexts.
No codecs, generated media, observer, keys, provider or source approvals."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import lineage as L,run as RUN
from finish import sound_coordinator as SC,local_sfx_package as LP,procedural_sound_source as PS
from assets import design_returns as DR
from render import depth_rank_worker as D
from regress.preview_visual_receipt_scope import h,pin

def shape(mode,story,root):
    who,shot,n,rate=story;tick=n*(240//rate);G=[pin('code-'+who,'code')];draft=False
    if mode in ('sound-stems','sound-master','local-stems','local-master'):
        local=mode.startswith('local-');worker=LP.COMMAND if local else SC.COMMAND
        names=LP.FILES if mode=='local-stems' else {LP.MASTER_PATH:LP.MASTER} if mode=='local-master' else SC.STEMS if mode=='sound-stems' else {SC.MASTER:'sound-master'}
        O=[dict(id=f'out-{who}-{i}',kind=k,path=p) for i,(p,k) in enumerate(names.items())]
        ks=[LP.L.KIND] if mode=='local-stems' else [LP.L.KIND,LP.REPORT,LP.PCM,LP.PCM,LP.PCM] if mode=='local-master' else [*SC.BASE.values(),*sorted(PS.EXTRA),'wind-source','wind-contract','wind-pin','wind-field','skeleton'] if mode=='sound-stems' else list(SC.SM.BASE.values())
        # Different source-neutral sound cases: one actual wordless-shaped
        # roster, one spoken-shaped archive roster (no actual audio).
        if not local and n>3:ks+=['narration','narration-source-audio','data','data','data','data']
        rv=LP.RULES if local else SC.RULES
    elif mode in (DR.SOURCE_KIND,DR.DD.RAW_KIND):
        worker=RUN.DESIGN_RETURN_WORKER;job=h(who+shot);O=[dict(id='out-'+who,kind=mode,path=('design-return-' if mode==DR.SOURCE_KIND else 'design-raw-')+job+'.png',draws=dict(actor='canon:'+who,side='L',part='hand:L:open',item=job))]
        ks=list(DR.EVIDENCE.values())+([DR.SOURCE_KIND] if mode==DR.DD.RAW_KIND else []);rv=DR.SOURCE_RULES if mode==DR.SOURCE_KIND else DR.RULES
    else:
        worker=RUN.DEPTH_RANK_WORKER;draft=True;ks=['renderrequest',D.N.KIND]+([D.D.RASTER] if mode==D.LEDGER_MODE else []);rv=D.RULES;O=[]
    S=[pin(who+str(i),k) for i,k in enumerate(ks)]
    if mode==D.RASTER_MODE:
        spec=D.D.rank_spec(S[0],S[1],str(rate),n,tick,shot,dict(rank=0,rgba_sha256=h('rgb'),ownership_sha256=h('owner')))
        O=[dict(id=spec['id'],kind=spec['kind'],path='rank-rasters/'+spec['id']+'.png',shot=shot,frames=[tick,tick],draws={k:spec[k] for k in ('rate','n','i','rank')})]
    elif mode==D.LEDGER_MODE:O=[dict(id='out-'+who,kind=D.D.KIND,path=D.LEDGER_PATH)]
    st=dict(id='stage',run=['{py}',worker,mode],inputs=[p['id'] for p in S],makes=O,diagnostic=draft)
    folder=root/'.store'/'stage'/'0123456789abcdef-run1-1';folder.mkdir(parents=True)
    for o in O:
        f=folder/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_text('INERT TEST TEXT NOT MEDIA')
    F=L.files_in(folder);w=dict(format=rv,mode=mode,selected=S,guards=G)
    if mode in ('sound-stems','sound-master','local-stems','local-master'):
        w.update(provider_authorized=False,release=False,production_approved=False,outputs={o['id']:dict(kind=o['kind'],path=o['path'],**F[o['path']]) for o in O})
        if mode=='sound-stems':w.update(authority='STAGED_UNAPPROVED_SOUND_METADATA_OR_STEMS_ONLY',requires_independent_listening=True,tools={k:dict(path='/inert/'+k,sha256=h(k)) for k in ('ffmpeg','ffprobe')},samples_per_channel=48,report_sha256=F[next(o['path'] for o in O if o['kind']=='sound-worker-report')]['sha256'],unresolved=[],codec_supervision='exact pinned executable before/after each invocation; shared monotonic child-process deadline')
        elif mode=='sound-master':w.update(authority='STAGED_UNAPPROVED_SOUND_METADATA_OR_STEMS_ONLY',samples_per_channel=48,requires_gate=SC.SM.RULES)
        elif mode=='local-stems':w.update(authority='STAGED_LOCAL_SOURCE_STEMS_ONLY',requires_independent_listening=True)
        else:w.update(authority='STAGED_LOCAL_SOURCE_MASTER_ONLY',requires_gate=LP.MASTER_RULES)
    elif mode in (DR.SOURCE_KIND,DR.DD.RAW_KIND):
        o=O[0];w.update(output=dict(o,sha256=F[o['path']]['sha256']),measurement=dict(**F[o['path']],decoded_pixel_sha256=h('pixels'),channels=4,canvas=[64,64],visible_pixels=16),provider_authorized=False,art_approved=False,production_release=False)
    else:
        o=O[0];w.update(output={k:o[k] for k in ('id','kind','path')}|{'sha256':F[o['path']]['sha256']},holds=['independent visual evidence unavailable'],must_register_draft=True,production_eligible=False)
        if mode==D.RASTER_MODE:w.update(spec=spec,recipe_sha256=h('recipe'),rank_source_lineage_sha256=h('lineage'),bsr_measurement=dict(sha256=F[o['path']]['sha256'],decoded_bgra_sha256=h('numeric'),visible_pixels=1,opaque_pixels=1,bbox=[0,0,1,1]),authority='PRIVATE_DIAGNOSTIC_RANK_BYTES_ONLY')
        else:w.update(proofs_sha256=h('proof'),mapping_sha256=h('map'),frames=1,authority='PRIVATE_DIAGNOSTIC_RANK_LEDGER_METADATA')
    m=NS(project='inert',root=root,d=dict(artifacts={p['id']:dict(p,draft=False) for p in S+G}));return st,w,F,S,G,folder,m
class Tests(unittest.TestCase):
    def test_current_scope_and_unknown_defaults(self):
        for story in [('Mira','orchard',2,24),('Niko','hall',9,60)]:
            for mode in ('sound-stems','sound-master','local-stems','local-master',DR.SOURCE_KIND,DR.DD.RAW_KIND,D.RASTER_MODE,D.LEDGER_MODE):
                with self.subTest(story=story,mode=mode),tempfile.TemporaryDirectory() as t:
                    st,w,F,S,G,d,m=shape(mode,story,Path(t).resolve());match=L.sound_proof_matches if mode.endswith(('stems','master')) else L.design_return_matches if mode in (DR.SOURCE_KIND,DR.DD.RAW_KIND) else L.depth_rank_matches
                    self.assertTrue(match(st,w,F,S,G))
                    for fault in ('unknown-mode','worker','draft','format','extra-file','wrong-kind','selected','guard','source-kind','flag'):
                        ss,ww,ff,ii,gg=copy.deepcopy((st,w,F,S,G))
                        if fault=='unknown-mode':ss['run'][2]=ww['mode']='foreign'
                        elif fault=='worker':ss['run'][1]='foreign.py'
                        elif fault=='draft':ss['diagnostic']=not ss['diagnostic']
                        elif fault=='format':ww['format']='foreign'
                        elif fault=='extra-file':ff['foreign.json']=dict(sha256=h('foreign'),bytes=1)
                        elif fault=='wrong-kind':ss['makes'][0]['kind']='generic'
                        elif fault=='selected':ww['selected']=ww['selected'][1:]
                        elif fault=='guard':ww['guards']=[]
                        elif fault=='source-kind':ii[0]['kind']='foreign';ww['selected'][0]['kind']='foreign'
                        else:ww['provider_authorized']=True
                        self.assertFalse(match(ss,ww,ff,ii,gg),fault)
                    exe=RUN.coordinator_execution(mode)
                    def write(proof,execution=exe):return L.write_receipt(m,st,'0123456789abcdef','run1',1,st['inputs'],d,['in-process',st['run'][1],mode],'now',guard_ids=[x['id'] for x in G],execution=execution,worker_proof=proof)
                    with patch.object(L,'checks_of',return_value={'fixture':'no gate run'}):
                        self.assertRaises(ValueError,write,w,'subprocess');self.assertRaises(ValueError,write,dict(w,format='foreign'))
                        slip=write(w);o=st['makes'][0];m.d['artifacts'][o['id']]=dict(id=o['id'],kind=o['kind'],version=1,sha256=F[o['path']]['sha256'],path=str((d/o['path']).relative_to(m.root)),draft=st['diagnostic'],note=f"stage stage; receipt {slip}; key 0123456789abcdef",parents=S,guard_parents=G)
                        for p in [d,*d.rglob('*')]:p.chmod(0o555 if p.is_dir() else 0o444)
                        try:
                            self.assertEqual(L.broken(m,o['id'],st)[0],'')
                            m.d['artifacts'][S[0]['id']]['kind']='foreign';self.assertEqual(L.broken(m,o['id'],st)[0],'broken')
                        finally:
                            for p in [d,*d.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
if __name__=='__main__':unittest.main(verbosity=2)
