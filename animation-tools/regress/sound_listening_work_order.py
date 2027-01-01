"""Disposable signer/metadata-only postmix request and resolution controls.
Inert bytes are not playable audio; ordinary publication receipt mocked only
because actual media production is expressly not in test scope.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import sound_listening_work_order as T
from finish import sound_master as SM,local_sfx_package as LP,sound_coordinator as SC
from manifest import Manifest
import gateset as GS,signer as SG,keys

class Cases(unittest.TestCase):
    def fixture(self,root,local):
        trust,people=keys.make(root/'test',{'source-test':'owner','review-test':'reviewer'})
        proj=root/'project';proj.mkdir();m=Manifest(proj/'manifest.json','manual inert postmix',trust=trust)
        p=proj/'source.json';p.write_text('{}');m.register('source','data',p.name);m.source('inert original metadata source',True,people['source-test'])
        files=LP.FILES if local else SC.STEMS
        makes=[dict(id='report' if k in (LP.REPORT,'sound-worker-report') else Path(p).stem,kind=k,path=p) for p,k in files.items()]
        st=dict(id='sound',run=['{py}',LP.COMMAND if local else SC.COMMAND,'local-stems' if local else 'sound-stems'],inputs=['source'],makes=makes)
        project=dict(name=m.project,stages=[st]);R={}
        refs={};N=48000 if local else 96000
        pcm={k:ch*64 for k,ch in zip(('effects','voice','mix'),'abc')}
        for o in makes:
            if o['id']=='report':continue
            p=proj/o['path'];p.parent.mkdir(parents=True,exist_ok=True)
            # Deliberate inert fixture bytes, despite expected production
            # suffix; no WAV header, no sound, no movie or playback.
            p.write_text('INERT METADATA ONLY '+o['id']);m.register(o['id'],o['kind'],o['path'],parents=['source'])
            if o['id'] in pcm:refs[o['id']]=dict(path=p.name,sha256=m.d['artifacts'][o['id']]['sha256'],pcm_sha256=pcm[o['id']])
        cue=[dict(id='step',cause={'id':'contact'},samples=[100,200],asset_pcm_sha256='d'*64)] if not local else []
        if local:
            R=dict(format=LP.REPORT+'-1',version=LP.RULES,mode='LOCAL_AUTHORIZED_SOURCE_ONLY',authority='EXACT_LOCAL_SOURCE_STEMS_CANDIDATE_NO_FILM_OR_RELEASE',clock=dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60]),stems=refs,common_mix={str(r):refs['mix']['sha256'] for r in (24,48,60)},evidence=dict(pcm_sha256=pcm,cue_scope=cue,voice_slots=[]),unresolved_editorial=[],attribution_requirements=[],status='NEEDS REVIEW')
        else:R=dict(format='sound-worker-report-1',version=T.SW.VERSION,authority='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE',status='NEEDS REVIEW',sample_rate=48000,channels=2,rates=[24,48,60],samples_per_channel=N,stems=refs,cues=cue,voice_slots=[],unresolved=[],soundtrack_findings=[dict(rule=q,verdict='PASS',observed=f'inert [{r}]') for q in ('SND-01','SND-02','SND-07','SND-09') for r in (24,48,60)]+[dict(rule='SND-03',verdict='PASS',observed='inert')],soundtrack_sha256=m.d['artifacts']['soundtrack']['sha256'])
        o=next(x for x in makes if x['id']=='report');p=proj/o['path'];p.write_bytes(SM.enc(R));m.register('report',o['kind'],o['path'],parents=['source'])
        # Actual manifest fingerprint and ordinary stage key; only unavailable
        # physical producer publication proof is injected below.
        with m._tx():m.d['artifacts']['report']['note']='test metadata key '+T.LN.key_of(st,m.d['artifacts']['report'])
        a=m.d['artifacts']['report'];rv=LP.LISTEN_RULES if local else SM.LISTEN_RULES;route=GS.routed(a['kind'],'listening')
        if local:F=[LP._f('LSL-01','PASS','test-only complete scope',R),LP._f('LSL-02','NEEDS REVIEW','test-only independent scope',R,review=True)]
        else:F=SM.listening_rows(dict(clock=dict(samples_per_channel=N),roles={'report':SM.pin('report',a)},pcm=dict(pcm_sha256=pcm),cue_scope=cue,voice_slots=[]))
        F=GS.shaped(F,dict(artifact='report',version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1])
        m.record('report','listening','NEEDS REVIEW',F,rv,tool='listening@'+GS.ident(route[1]))
        return m,project,people
    def test_two_postmix_scopes_exact_manual_resolution(self):
        for local in (False,True):
            with self.subTest(local=local),tempfile.TemporaryDirectory() as t,patch.object(T.LN,'proven',return_value=True):
                m,P,people=self.fixture(Path(t),local);before=m.path.read_bytes();q=T.scope(m,P,'a'*64,'report');self.assertTrue(q['signature_required']);self.assertEqual(m.path.read_bytes(),before)
                o=dict(request_sha256=T.h(q),finding=q['finding'],review_scope=q['review_scope'],reviewed_mix=q['siblings']['mix'],decision='CONFIRM_AFTER_FULL_INDEPENDENT_LISTENING',reason='Disposable metadata-test reason only',observations='Disposable signed test observation, not actual listening.')
                for fault in ('clock','cue','foreign','owner','owner-key-alias','unsigned','stale'):
                    z=copy.deepcopy(o);q0=copy.deepcopy(q);person=people['review-test']
                    if fault=='clock':z['review_scope']['sample_scope'][-1]+=1
                    if fault=='cue':z['review_scope']['pcm_sha256']['mix']='f'*64
                    if fault=='foreign':z['reviewed_mix']['id']='another'
                    if fault=='owner':person=people['source-test']
                    if fault=='owner-key-alias':
                        lines=(m.trust/'allowed_signers').read_text().splitlines();(m.trust/'allowed_signers').write_text('\n'.join(lines+[lines[0].replace('source-test','alias-test',1)])+'\n');roles=__import__('json').loads((m.trust/'roles.json').read_text());roles['alias-test']='reviewer';(m.trust/'roles.json').write_text(__import__('json').dumps(roles));person=SG.Signer(people['source-test'].key,'alias-test')
                    if fault=='unsigned':person='review-test'
                    if fault=='stale':q0['source_event']='foreign'
                    with self.subTest(fault=fault),self.assertRaises(ValueError):T.submit(m,P,'a'*64,'report',q0,z,person)
                    self.assertEqual(m.path.read_bytes(),before)
                x=T.submit(m,P,'a'*64,'report',q,o,people['review-test']);self.assertEqual(x['status'],'EXACT_MANUAL_LISTENING_RESOLUTION_RECORDED_RUNNER_REPLAY_REQUIRED');self.assertFalse(x['machine_gate_approved']);self.assertFalse(x['release_authorized'])
                self.assertFalse(T.scope(m,P,'a'*64,'report')['signature_required'])
                v=m.verdict('report','listening',q['rule_version']);self.assertEqual(v['verdict'],'NEEDS REVIEW');self.assertEqual(SM.independent_resolution(m,'report',q['rule_version'],v['evidence'],'LSL-01' if local else 'SML-01',q['rule'])['signer'],'review-test')
                with self.assertRaises(ValueError):T.submit(m,P,'a'*64,'report',q,o,people['review-test'])
    def test_missing_producer_or_changed_stem_refuses(self):
        with tempfile.TemporaryDirectory() as t:
            m,P,_=self.fixture(Path(t),False)
            with patch.object(T.LN,'proven',return_value=False),self.assertRaises(ValueError):T.scope(m,P,'a'*64,'report')
            with patch.object(T.LN,'proven',return_value=True):
                m.file('effects').write_text('different inert metadata')
                with self.assertRaises(ValueError):T.scope(m,P,'a'*64,'report')
if __name__=='__main__':unittest.main(verbosity=2)
