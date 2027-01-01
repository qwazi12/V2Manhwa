"""Chapter continuation from existing metadata through the real DG validator.

The shared chapter fixture copies the repository's pinned, incomplete
24-byte dimensions header into a disposable metadata tree. There are no
pixels, generated headers, audio, workers, codecs, accounts or signatures.
"""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import chapter_pipeline_requests as F
from regress.source_fixture_helpers import pin
from studio import chapter_pipeline_requests as CP, chapter_visual_requests as VR
from motion import worker as W
from plan import schema as X


def chapter(home, multiple, world=False):
    args=(('oak','Mira','waits',['shop','yard'],['cup','crate']) if multiple else
          ('ash','Niko','waits',['hall'],['clock']))
    g,data,inputs=F.fixture(home,args)
    inputs['audio_intent']=F.intent(g,'wordless')
    metric=CP.M.compile_scope(*data)
    # Inert planner input shaped like an already registered metric document.
    # No approval API, fresh source verification or worker is called.
    metric['actual_source_coverage_verified']=True
    metric['scope_sha256']=X.sha({k:v for k,v in metric.items() if k!='scope_sha256'})
    p=g.stage('metric-work',CP.M.WORKER,CP.M.MODE,CP.M.declaration('metric-work'),
              ['source-work','actor','environment','prop'])
    inputs['metric_work']=g.doc(p,metric)
    scenes=[s['scene'] for s in metric['scenes']]
    inputs['metric_documents']={s:[g.raw(s+'-doc-'+str(i)) for i in range(5)] for s in scenes}
    inputs['segment_model']=g.raw('model','data',W.sha(W.MODEL.read_bytes()),W.MODEL)
    if world:
        fields=('continuity_author_source','continuity_author_review',
                'world_directive_source','world_directive_review')
        inputs['world_evidence']={s:{k:g.raw(s+'-'+k) for k in fields} for s in scenes}
    return g,inputs


def registered(g, project):
    # Stand-in pins for stage identity comparison, never execution receipts.
    pins=dict(g.pins)
    for st in project['stages']:
        for o in st.get('makes',[]):
            pins.setdefault(o['id'],pin(o['id'],o['kind'],W.sha(W.canon(o))))
    return pins


