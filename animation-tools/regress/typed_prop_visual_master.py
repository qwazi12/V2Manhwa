"""Pure visual contracts and inert declarations. No workers, approvals or media."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_visual_master as G,ordinary_prop_visual_video as PV
from regress.typed_visual_fixture import docpin,pin
from regress.typed_prop_visual_admission import fixture
from studio import run as RUN,studio_app as APP,chapter_visual_requests as CV

V=G.V


def graph(count,rate):
    """Only the clip and master consumer edges are under test."""
    stages=[]
    def inert(i,k):
        stages.append(dict(id=i,makes=[dict(id=i,kind=k)]))
        return i

    def stage(worker,o,ids):
        s=dict(id=o['id'],run=['{py}',worker,o['kind']],makes=[o],inputs=ids,needs=ids[:])
        stages.append(s)
        return s

    admission=[inert('work',V.M.KIND)]
    clips=[]
    for ix in range(count):
        tag='scene-'+str(ix)+'-'
        p,m,c,s,intent=[inert(tag+k,k) for k in ('plan-2','motion','camera','shot-plan',V.NOI.KIND)]
        a=inert(tag+'candidate',V.PROP_CANDIDATE)
        proof=inert(tag+'complete','ordinary-prop-amodal-complete')
        vs=[]
        for r in V.RATES:
            i=tag+'clip-'+str(r)
            o=PV.declaration(dict(id=i,kind=PV.MODE,path=f'prop-visual-{r}.mov',fps=r))
            stage(PV.WORKER,o,[a,m,s,proof])
            vs.append(i)
            if rate==r:clips.append(i)
        ri=tag+'observed'
        stage(PV.B.WORKER,PV.B.declaration(V.PROP_RENDERED,ri),[m,c,a,proof,*vs])
        admission.extend([p,m,c,s,intent,ri,*vs])
    stage(V.WORKER,V.declaration('admission'),admission)
    clip=stage(G.WORKER,G.declaration(G.CLIP,'global-clip',rate),['admission',*clips])
    master=stage(G.WORKER,G.declaration(G.MASTER,'global-master',rate),['admission','global-clip'])
    return stages,clip,master


class Tests(unittest.TestCase):
    def test_native_graph(self):
        for count in (1,2):
            for rate in V.RATES:
                stages,clip,master=graph(count,rate)
                chosen=clip['inputs']
                self.assertTrue(G.prop_clip_inputs(stages,chosen,rate))
                for st in (clip,master):
                    self.assertTrue(RUN.global_visual_successor_inputs(st,stages,st['inputs']))
                    self.assertRaises(APP.Held,APP.verify_data_graph,dict(stages=[st]))
                    self.assertIn(st['makes'][0]['kind'],G.MA.ORDINARY_SCENE_PRIVATE)
                bad=[chosen[:-1],chosen+[chosen[-1]],list(reversed(chosen)),
                     [*chosen[:-1],chosen[-1].rsplit('-',1)[0]+('-48' if rate==24 else '-24')]]
                if count>1:bad.append([chosen[0],chosen[2],chosen[1]])
                for inputs in bad:
                    with self.subTest(count=count,rate=rate,inputs=inputs):
                        self.assertRaises(ValueError,G.prop_clip_inputs,stages,inputs,rate)
                        self.assertRaises(ValueError,RUN.global_visual_successor_inputs,
                                          dict(clip,inputs=inputs,needs=inputs),stages,inputs)
        self.assertTrue(G.roles(G.CLIP,[V.KIND,'video']))
        for kinds in ([V.KIND],[V.KIND,V.PROP_RENDERED],[V.KIND,V.PROP_VIDEO,'video']):
            self.assertFalse(G.roles(G.CLIP,kinds))
        self.assertFalse(G.roles(G.MASTER,[V.KIND,V.PROP_VIDEO]))

    def test_substituted_sources(self):
        for fault in ('draft','legacy','wrong-rate','missing-rate','duplicate-clip','other-scene',
                      'other-candidate','swapped-scenes','foreign'):
            stages,clip,_=graph(2,24)
            by={s['id']:s for s in stages}
            s=by['scene-1-clip-48']
            rendered=by['scene-1-observed']['inputs']
            if fault=='draft':s['diagnostic']=True
            elif fault=='legacy':s['makes'][0]['kind']='video'
            elif fault=='wrong-rate':s['makes'][0].update(fps=60,path='prop-visual-60.mov')
            elif fault=='missing-rate':rendered.remove(s['id'])
            elif fault=='duplicate-clip':rendered.append(s['id'])
            elif fault=='other-scene':rendered[rendered.index(s['id'])]='scene-0-clip-48'
            elif fault=='other-candidate':s['inputs'][0]='scene-0-candidate'
            elif fault=='swapped-scenes':
                first=by['scene-0-observed']['inputs']
                first[-3:],rendered[-3:]=rendered[-3:],first[-3:]
                clip['inputs'][1:]=clip['inputs'][1:][::-1]
            else:
                alt=copy.deepcopy(by['scene-1-clip-24'])
                alt['id']=alt['makes'][0]['id']='foreign'
                stages.append(alt)
                clip['inputs'][-1]=clip['needs'][-1]='foreign'
            with self.subTest(fault=fault):
                self.assertRaises(ValueError,G.prop_clip_inputs,stages,clip['inputs'],24)
                self.assertRaises(ValueError,RUN.global_visual_successor_inputs,clip,stages,clip['inputs'])

    def test_admitted_master(self):
        with tempfile.TemporaryDirectory() as t:
            a=V.scope(*fixture(Path(t)),profile='ordinary-prop')
        ap=docpin('admission',V.KIND,a)
        for r in V.RATES:
            k=str(r)
            cp=pin('clip-'+k,G.CLIP,G.W.sha(k.encode()))
            def describe(d):
                return G.descriptor(d,ap,cp,r,dict(sha256=cp['sha256'],bytes=100),{},'e'*64)
            master=describe(a)
            from film import scene_global_visual_review as VR,scene_global_mux as M
            mp=docpin('master-'+k,G.MASTER,master)
            units=VR.units(a,master,ap,mp,cp)
            self.assertEqual({i for u in units for i in u['scope']['frame_ids']},set(range(master['frames_n'])))
            spoof=copy.deepcopy(master)
            del spoof['visual_profile']
            with self.assertRaisesRegex(ValueError,'foreign visual master profile'):
                VR.units(a,spoof,ap,mp,cp)
            refs={name:dict(kind=kind) for name,kind in M.BASE.items()}
            with self.assertRaisesRegex(ValueError,'mixed whole-source visual profiles'):
                M.scope(r,refs,a,master,{},None,None,None)
            self.assertEqual(master['visual_profile'],'ordinary-prop')
            self.assertEqual(master['frames_n'],a['clock']['exports'][k])
            self.assertEqual(master['frames_sha256'],a['rates'][k]['ordered_frame_roster_sha256'])
            self.assertFalse(any(master[f] for f in ('visual_reviewed','audio_verified','production_release')))
            clips=[x['rates'][k]['clip'] for x in a['scenes']]
            G.ordered_clips(clips,clips)
            self.assertRaises(ValueError,G.ordered_clips,clips,clips[:-1])
            if len(clips)>1:self.assertRaises(ValueError,G.ordered_clips,clips,clips[::-1])
            for fault in ('missing-marker','chapter','candidate','observed','clip','missing-rate',
                          'alias','stale','pixels','tick','clock'):
                d=copy.deepcopy(a)
                s=d['scenes'][0];z=s['rates'][k]
                other='48' if r==24 else '24'
                if fault=='missing-marker':d.pop('visual_profile')
                elif fault=='chapter':d['origin']='canonical-chapter-panels'
                elif fault=='candidate':s['candidate']['kind']=CV.EVIDENCE_ROLES['candidate']
                elif fault=='observed':s['roles']['rendered']['kind']='rendered'
                elif fault=='clip':z['clip']['kind']='video'
                elif fault=='missing-rate':s['rates'].pop(other)
                elif fault=='alias':z['clip']=s['rates'][other]['clip']
                elif fault=='stale':z['clip']['version']+=1
                elif fault=='pixels':
                    z['ordered_bgr_sha256'][0]='e'*64
                    z['frame_roster_sha256']=V.hashrows(z['ordered_bgr_sha256'])
                elif fault=='tick':z['native_step']+=1
                else:d['clock']['exports'][k]+=1
                with self.subTest(fault=fault,rate=r):
                    self.assertRaises(ValueError,describe,d)
                    if fault!='stale':self.assertRaises(ValueError,G.expected_rows,d,r)

    def test_no_private_scope(self):
        stages,clip,master=graph(1,24)
        c=NS(project=dict(stages=stages,render_mode='ordinary-prop'))
        with patch.object(G.V,'read',side_effect=AssertionError('private metadata read')), \
             patch.object(G.PC,'approved',side_effect=AssertionError('approval replay too early')):
            for st in (clip,master):
                o=st['makes'][0]
                self.assertRaises(G.MA.Refused,G.scope,c,None,{},st['inputs'],[],o)
                self.assertRaises(G.MA.Refused,G._prop_sources,c.project,None,{},st['inputs'],o,'admission')


if __name__=='__main__':unittest.main(verbosity=2)
