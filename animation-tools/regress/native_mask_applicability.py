"""Source-neutral finite geometry and metadata-only independent evidence roles.
No media, codecs, observer, signature or provider execution."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'regress')]
from render import native_render_acquisition as A,native_nonactor_observation as N,native_render_assets as NA,observed_render as O,native_render_media_worker as NM
from studio import role_output as RO
from regress import production_contract as PF
import rendered as RD

def case(which):
    M=np.array([[200,0,20,0],[0,200,20,0],[0,0,1,0]],float);w=h=40
    # Continuous finite exclusion, not zero ray samples. Two unrelated
    # geometry classes: an actor's capsule and a narrow static prop polygon.
    if which=='actor':
        proof=RD.proven_camera_outside(M,[1,0,2],[1,.1,2],.05,w,h);inside=RD.proven_camera_outside(M,[0,0,2],[0,.001,2],.0002,w,h)
    else:
        proof=N.finite_polygon_out(M,[[1,0,2],[1,.2,2],[1.1,.2,2],[1.1,0,2]],w,h);inside=N.finite_polygon_out(M,[[0,0,2],[0,.0001,2],[.0001,.0001,2],[.0001,0,2]],w,h)
    assert proof and inside is None
    j=dict(owed=[which],expected=dict(parts=[dict(id=which,state='out')]),geometry={which:dict(state='out',runs=[],unknown=None,out_geometry=proof)},source_holds=[])
    acq=dict(associated={},faults=[],unknown=[]);return j,acq
class Tests(unittest.TestCase):
    def test_only_proven_out_can_omit_masks(self):
        for who in ('actor','set-prop'):
            j,a=case(who)
            self.assertEqual(A.evidence_roster(j,a,{}, {},['p']),dict(visible=set(),amodal=set()))
            self.assertRaises(A.Hold,A.evidence_roster,j,a,{}, {},[])
            # A zero-sampled subpixel shape, near-plane uncertainty and an
            # actual source part declared out while in-frame are all held.
            for field,value in [('out_geometry',None),('runs',[[0,1]]),('unknown','depth')]:
                k=copy.deepcopy(j);k['geometry'][who][field]=value
                self.assertRaises(A.Hold,A.evidence_roster,k,a,{}, {},['p'])
            for state in ('visible','partial','occluded'):
                k=copy.deepcopy(j);k['expected']['parts'][0]['state']=state;k['geometry'][who].update(state=state,out_geometry=None,runs=[[0,1]] if state!='occluded' else [])
                ac=copy.deepcopy(a);v={} if state=='occluded' else {who:'visible-ref'};ac['associated']={} if state=='occluded' else {who:{}}
                self.assertRaises(A.Hold,A.evidence_roster,k,ac,v,{},['p'])
                if state!='occluded':
                    self.assertRaises(ValueError,A.evidence_roster,k,ac,{}, {who:'amodal'},['p'])
                    self.assertRaises(A.Hold,A.evidence_roster,k,a,{}, {who:'amodal'},['p'])
                self.assertEqual(A.evidence_roster(k,ac,v,{who:'amodal'},['p'])['amodal'],{who})
            self.assertRaises(ValueError,A.evidence_roster,j,a,{'foreign':'mask'},{},['p'])
            self.assertRaises(A.Hold,A.evidence_roster,j,a,{},{'foreign':'mask'},['p'])
    def test_aggregate_requires_exact_direct_frame_masks_and_plate(self):
        root=Path('/tmp/five-inert-metadata')
        for who in ('actor','set-prop'):
            rec={};rows=[];selected=[]
            for n,state in enumerate(('out','visible','occluded')):
                refs=[];parts=[];parents=[]
                kinds=[NA.PLATE]+([NA.VISIBLE,NA.AMODAL] if state=='visible' else [NA.AMODAL] if state=='occluded' else [])
                part=dict(id=who,visible=None,amodal=None)
                for k in kinds:
                    i=k+str(n);p=root/(i+'.bytes');a=dict(id=i,kind=k,sha256=('%064x'%(len(rec)+1)),draft=False);rec[i]=(p,a);parents.append(dict(id=i));selected.append(i);ref=dict(path=p.name,sha256=a['sha256'])
                    if k==NA.VISIBLE:part['visible']=ref
                    elif k==NA.AMODAL:part['amodal']=ref
                    else:plate=ref
                if state!='out':parts.append(part)
                i='frame'+str(n);rec[i]=(root/(i+'.json'),dict(kind=O.KIND,id=i,draft=False,parents=parents));rows.append((i,dict(observed=dict(parts=parts),plate=plate)))
            self.assertEqual(O.exact_frame_asset_roster(root,rec,rows,selected),set(selected))
            for i in selected:
                self.assertRaises(ValueError,O.exact_frame_asset_roster,root,rec,rows,[x for x in selected if x!=i])
            b=copy.deepcopy(rows);b[0][1].pop('plate');self.assertRaises(ValueError,O.exact_frame_asset_roster,root,rec,b,selected)
            b=copy.deepcopy(rows);b[1][1]['observed']['parts'][0]['visible']=None;self.assertRaises(ValueError,O.exact_frame_asset_roster,root,rec,b,selected)
            b=copy.deepcopy(rows);b[2][1]['observed']['parts'][0]['amodal']=b[1][1]['observed']['parts'][0]['amodal'];self.assertRaises(ValueError,O.exact_frame_asset_roster,root,rec,b,selected)
    def test_static_plate_required_and_per_tick_optional_masks(self):
        f=PF.Tests('test_complete_inventory_is_held_not_production');f.setUp();self.addCleanup(f.tearDown)
        self.assertFalse(f.req['native-observed-empty-plate'].optional)
        self.assertTrue(f.req['native-observed-mask'].optional);self.assertTrue(f.req['native-amodal-mask'].optional)
        # Add a second frame with no visible or amodal mask declaration,
        # simultaneously preserving independently owed masks on first frame.
        # Static declaration does not decide whether it is genuinely out;
        # actual independent frame gate in test above does that.
        base={r:f.st(r) for r in ('native-frame-observation','native-visible-acquisition','native-observed-empty-plate','native-observed-mask','native-amodal-mask')}
        clones={}
        for role in ('native-visible-acquisition','native-observed-empty-plate','native-frame-observation'):
            old=base[role];s=copy.deepcopy(old);s['id']+='-second';o=s['makes'][0];o['id']+='-second'
            if role=='native-observed-empty-plate':
                sc=dict(candidate={'id':'fixture-render','version':1,'fingerprint':'a'*64,'sha256':'b'*64},rate='24',n=1,i=10,shot='S',logical={})
                s['makes']=[NM.declaration(NA.PLATE,o['id'],sc,'empty-plate')]
            else:o.update(frames=[10,11],path=RO.scoped(o['id'],o['kind']+'.json'))
            clones[role]=s
            if role=='native-frame-observation':
                # Only exact current acquisition + plate, never another tick.
                for r in ('native-visible-acquisition','native-observed-empty-plate','native-observed-mask','native-amodal-mask'):
                    orig=base[r];s['needs'].remove(orig['id']);s['inputs'].remove(orig['makes'][0]['id'])
                    if r in clones:
                        s['needs'].append(clones[r]['id']);s['inputs'].append(clones[r]['makes'][0]['id'])
            f.project['stages'].insert(f.project['stages'].index(f.st('observed-render')),s);f.scope['bindings'][role].append(s['id'])
        agg=f.st('observed-render')
        for role in ('native-frame-observation','native-observed-empty-plate'):
            s=clones[role];agg['needs'].append(s['id']);agg['inputs'].append(s['makes'][0]['id'])
        r=f.report();self.assertTrue(r['shape_complete'],r['structural_faults']);self.assertFalse(r['production_ready'])
        # An actual foreign-tick mask is not a valid substitute for missing
        # second-frame proof, even if the project's role inventory has one.
        s=clones['native-frame-observation'];orig=base['native-observed-mask'];s['needs'].append(orig['id']);s['inputs'].append(orig['makes'][0]['id'])
        f.has(f.report(),'NATIVE_OBSERVATION_APPLICABILITY','native-frame-observation')
        s['needs'].pop();s['inputs'].pop()
        # Missing required own plate is held even with another frame's plate.
        own=clones['native-observed-empty-plate'];s['needs'].remove(own['id']);s['inputs'].remove(own['makes'][0]['id'])
        f.has(f.report(),'NATIVE_OBSERVATION_APPLICABILITY','native-frame-observation')
if __name__=='__main__':unittest.main(verbosity=2)
