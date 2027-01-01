"""Registered chapter visual discovery on inert declared records only.

Use the existing incomplete, pinned 24-byte dimensions fixture and static
chapter graph. No private files, signatures, stages, images or audio.
"""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import chapter_registered_continuation as R
from regress import chapter_visual_continuation as F


def records(by,out,selected,guards):
    """In-memory pin comparisons only. Never written to a manifest."""
    rows={}
    def ref(i):
        return {k:rows[i][k] for k in ('id','version','fp','sha256')}
    for sid in by:
        for o in out[sid]:
            row=dict(id=o['id'],kind=o['kind'],version=1,draft=False,
                     sha256=o.get('hash') or R.W.sha(R.W.canon(o)),
                     parents=[ref(i) for i in selected[sid]],guard_parents=[ref(i) for i in guards[sid]])
            row['fp']=R.record_fingerprint(row)
            rows[o['id']]=row
    return rows


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        g,inputs=F.chapter(Path(folder.name).resolve(),True)
        result=R.CP.continuation(g.p,g.h,inputs,g.pins)
        cls.left,cls.right=result['scenes']
        cls.project=result['project']
        cls.by,out,_,_,cls.selected,cls.guards=R.PC.project_structure(cls.project,R.PL.POLICY,ROOT,g.h)
        cls.owners={o['id']:(sid,o) for sid,outputs in out.items() for o in outputs}
        cls.rows=records(cls.by,out,cls.selected,cls.guards)
        cls.pins={i:R.CEL.pin(a) for i,a in cls.rows.items()}

    def local(self,z):
        return {k:z[k] for k in ('plan','stage','motion','camera')}

    def test_each_scene_selects_only_its_own_current_shot_and_picture(self):
        for z in (self.left,self.right):
            local=self.local(z)
            shot,found=R.visual_selection(local,self.by,self.owners,self.selected,self.pins)
            self.assertEqual(shot,z['shot_plan'])
            for key in ('xsheet','picture','guide'):
                self.assertEqual(found[key],z[key])
            self.assertNotIn('rendered',found)
            pins=dict(self.pins)
            pins.pop(shot)
            self.assertEqual(R.visual_selection(local,self.by,self.owners,self.selected,pins),(None,{}))
            pins=dict(self.pins)
            pins.pop(z['guide'])
            self.assertNotIn('guide',R.visual_selection(local,self.by,self.owners,self.selected,pins)[1])

    def test_selected_edges_cannot_be_replaced_by_foreign_or_guarded_roles(self):
        z=self.left
        for fault in ('other-camera','other-shot','guard-only-motion','other-intent','wrong-producer','draft'):
            with self.subTest(fault=fault):
                by=copy.deepcopy(self.by)
                chosen=copy.deepcopy(self.selected)
                def replace(key,role):
                    old,new=z[role],self.right[role]
                    chosen[z[key]]={new if i==old else i:self.owners[new] if i==old else o
                                    for i,o in chosen[z[key]].items()}
                if fault=='other-camera':replace('picture','camera')
                elif fault=='other-shot':replace('xsheet','shot_plan')
                elif fault=='guard-only-motion':chosen[z['xsheet']].pop(z['motion'])
                elif fault=='other-intent':replace('shot_plan','audio_intent')
                elif fault=='wrong-producer':by[z['guide']]['run']=['{py}','plan/schema.py']
                else:by[z['picture']]['diagnostic']=True
                self.assertRaises(ValueError,R.visual_selection,self.local(z),by,self.owners,chosen,self.pins)

    def test_current_pins_guard_complement_and_parent_order(self):
        guide=self.left['guide']
        def check(rows,pins):
            return R.visual_lineage([guide],rows,pins,self.owners,self.by,self.selected,self.guards)
        products=check(self.rows,self.pins)
        self.assertIn(self.left['shot_plan'],products)
        self.assertIn(self.left['picture'],products)
        self.assertNotIn(self.right['picture'],products)
        for fault in ('missing','stale','reordered','swap-guard','old-hash','draft'):
            with self.subTest(fault=fault):
                rows=copy.deepcopy(self.rows)
                a=rows[guide]
                if fault=='reordered':a['parents'].reverse()
                elif fault=='swap-guard':
                    a['parents'][-1],a['guard_parents'][0]=a['guard_parents'][0],a['parents'][-1]
                elif fault=='old-hash':a['parents'][0]['sha256']='9'*64
                elif fault=='draft':a['draft']=True
                elif fault=='stale':rows[self.left['camera']]['version']+=1
                # A recomputed fingerprint is insufficient to replace the
                # declared parent roles or a fresh ancestor version.
                a['fp']=R.record_fingerprint(a)
                pins={i:R.CEL.pin(v) for i,v in rows.items()}
                if fault=='missing':pins.pop(self.left['picture'])
                self.assertRaises(ValueError,check,rows,pins)

    def test_model_selection_uses_signed_content_not_filename(self):
        p=dict(id='src:record.json',kind='data',version=1,sha256='d'*64,fp='f'*64)
        i=p['id']
        owners={i:('tool',dict(source=True,hash=p['sha256']))}
        doc=dict(format='painter-model-1',provider='inert',model='inert',version='fixture',adapter='inert')
        self.assertEqual(R.visual_sources({i:p},owners,{i:p},{i:doc}),{'painter_model':i})
        self.assertEqual(R.visual_sources({i:p},owners,{},{i:doc}),{})
        self.assertEqual(R.visual_sources({i:p},owners,{i:p},{i:dict(doc,format='unrelated')}),{})
        self.assertRaises(ValueError,R.visual_sources,{i:p},owners,{i:dict(p,version=2)},{i:doc})
        self.assertRaises(ValueError,R.visual_sources,{i:p},owners,{i:p},{i:dict(doc,adapter='')})
        j='src:another.json'
        two={i:p,j:dict(p,id=j)}
        self.assertRaises(ValueError,R.visual_sources,two,{i:owners[i],j:owners[i]},two,{i:doc,j:doc})

    def test_no_record_only_approval_or_read_outside_signed_scope(self):
        with patch.object(R.LN,'proven',side_effect=AssertionError('receipt read')) as receipt:
            with patch.object(R.CEL,'approved',side_effect=AssertionError('premature gate')) as gate:
                self.assertRaises(R.MA.Refused,R.registered_visual,None,self.project,self.local(self.left),
                                  self.pins,self.by,self.owners,self.selected,self.guards,{}, {})
                receipt.assert_not_called()
                gate.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
