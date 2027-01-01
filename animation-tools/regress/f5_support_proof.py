"""Original synthetic aquatic/vehicle/dry semantic route controls, no media."""
import copy,json,sys,tempfile,subprocess,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from plan import planner as P,story,schema as X,approach
BAD=[
('A swimmer waits in a lake. The swimmer takes a ball.','aquatic'),
('On a train, a passenger takes a bag.','vehicle'),
('A child drops a ball into a pond. Another child takes the ball.','aquatic'),
('A worker takes a box.','distinct approach'),
('In a kitchen, a cook takes a cup.','distinct approach'),
('On a ship, a sailor walks toward a box. The sailor takes the box.','vehicle')]
GOOD='In a shop, a worker walks toward a box. The worker takes the box.'
class Tests(unittest.TestCase):
    def test_no_new_walk_for_unknown_water_or_vehicle(self):
        for text,why in BAD:
            with self.subTest(text=text):
                p=P.make(story.text_source(text),delivery_rates=(24,48,60))
                self.assertEqual(p['status'],'BLOCKED')
                self.assertFalse([a for a in p['actions'] if a['verb']=='walk' and a['role']!='told'])
                self.assertTrue(any('Connecting approach held' in row['why'] and why in row['why'] for row in p['unresolved']),p['unresolved'])
                self.assertTrue([a for a in p['actions'] if a['role']=='told' and a['verb']=='take'])
                self.assertFalse([a for a in p['actions'] if a['role']=='reaction'])
    def test_dry_told_approach_has_exact_source_and_target(self):
        p=P.make(story.text_source(GOOD),delivery_rates=(24,48,60))
        a=[a for a in p['actions'] if a['verb']=='walk']
        self.assertEqual(len(a),2);self.assertEqual(a[0]['role'],'told');self.assertEqual(a[1]['role'],'connecting')
        self.assertEqual(a[0]['target'],a[1]['target']);self.assertIn(a[0]['id'],a[1]['prov']['why']);self.assertIn(a[0]['id'],a[1]['prov']['from']);self.assertIn('shop',a[1]['prov']['from'])
        self.assertIn('metric route and reach remain unproven',a[1]['prov']['why'])
        self.assertFalse(p['unresolved']);self.assertFalse([f for f in X.check(p) if f['verdict']=='FAIL'])
        # Distinct source actions only; changing target is not a route proof.
        s=story.text_source(GOOD.replace('takes the box','takes a cup'));q=P.make(s,delivery_rates=(24,48,60))
        self.assertEqual(q['status'],'BLOCKED');self.assertFalse([a for a in q['actions'] if a['role']=='connecting' and a['verb']=='walk'])
    def test_cli_blocked_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);src=d/'story.txt';out=d/'plan.json';src.write_text(BAD[0][0])
            for mode in ([],['--delivery-rates','24,48,60']):
                c=subprocess.run([sys.executable,str(R/'plan/planner.py')]+mode+['text',str(src),'natural',str(out)],capture_output=True)
                self.assertEqual(c.returncode,3,c.stdout[-2000:])
                self.assertEqual(json.loads(out.read_bytes())['status'],'BLOCKED')
if __name__=='__main__':unittest.main(verbosity=2)
