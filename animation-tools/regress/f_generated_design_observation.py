"""Data-only controls; no media read/write/decode or provider invocation."""
import sys,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from assets import generated_design_observation as G,design_adoption as DA,component_catalog as CC,historical_character_archive as HA,historical_character_observation as HO
from regress import f_design_adoption as FD
from finish import production_cels as PC
from studio import media_authority as MA
class Tests(unittest.TestCase):
    def packet(self):
        o,p,j,f=FD.data();pins=[FD.pin('jobs','design-art-job-set'),FD.pin('pack','design-art-candidate-pack'),FD.pin('source')]
        extra={}
        for r in o['roles']:
            if r['role'].startswith('foot:'):extra[r['role']]=dict(ankle=[1,2],heel=[2,3],toe=[3,4])
            if r['role'].startswith('expression:'):extra[r['role']]=dict(left_eye=[1,2],right_eye=[4,2],mouth_center=[3,4])
        return dict(format=G.INPUT,mode=G.C2,inputs=copy.deepcopy(sorted(pins,key=lambda p:p['id'])),observation=o,supplemental_landmarks=extra),pins
    def test_complete_packet(self):
        x,p=self.packet();self.assertEqual(G.submission_shape(x,p,G.C2),x['observation'])
        d=dict(format=G.INPUT,mode=G.C3,inputs=x['inputs'],observation={'format':CC.OBS},supplemental_landmarks={})
        self.assertEqual(G.submission_shape(d,p,G.C3),d['observation'])
    def test_changed_foreign_or_missing(self):
        for f in (lambda x:x['inputs'][0].update(sha256='f'*64),lambda x:x['inputs'].append(x['inputs'][0]),lambda x:x['supplemental_landmarks'].pop(next(iter(x['supplemental_landmarks']))),lambda x:x['supplemental_landmarks'][next(iter(x['supplemental_landmarks']))].update(ankle=[3,4],heel=[3,4]),lambda x:x.update(approval=True)):
            x,p=self.packet();f(x)
            with self.assertRaises(ValueError):G.submission_shape(x,p,G.C2)
    def test_missing_scope_precedes_every_read(self):
        for mode in G.MODES:
            c=SimpleNamespace(project={},id='out',file=Path('/not-authorized'))
            with patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')),patch.object(PC,'exact',side_effect=AssertionError('private hash called')),patch.object(Path,'read_bytes',side_effect=AssertionError('private read called')):
                with self.assertRaises(G.Hold):G.replay(c,object(),mode)
                with self.assertRaises(ValueError):G.stage(object(),None,{},[],[],None,G.declaration(mode,'out'),mode=mode)
    def test_recipe_requires_observation_and_recipe_scopes(self):
        m=SimpleNamespace(d={'artifacts':{'out':dict(kind=DA.RECIPE_KIND,parents=[dict(id='obs')]),'obs':dict(kind=DA.OBS_KIND),'jobs':dict(kind='design-art-job-set')}},_all_upstream=lambda i:{'obs','jobs'});c=SimpleNamespace(project={},id='out')
        with patch.object(HA,'require_read_scope',side_effect=[{},HA.Hold('recipe missing')]) as auth,patch.object(PC,'exact',side_effect=AssertionError('private hash called')):
            with self.assertRaises(G.Hold):G.prehash(c,m,G.C2,recipe=True)
            self.assertEqual([a.args[4] for a in auth.call_args_list],[G.C2,'character-sheet-recipe'])
    def test_signed_packet_manifest_current_not_owner_or_stale(self):
        import tempfile,json
        from regress import keys
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as td:
            t=Path(td).resolve();trust,sign=keys.make(t/'keys-out',{'owner':'owner','rev':'reviewer'})
            folder=t/'project';folder.mkdir();m=Manifest(folder/'manifest.json',project='test',trust=trust)
            rec={}
            for i,k in (('jobs','design-art-job-set'),('pack','design-art-candidate-pack'),('source','data')):
                f=folder/(i+'.json');f.write_text('{}');a=m.register(i,k,f)
                rec[i]=(f,m.d['artifacts'][i])
            x,p=self.packet();x['inputs']=sorted([PC.pin(a) for _,a in rec.values()],key=lambda v:v['id'])
            e=G.evidence(x)
            from finish import art_dispatch as AD
            m.source('exact disposable generated source fixture',True,sign['owner'])
            m.record('jobs',AD.AUTH_GATE,'PASS',[dict(rule='fixture',verdict='PASS',observed='disposable owner dispatch metadata')],AD.AUTH_RULES,by=sign['owner'])
            m.record('pack',G.GATE,'PASS',e,G.RULES,by=sign['owner'])
            with self.assertRaises(ValueError):G.signed_packet(m,rec,list(rec),G.C2)
            m.record('pack',G.GATE,'PASS',e,G.RULES,by=sign['rev'])
            o,p,b,_=G.signed_packet(m,rec,list(rec),G.C2);self.assertEqual(o,x['observation'])
            self.assertEqual(b['packet_sha256'],G.W.sha(G.W.canon(x)))
            m.record('pack',G.GATE,'PASS',e,G.RULES,by=sign['rev'])
            self.assertNotEqual(b,G.signed_packet(m,rec,list(rec),G.C2)[2])
            with self.assertRaises(ValueError):G.signed_packet(m,rec,['jobs','pack'],G.C2)
    def test_trusted_modes_are_private_and_closed(self):
        from studio import run as RUN,role_output as RO
        for mode in G.MODES:
            d=G.declaration(mode,'result');s=dict(id='stage',run=['{py}',G.WORKER,mode],inputs=['a','b','c','d'],makes=[d])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertTrue(RUN.media_stage(s))
            with self.assertRaises(ValueError):RUN.coordinator_mode({**s,'inputs':['a','b']})
if __name__=='__main__':unittest.main()
