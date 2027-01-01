"""Ordinary approved-layout final candidate guard proof.

The existing disposable approved-adaptive fixture mocks upstream artwork,
source/context standing and rig articulation only; actual exact source gate,
metric candidate, owner/reviewer documentary signatures, and both independent
layout replays remain real. No real art, provider, renderer or release.
"""
import copy,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import approved_adaptive_layout as AF
from motion import layout_approved as A,layout_requirements_record as MR,worker as W
from studio import native_gates as NG
from gateset import Ctx

class Tests(unittest.TestCase):
    def test_current_exact_candidate_guard_not_numeric_equivalent_copy(self):
        f=AF.Tests();m,project,put,oldstage,ids,rigs,art,key=f.fixture(1);self.addCleanup(f.doCleanups)
        # Same numerical geometry, two different independently registered
        # documentary calibration/claim scopes. Fixture material is supplied,
        # not inferred from the source word 'shelf'.
        P=A.CEL.read(m.file('plan'));src=A.CEL.read(m.file('story'));K=A.CEL.read(m.file('kit'));B=A.CEL.read(m.file('bindings'));Pr=A.CEL.read(m.file('props'))
        for p,r in Pr['props'].items():r['material']=dict(id='wood',source='synthetic documentary metric fixture only',sha256='1'*64)
        put('props','data',Pr)
        vals={};cl=[];u=src['units'][0]
        for role,z in (('kit',K),('bindings',B),('props',Pr)):
            for path,v in A.leaves(z):
                k=role+path;vals[k]=v;cl.append(dict(role=role,path=path,calibration='calibration',measurement=k))
        cal=dict(format=A.CAL,origin='synthetic independent documentary fixture A',basis='rh-yup-m',units=W.UNITS,source_unit=u['id'],quote=u['text'],span=[0,len(u['text'])],method='surveyed-metric',values=vals)
        put('claims','data',dict(format=A.CLAIMS,fields=cl));put('calibration','data',cal)
        alt=copy.deepcopy(cl)
        for x in alt:x['calibration']='calibration-alt'
        altcal=copy.deepcopy(cal);altcal['origin']='synthetic independent documentary fixture B'
        put('claims-alt','data',dict(format=A.CLAIMS,fields=alt));put('calibration-alt','data',altcal)
        put('unrelated','data',{'format':'foreign-scope'})
        m.source('synthetic fixture source only',True,key['fixture-owner'])
        home=m.path.parent
        def stage(worker,mode,i,selected,guards):
            out=worker.declaration(mode,i);s=dict(id=i+'-stage',run=['{py}',worker.WORKER,mode],inputs=list(selected),guard_inputs=list(guards),makes=[out],cwd='.')
            project['stages'].append(s);folder=home/'.staging'/('metric-bind-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
            worker.stage_metadata(m,ROOT,project,selected,guards,folder,out,mode=mode,code_only=False)
            return put(i,out['kind'],(folder/out['path']).read_bytes(),selected,guards)
        with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
            q=stage(MR,MR.REQUEST,'metric-work',['story','plan','src-record'],[]);self.assertEqual(MR.gate(q)[0]['verdict'],'PASS',MR.gate(q))
            ca=stage(MR,MR.CANDIDATE,'metric-candidate-A',['metric-work',*ids],art);self.assertEqual(MR.gate(ca)[0]['verdict'],'PASS',MR.gate(ca))
            other=['claims-alt' if i=='claims' else 'calibration-alt' if i=='calibration' else i for i in ids]
            cb=stage(MR,MR.CANDIDATE,'metric-candidate-B',['metric-work',*other],art);self.assertEqual(MR.gate(cb)[0]['verdict'],'PASS',MR.gate(cb))
            d1,d2=A.CEL.read(ca.file),A.CEL.read(cb.file);self.assertEqual(d1['numerical']['layout_sha256'],d2['numerical']['layout_sha256']);self.assertNotEqual(d1['adaptive_review_request_sha256'],d2['adaptive_review_request_sha256'])
            rc=stage(A,A.REVIEW,'review',ids,art);d=A.CEL.read(rc.file);self.assertEqual(A.gate(rc)[0]['verdict'],'PASS')
            m.record('review',A.OWNER,'PASS',A.decision(A.OWNER,d),A.OWNER_RULE,by=key['fixture-owner']);m.record('review',A.REVIEWER,'PASS',A.decision(A.REVIEWER,d),A.SRC_RULE,by=key['fixture-reviewer'])
            co=stage(A,A.CONSTRAINT,'constraints',['review','plan',*rigs],art);self.assertEqual(A.gate(co)[0]['verdict'],'PASS')
            l=stage(A,A.LAYOUT,'layout',['constraints','plan',*rigs],[*art,'metric-candidate-A']);self.assertEqual(NG.layout(l)[0]['verdict'],'PASS',NG.layout(l))
            # Once the project declares the metric procurement path, omission
            # is refused by both the actual worker and independent gate.
            with self.assertRaisesRegex(ValueError,'native source metric candidate guard required'):stage(A,A.LAYOUT,'omitted-layout',['constraints','plan',*rigs],art)
            self.assertNotIn('omitted-layout',m.d['artifacts'])
            omitted=put('forged-omitted','metric-layout',l.file.read_bytes(),['constraints','plan',*rigs],art)
            self.assertEqual(NG.layout(omitted)[0]['verdict'],'FAIL')
            # Extra unrelated selected data is not a calibration claim.
            with self.assertRaisesRegex(ValueError,'extra or missing selected source geometry'):stage(MR,MR.CANDIDATE,'extra-candidate',['metric-work',*ids,'unrelated'],art)
            # Restore the previously pinned source event before the remaining
            # negative tests by keeping it unchanged (the grant below is not needed).
            with self.assertRaisesRegex(ValueError,'exact approved review selected'):stage(A,A.LAYOUT,'wrong-layout',['constraints','plan',*rigs],[*art,'metric-candidate-B'])
            self.assertNotIn('wrong-layout',m.d['artifacts'])
            with self.assertRaisesRegex(ValueError,'exact one distinct'):stage(A,A.LAYOUT,'duplicate-layout',['constraints','plan',*rigs],[*art,'metric-candidate-A','metric-candidate-B'])
            # Forged old layout bytes on an alternate candidate guard also
            # fail independent actual final layout gate.
            bad=put('forged','metric-layout',l.file.read_bytes(),['constraints','plan',*rigs],[*art,'metric-candidate-B'])
            self.assertEqual(NG.layout(bad)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
