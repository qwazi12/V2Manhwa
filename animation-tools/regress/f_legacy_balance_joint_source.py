"""Exact legacy gate coverage on two unrelated original numeric/data fixtures.
No art, rendering, audio, or source approval. Legacy proxy limits remain.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'gates'),str(ROOT/'grey3d'),str(ROOT)]
from studio import gateset as G
from studio.manifest import Manifest
import joint_check as J

class Tests(unittest.TestCase):
    def pose(self,k):
        name='bookkeeper' if not k else 'orchard-worker'
        dx,dz,scale=(0.,0.,1.) if not k else (3.,-5.,1.15)
        raw={'hip':(0,.96,0),'neck':(0,1.45,0),'head':(0,1.65,0)}
        for side,sign in [('L',-1),('R',1)]:
            raw.update({side+'hip':(.12*sign,.96,0),side+'knee':(.12*sign,.47,.07),side+'ankle':(.12*sign,.02,0),side+'sh':(.2*sign,1.43,0),side+'elbow':(.24*sign,1.13,.02),side+'hand':(.22*sign,.85,.09)})
        # Chest direction is a vector, never translated as position.
        pose={i:[dx+x*scale,y*scale,dz+z*scale] for i,(x,y,z) in raw.items()};pose['chestf']=[0,0,1]
        return name,pose
    def test_balance(self):
        for k in (0,1):
            a,j=self.pose(k);shot=dict(id=a+'-stationary',t=(0,.5))
            frames=[dict(t=i/24,J={a:copy.deepcopy(j)}) for i in range(12)]
            def rows(fr,held=()):
                return [r for r in G.blocking.check(fr,shot,held=held)[0] if r['rule']=='BLK-06']
            pos=rows(frames);self.assertEqual(len(pos),1);self.assertEqual(pos[0]['verdict'],'PASS')
            bad=copy.deepcopy(frames)
            for f in bad:f['J'][a]['hip'][0]+=.55
            r=rows(bad)[0];self.assertEqual(r['verdict'],'NEEDS REVIEW');self.assertEqual(r['frames'],[0,10]);self.assertIn('11 frames',r['observed'])
            # The checker explicitly excludes held bodies; this is not a
            # measured support force or whole-body centre-of-mass result.
            self.assertEqual(rows(bad,held=[a])[0]['verdict'],'PASS')
    def test_joint(self):
        for k in (0,1):
            a,j=self.pose(k)
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/'bake.json';c=G.Ctx(tmp,a,p);gate=G.ROUTES['bake']['joints'][0]
                def run(pose):
                    p.write_text(json.dumps({'frames':[dict(t=0,J={a:pose})]}));return gate(c)
                control=run(j);self.assertTrue(control and all(r['rule']=='JNT' and r['verdict']=='PASS' for r in control),control)
                bad=copy.deepcopy(j);bad['Lhand']=list(j['Lsh']) # opposite upper and forearm axes, 180°
                self.assertGreater(J.measure(bad)['L elbow'][1],J.HARD['elbow'])
                fault=run(bad);self.assertTrue(any(r['rule']=='JNT' and r['verdict']=='FAIL' and 'elbow' in r['observed'] for r in fault),fault)
                bad=copy.deepcopy(j);x,y,z=j['Lknee'];bad['Lankle']=[x,y-.2,z+.45]
                self.assertGreater(J.measure(bad)['L knee way'][1],J.HARD['knee_wrong_way'])
                fault=run(bad);self.assertTrue(any(r['verdict']=='FAIL' and 'knee_wrong_way' in r['observed'] for r in fault),fault)
    def test_sheet(self):
        for k in (0,1):
            a,_=self.pose(k)
            with tempfile.TemporaryDirectory() as tmp:
                r=Path(tmp);p=r/'sheet.json';m=Manifest(r/'manifest.json',project=a)
                unit='m' if not k else 'cm';factor=1 if not k else 100
                s=dict(format=G.rigcontract.SHEET,id=a+'-sheet',version=1,character=a,skeleton='humanoid',unit=unit,scale=1.,rest={b:factor*(.28 if b.endswith(('upper','fore')) else .45) for b in G.rigcontract.HUMANOID},fixture=True)
                def check(obj,draft=True):
                    p.write_text(json.dumps(obj));m.register('sheet','design',p.name,draft=draft);return G.g_sheetdata(G.Ctx(r,a,p,m=m,id='sheet'))
                self.assertEqual(check(s)[0]['verdict'],'PASS')
                for bad in (dict(s,unit='unknown'),dict(s,rest={i:v for i,v in s['rest'].items() if i!='Lfore'}),dict(s,fixture=False)):
                    out=check(bad);self.assertTrue(all(x['rule']=='SHEET-01' and x['verdict']=='FAIL' for x in out),out)
    def test_source_exact_bytes(self):
        for k in (0,1):
            a,_=self.pose(k)
            with tempfile.TemporaryDirectory() as tmp:
                r=Path(tmp);src=r/'source.json';dst=r/'derived.json'
                src.write_text(json.dumps(dict(subject=a,action='shelves a book' if not k else 'sorts pears',ordinal=k)))
                def derive(folder):
                    p=Path(folder)/'derived.json';s=json.loads(src.read_text());p.write_bytes(json.dumps(s,sort_keys=True).encode());return p
                original=derive(r).read_bytes()
                c=G.Ctx(r,a,dst,rerun=derive)
                self.assertEqual(G.g_source(c)[0]['verdict'],'PASS')
                dst.write_bytes(original+b' ');self.assertEqual(G.g_source(c)[0]['verdict'],'FAIL')
                dst.write_bytes(original);c.rerun=None;self.assertEqual(G.g_source(c)[0]['verdict'],'NEEDS REVIEW')
                c.rerun=lambda t:Path(t)/'missing';self.assertEqual(G.g_source(c)[0]['verdict'],'FAIL')

if __name__=='__main__':unittest.main(verbosity=2)
