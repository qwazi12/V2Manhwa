"""Actual local Bloodshot GPU stills only when explicit fixture executable named.
Original synthetic flat colored rectangles, no user source or production approval.
"""
import copy,json,os,sys,tempfile,unittest
from pathlib import Path
import cv2,numpy as np
from f8_bloodshot_layers import GateCases
import bloodshot_scene as BS,bloodshot_layers as BL,worker as BW,policy as PL

class Cases(unittest.TestCase):
    def setUp(self):
        self.g=GateCases('test_actual_live_review');self.g.setUp();self.addCleanup(self.g.tearDown);g=self.g
        # Rebind the fixture to actual 240Hz native 30-tick duration; exactly 3
        # 24fps frames. The production receipt marks omitted other rates false.
        M=dict(format='motion-3',skeletons={},hz=240,samples_n=31,samples=[dict(i=i) for i in range(31)]);mh=g.put('movement','movement',M);g.m.record('movement','fixture-check','PASS',[PL.rec('TEST','PASS','synthetic only')],rule_version='fixture-only')
        X=json.loads((g.p/'xsheet').read_text());X['motion']['sha256']=mh
        for n,x in enumerate(X['rates']['24']['frames']):x['i']=n*10;x['show']={a:f'{a}@{n*10}' for a in x['show']}
        xh=g.put('xsheet','xsheet',X,['movement']);g.m.record('xsheet','fixture-check','PASS',[PL.rec('TEST','PASS','synthetic only')],rule_version='fixture-only')
        P=json.loads((g.p/'layerplan').read_text());P['motion']['sha256']=mh;P['xsheet']['sha256']=xh
        for n,f in enumerate(P['expected']['24']):f['i']=n*10;[p.update(drawn_i=n*10) for p in f['parts']]
        g.put('layerplan','pictureplan',P,['movement','camera','xsheet']);g.m.record('layerplan','fixture-check','PASS',[PL.rec('TEST','PASS','synthetic only')],rule_version='fixture-only')
        q=BS.RQ.build(g.m,g.policy,dict(movement='movement',camera='camera',xsheet='xsheet',layerplan='layerplan',designs=['design']));g.q=q;g.A.update(request=q['id'],inputs=q['inputs'])
        for n,f in enumerate(g.A['rates']['24']):f['i']=n*10;f['show']=X['rates']['24']['frames'][n]['show'];[v.update(drawn_i=n*10) for v in f['layers'] if 'drawn_i' in v]
        g.put('request','renderrequest',q,['movement','camera','xsheet','layerplan','design']);g.m.record('request','request','PASS',[PL.rec('TEST','PASS','synthetic exact request only')],rule_version=BS.RQ.RULES);g.m.record('request','render','PASS',[PL.rec('TEST','PASS','temporary owner only')],rule_version='owner-1',by=g.owner)
        for rid in g.parents[1:]:
            b=(g.p/rid).read_bytes();g.put(rid,'bloodshot-raster',b,['request']);F=BL.raster_findings(g.m,g.policy,rid);self.assertEqual(F[0]['verdict'],'PASS',F);g.m.record(rid,'bloodshot-raster','PASS',F,rule_version=BL.RASTER_RULES)
        g.reledger();E=g.findings();self.assertEqual(E[0]['verdict'],'PASS',E);g.m.record('ledger','bloodshot-pixels','NEEDS REVIEW',E,rule_version=BL.RULES)
        for f in g.m.findings('ledger','bloodshot-pixels'):g.m.resolve('ledger','bloodshot-pixels',f['finding'],g.reviewer,'synthetic fixture only','actual original synthetic raster evidence',rule_version=BL.RULES)
        g.m.record('ledger','bloodshot-art','PASS',[PL.rec('TEST','PASS','temporary fixture owner only')],rule_version='owner-1',by=g.owner)
    def test_multi_rate_roster(self):
        M=dict(format='motion-3',hz=240,samples_n=21,samples=[dict(i=i) for i in range(21)]);q={'rates':{str(r):dict(fps=[r,1],frames_n=r//12,frames=[dict(n=n,i=n*(240//r),shot='s') for n in range(r//12)]) for r in (24,48,60)}};out=BW.roster(q,M);self.assertEqual([len(out[r]) for r in ('24','48','60')],[2,4,5]);q['rates']['60']['frames'][1]['i']+=1;self.assertRaises(BS.RQ.Refused,BW.roster,q,M)
    def test_bad_timestamp(self):
        d=self.g.p/'batch';d.mkdir();q=BW.roster(self.g.q,dict(format='motion-3',hz=240,samples_n=31,samples=[dict(i=i) for i in range(31)]))['24'];self.assertRaises(BS.RQ.Refused,BW.check_batch,d,{'pictures':[dict(frame=x['n'],t_ns=x['t_ns']+1) for x in q]},q,self.g.q['size'])
    def test_missing_frame(self):
        d=self.g.p/'batch';d.mkdir();q=BW.roster(self.g.q,dict(format='motion-3',hz=240,samples_n=31,samples=[dict(i=i) for i in range(31)]))['24'];self.assertRaises(BS.RQ.Refused,BW.check_batch,d,{'pictures':[dict(frame=x['n'],t_ns=x['t_ns']) for x in q]},q,self.g.q['size'])
    def test_unavailable_exe(self):
        g=self.g;o=g.p/'new';self.assertRaises(BS.RQ.Refused,BW.render,g.m,g.policy,'request','ledger',o,'/nonexistent','0'*64);self.assertFalse(o.exists())
    def test_changed_ledger_refuses_before_execution(self):
        g=self.g;o=g.p/'new';(g.p/'a').write_bytes(b'bad');self.assertRaises(BS.RQ.Refused,BW.render,g.m,g.policy,'request','ledger',o,'/usr/bin/false',BW.sha(Path('/usr/bin/false').read_bytes()));self.assertFalse(o.exists())
    def test_positive_pixel_batch_and_tamper(self):
        d=self.g.p/'batch';d.mkdir();q=BW.roster(self.g.q,dict(format='motion-3',hz=240,samples_n=31,samples=[dict(i=i) for i in range(31)]))['24'];S={'pictures':[dict(frame=x['n'],t_ns=x['t_ns']) for x in q]}
        for i in range(3): cv2.imwrite(str(d/f'f{i}.png'),np.full((180,320,3),i*30,np.uint8))
        F=BW.check_batch(d,S,q,self.g.q['size']);self.assertEqual(len(F),3);self.assertEqual(len({r['decoded_bgr_sha256'] for r in F}),3);(d/'extra.png').write_bytes(b'bad');self.assertRaises(BS.RQ.Refused,BW.check_batch,d,S,q,self.g.q['size'])
    def test_atomic_failed_process(self):
        g=self.g;o=g.p/'new';exe=Path('/usr/bin/false');
        with self.assertRaises(BW.RenderFailed) as e:BW.render(g.m,g.policy,'request','ledger',o,exe,BW.sha(exe.read_bytes()),timeout=5,diagnostic_legacy=True,approved_media=True)
        self.assertEqual(e.exception.receipt['status'],'FAIL_NO_OUTPUT_PUBLISHED');self.assertEqual(e.exception.receipt['phase'],'lint');self.assertFalse(o.exists());self.assertFalse(any(g.p.glob('.bloodshot-attempt-*')))
    def test_real_actual_stills(self):
        exe=os.environ.get('BLOODSHOT_SYNTHETIC_RENDER_EXE');
        if not exe:self.skipTest('no actual local synthetic render authorized')
        g=self.g;o=g.p/'actual';r=BW.render(g.m,g.policy,'request','ledger',o,exe,BW.sha(Path(exe).read_bytes()),timeout=90,host_cwd=Path(exe).resolve().parent.parent,diagnostic_legacy=True,approved_media=True);self.assertFalse(r['complete_three_rates']);self.assertEqual(len(r['rates']['24']),3);self.assertEqual([x['t_ns'] for x in r['rates']['24']],[0,41666666,83333333]);
        a=cv2.imread(str(o/'24/f0.png'));self.assertEqual(a.shape,(180,320,3));self.assertGreater(len(np.unique(a.reshape(-1,3),axis=0)),2);print('ACTUAL SYNTHETIC PIXELS',json.dumps(r['rates']['24']));print('colors',a[0,0].tolist(),a[40,50].tolist(),a[40,80].tolist())
if __name__=='__main__':unittest.main(verbosity=2)
