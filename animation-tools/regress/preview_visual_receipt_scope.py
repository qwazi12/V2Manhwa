"""Actual ordinary receipt writer/reader with inert text files only.
Two unrelated source-neutral scopes. No renderer, codecs, observer, keys,
media or source approvals. Receipt provenance is not a gate witness."""
import copy,hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import run as RUN,lineage as L,role_output as RO
from motion import preview_execution as PX
from render import observed_render as OR,native_render_acquisition as NRA,ordinary_auxiliary as OA
from film import visual_video as VV,mux_coordinator as MC

def h(x):return hashlib.sha256(str(x).encode()).hexdigest()
def pin(i,k):return dict(id=i,kind=k,version=1,fp=h(i+'fp'),sha256=h(i+'sha'))
def setup(mode,q,root):
    n,rate,shot,who=q;tick=n*(240//rate)
    if mode in PX.C.KINDS:
        worker=PX.COMMAND;o=dict(id=who+'out',kind=mode,path='preview-'+PX.C.SUFFIX[mode],fps=rate,shot=shot,frames=[n,n]);ks=[PX.T.KIND,PX.MODE];rv=PX.READ_RULE
    elif mode==OR.MODE:
        worker='render/observed_render.py';o=dict(id=who+'out',kind='rendered',path='observed-render.json');ks=['bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers','video',OR.KIND,OR.NA.PLATE];rv=OR.RULES
    elif mode==VV.MODE:
        worker='film/visual_video.py';o=dict(id=who+'out',kind='video',path=f'visual-{rate}.mov',fps=rate);ks=['bloodshot-render-candidate','motion','shot-plan'];rv=MC.RULES
    elif mode in NRA.MODES:
        worker=NRA.WORKER;o=dict(id=who+'out',kind=mode,path=mode+'.json',fps=rate,shot=shot,frames=[tick,tick+1]);ks=['bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers',NRA.CAP] if mode==NRA.ACQ else ['bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers',NRA.ACQ,NRA.NA.PLATE];rv=NRA.ACQ_RULE if mode==NRA.ACQ else NRA.FRAME_RULE
    else:raise AssertionError(mode)
    S=[pin(who+str(i),k) for i,k in enumerate(ks)];G=[pin('code-'+who,'code')];st=dict(id='stage',run=['{py}',worker,mode],inputs=[x['id'] for x in S],makes=[o]);d=root/'.store'/'stage'/'0123456789abcdef-run1-1';d.mkdir(parents=True);f=d/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_text('INERT RECEIPT TEST TEXT NOT A MEDIA FILE')
    F=L.files_in(d);common=dict(format=rv,mode=mode,output=dict(o,**F[o['path']]),selected=S,guards=G,provider_authorized=False)
    w=dict(common,production_release=False,source_sha256=F[o['path']]['sha256']) if mode in PX.C.KINDS else dict(common,release=False)
    if mode==VV.MODE:w['authority']='STAGED_CANDIDATE_ONLY_EXISTING_RUNNER_MUST_REGISTER_AND_GATE'
    m=NS(project='fixture',root=root,d=dict(artifacts={x['id']:dict(x,draft=False) for x in S+G}));return st,w,F,S,G,d,m
class Tests(unittest.TestCase):
    def test_exact_private_readback_and_visual_receipt_classes(self):
        for q in [(3,24,'library','Mira'),(11,60,'orchard','Niko')]:
            for mode in (*PX.C.KINDS,OR.MODE,VV.MODE,*NRA.MODES):
                with self.subTest(context=q,mode=mode),tempfile.TemporaryDirectory() as t:
                    st,w,F,S,G,d,m=setup(mode,q,Path(t).resolve());match=L.preview_media_matches if mode in PX.C.KINDS else L.visual_finish_matches;self.assertTrue(match(st,w,F,S,G))
                    for fault in ('worker','mode','draft','format','bytes','provider','release','selected','guard','foreign_kind','wrong_scope','wrong_id'):
                        ss,ww,ff,ii,gg=copy.deepcopy((st,w,F,S,G))
                        if fault=='worker':ss['run'][1]='foreign.py'
                        elif fault=='mode':ss['run'][2]=ww['mode']='not-built'
                        elif fault=='draft':ss['diagnostic']=True
                        elif fault=='format':ww['format']='observed-render-4'
                        elif fault=='bytes':ww['output']['bytes']+=1
                        elif fault=='provider':ww['provider_authorized']=True
                        elif fault=='release':ww['production_release' if mode in PX.C.KINDS else 'release']=True
                        elif fault=='selected':ww['selected']=ww['selected'][1:]
                        elif fault=='guard':ww['guards']=[]
                        elif fault=='foreign_kind':
                            ii[0]['kind']='data';ww['selected'][0]['kind']='data'
                        elif fault=='wrong_scope':
                            if 'fps' in ww['output']:ww['output']['fps']=48
                            else:ww['output']['shot']='foreign'
                        else:ww['output']['id']='foreign'
                        self.assertFalse(match(ss,ww,ff,ii,gg),fault)
                    self.assertFalse(match(st,w,F)) # no actual input proof
                    # Exercise actual writer and reader, not an assertion that
                    # these inert files are approved pictures.
                    exe=RUN.coordinator_execution(mode);cmd=['in-process',st['run'][1],mode]
                    def publish(proof,execution=exe):
                        return L.write_receipt(m,st,'0123456789abcdef','run1',1,st['inputs'],d,cmd,'now',guard_ids=[x['id'] for x in G],execution=execution,worker_proof=proof)
                    with patch.object(L,'checks_of',return_value={'fixture':'no checker run'}):
                        self.assertRaises(ValueError,publish,w,'subprocess')
                        self.assertRaises(ValueError,publish,dict(w,format='foreign'))
                        slip=publish(w);o=st['makes'][0]
                        m.d['artifacts'][o['id']]=dict(id=o['id'],kind=o['kind'],version=1,sha256=F[o['path']]['sha256'],path=str((d/o['path']).relative_to(m.root)),draft=False,note=f"stage stage; receipt {slip}; key 0123456789abcdef",parents=S,guard_parents=G)
                        for p in [d,*d.rglob('*')]:p.chmod(0o555 if p.is_dir() else 0o444)
                        try:
                            self.assertEqual(L.broken(m,o['id'],st)[0],'')
                            m.d['artifacts'][S[0]['id']]['kind']='data';self.assertEqual(L.broken(m,o['id'],st)[0],'broken');m.d['artifacts'][S[0]['id']]['kind']=S[0]['kind']
                            # Reseal the outer receipt with a planted stale
                            # format: inner proof must fail even when outer
                            # file/hash is supplied consistently.
                            d.chmod(0o755);p=d/L.RECEIPT;p.chmod(0o644);r=json.loads(p.read_text());r['worker_proof']['format']='observed-render-4';p.write_text(json.dumps(r));p.chmod(0o444);d.chmod(0o555);m.d['artifacts'][o['id']]['note']=f"stage stage; receipt {L.sha(p)}; key 0123456789abcdef";self.assertEqual(L.broken(m,o['id'],st)[0],'broken')
                        finally:
                            for p in [d,*d.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
if __name__=='__main__':unittest.main(verbosity=2)