class Tests(unittest.TestCase):
    def test_same_chapter_declares_sound_and_pictures_in_dependency_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            for multiple in (False,True):
                g,inputs=chapter(Path(tmp).resolve(),multiple,world=True)
                for scene,fields in inputs['world_evidence'].items():
                    for key in ('wind_authoring_source','wind_review','air_review_packet','air_field_reference'):
                        fields[key]=g.raw(scene+'-'+key)
                    fields['air_material_references']=[g.raw(scene+'-material')]
                result=CP.continuation(g.p,g.h,inputs,g.pins)
                self.assertIn('audio_master',result['global_roles'])
                self.assertNotIn('final_complete',result['global_roles'])
                self.assertTrue(any(h['scope']=='global-final' and 'visual_admission' in h['reason']
                                    for h in result['holds']))
                self.assertNotIn('visual_admission',result['global_roles'])
                self.assertFalse(result['can_execute'] or result['production_release'])
                requests={r['id']:r for r in result['requests']}
                for z in result['scenes']:
                    self.assertIn(z['shot_plan'],requests[z['sound_plan']]['inputs'])
                    self.assertIn(z['sound_plan'],requests[z['native_obligation_intent']]['inputs'])
                    self.assertIn(z['picture'],requests[z['native_obligation_intent']]['inputs'])
                    self.assertIn(z['effects_master'],requests[result['global_roles']['audio_admission']]['inputs'])
                repeat=CP.continuation(result['project'],g.h,inputs,g.pins)
                self.assertEqual(repeat['requests'],[])
                self.assertEqual(repeat['project'],result['project'])
                first=result['scenes'][0]['scene']
                del inputs['world_evidence'][first]['wind_review']
                held=CP.continuation(g.p,g.h,inputs,g.pins)
                self.assertNotIn('audio_master',held['global_roles'])
                self.assertNotIn('sound_plan',held['scenes'][0])
                if multiple:
                    self.assertEqual(held['scenes'][1]['sound_plan'],result['scenes'][1]['sound_plan'])

    def test_approval_must_name_distinct_preview_plans_on_one_guide(self):
        owners={};selected={};acceptances=[]
        def node(i,kind,rate=None,parents=()):
            owners[i]=(i,dict(id=i,kind=kind,fps=rate))
            selected[i]=list(parents)
            return i
        guide=node('guide',VR.EVIDENCE_ROLES['guide'])
        other=node('other',VR.EVIDENCE_ROLES['guide'])
        for rate in VR.RATES:
            for pose in ('physical','drawing'):
                stem=pose+'-'+str(rate)
                plan=node(stem,VR.PVT.KIND,rate,[guide])
                acceptances.append(node('accepted-'+stem,VR.PVT.ACCEPT,rate,[plan]))
        VR.preview_sources(acceptances,guide,owners,selected.__getitem__)
        for fault in ('another-guide','other-rate','same-plan','missing-plan'):
            bad=copy.deepcopy(selected)
            if fault=='another-guide':bad['drawing-24']=[other]
            elif fault=='other-rate':bad['accepted-drawing-24']=['drawing-60']
            elif fault=='same-plan':bad['accepted-drawing-24']=['physical-24']
            else:bad['accepted-drawing-24']=[]
            self.assertRaises(ValueError,VR.preview_sources,acceptances,guide,owners,bad.__getitem__)

    def test_picture_after_shots_and_scoped_environment_for_each_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            for multiple in (False,True):
                g,inputs=chapter(Path(tmp).resolve(),multiple,world=True)
                original=copy.deepcopy(g.p)
                out=CP.continuation(g.p,g.h,inputs,g.pins)
                self.assertEqual(g.p,original)
                self.assertEqual(len(out['scenes']),2 if multiple else 1)
                self.assertFalse(out['can_execute'] or out['actual_source_grant_verified'] or out['production_release'])
                self.assertNotIn('visual_admission',out['global_roles'])
                self.assertTrue(any(h['scope']=='global-visual' for h in out['holds']))
                requests={r['id']:r for r in out['requests']}
                stages={s['id']:s for s in out['project']['stages']}
                for z in out['scenes']:
                    self.assertEqual(z['current_visual'],{})
                    self.assertNotIn('render_request',z)
                    self.assertNotIn('cel_jobs',z)
                    self.assertEqual(tuple(requests[z[k]]['mode'] for k in ('xsheet','picture')),VR.NP.MODES)
                    self.assertEqual(requests[z['xsheet']]['inputs'],[z['plan'],z['motion'],z['shot_plan']])
                    self.assertEqual(requests[z['picture']]['inputs'],[z['motion'],z['camera'],z['xsheet'],*z['rigs']])
                    self.assertEqual(requests[z['guide']]['inputs'],
                                     [z['stage'],z['motion'],z['camera'],z['xsheet'],z['picture'],*z['rigs']])
                    for k in ('picture','guide'):
                        self.assertEqual(stages[z[k]]['guard_inputs'],z['articulations'])
                    for k in ('background_layout_request','background_layout','environment_art_work'):
                        self.assertIn(z['picture'],requests[z[k]]['inputs'])
                resumed=CP.continuation(out['project'],g.h,inputs,g.pins)
                self.assertEqual(resumed['requests'],[])
                self.assertEqual(resumed['project'],out['project'])

    def test_current_lineage_and_wrong_scene_even_with_common_chapter_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            g,inputs=chapter(Path(tmp).resolve(),True)
            out=CP.continuation(g.p,g.h,inputs,g.pins)
            project=out['project']
            pins=registered(g,project)
            left,right=out['scenes']
            s,t=left['scene'],right['scene']
            evidence={z['scene']:{k:pins[z[k]] for k in ('xsheet','picture','guide')} for z in out['scenes']}
            current=dict(inputs,visual_evidence=evidence,
                         environment_evidence={s:{'picture-plan':evidence[s]['picture']}})
            resumed=CP.continuation(project,g.h,current,pins)
            self.assertEqual(resumed['requests'],[])
            self.assertEqual(resumed['scenes'],out['scenes'])
            for fault in ('stale','wrong-scene','wrong-kind','wrong-picture','unknown-scene','unknown-field',
                          'wrong-source','draft','untrusted','duplicate','missing-ancestor'):
                with self.subTest(fault=fault):
                    bad=copy.deepcopy(current)
                    e=bad['visual_evidence'][s]
                    p=copy.deepcopy(project)
                    have=dict(pins)
                    guide=next(st for st in p['stages'] if st['id']==left['guide'])
                    if fault=='stale':e['guide']['version']+=1
                    elif fault=='wrong-scene':e['guide']=evidence[t]['guide']
                    elif fault=='wrong-kind':e['guide']=evidence[s]['xsheet']
                    elif fault=='wrong-picture':e['picture']=evidence[t]['picture']
                    elif fault=='unknown-scene':bad['visual_evidence']['other']={}
                    elif fault=='unknown-field':e['approval']=True
                    elif fault=='wrong-source':e['painter_model']=evidence[s]['guide']
                    elif fault=='draft':guide['diagnostic']=True
                    elif fault=='untrusted':guide['run']=['{py}','plan/schema.py']
                    elif fault=='duplicate':
                        other=copy.deepcopy(guide)
                        other['id']='another-guide'
                        other['makes']=CP.DG.declaration(guide['run'][2],other['id'],
                                                        dict(output_id=other['id'],scoped=True))[2]
                        p['stages'].append(other)
                    else:have.pop(left['camera'])
                    self.assertRaises(ValueError,CP.continuation,p,g.h,bad,have)

    def test_missing_declarations_or_evidence_cannot_supply_a_global_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            g,inputs=chapter(Path(tmp).resolve(),True)
            out=CP.continuation(g.p,g.h,inputs,g.pins)
            z=out['scenes'][0]
            pins=registered(g,out['project'])
            supplied=dict(inputs,visual_evidence={z['scene']:{'picture':pins[z['picture']]}})
            # A pin alone cannot make an as-yet undeclared stage current.
            missing=CP.continuation(g.p,g.h,supplied,pins)
            self.assertTrue(any(h['scope']=='source-prerequisite' for h in missing['holds']))
            self.assertNotIn('visual_admission',missing['global_roles'])
            for field in ('segment_model','metric_documents'):
                bad=copy.deepcopy(inputs)
                if field=='metric_documents':bad[field].pop(z['scene'])
                else:bad.pop(field)
                held=CP.continuation(g.p,g.h,bad,g.pins)
                self.assertTrue(held['holds'])
                self.assertFalse(any('picture' in row for row in held['scenes']))
                self.assertNotIn('visual_admission',held['global_roles'])


if __name__=='__main__':unittest.main(verbosity=2)
