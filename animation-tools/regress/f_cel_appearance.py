"""Data-only native appearance work source and review contracts. No media."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import cel_appearance as AP,cel_on_record as CEL,production_cels as PC,cel_visual_review as CVR
from assets import design_adoption as DA,pack as PK
from plan import story,planner
from character import skeleton as SK,fixture as FX
from f_component_jobs import data
from regress.cel_visual_review import job as sample_job,art as sample_art,meas
H='1'*64

def art(name):return dict(file=name+'.png',sha256=CEL.digest(name),size=[16,16],sources=[dict(id='design:'+name,sha256=CEL.digest('source-'+name))],reason='Independently sourced design reference.')
def mat(name,rgb):return dict(palette_key=name,rgb_by_light=dict(neutral=list(rgb),shade=[max(0,x-10) for x in rgb]))
def populate(pack,rig,identity,actor,part,hair):
    state='state-'+actor;identity=copy.deepcopy(identity);identity[actor]['state']=state
    names=['head','shawl','hair',PK.palette_name(part)]
    mats={n:mat(n,[20+i*10,30+i*10,40+i*10]) for i,n in enumerate(dict.fromkeys(names))}
    costume=[dict(name='shawl',side='C',anchor='neck',joins=['neck','torso'],material='shawl',art=art(actor+'-shawl'))]
    h=dict(status='present' if hair else 'absent',anchor='head',material='hair' if hair else None,art=art(actor+'-hair') if hair else None,sources=[dict(id='design:hair-'+actor,sha256=H)],reason='Independent signed source description.')
    pack.update(active_state=state,states=[dict(id=state,costume=costume,hair=h)],materials=mats,body=[dict(actor=pack['actor'],part=part,side=PK.side_of(part),socket=rig['parts'][part]['frame'],geometry=rig['parts'][part],material=PK.palette_name(part),art=art(actor+'-'+part))]);return pack,identity

def source(text,body='tall',hair=True,part='head'):
    P=planner.make(story.text_source(text,'typed story'),delivery_rates=(24,48,60));a=P['characters'][0]['id'];S,_,*_=data();ent='original:story:'+a;stable=DA.stable_actor(ent)
    S.update(character=stable,fixture=False,height=FX.BODIES[body]['height'],offsets=FX.offsets(FX.BODIES[body]),widths=FX.widths(FX.BODIES[body]))
    K=SK.build(S,H,1);pack=dict(actor=stable,skeleton={'sha256':H});identity={a:dict(asset_actor=stable,canonical_entity=ent)};pack,identity=populate(pack,K,identity,a,part,hair);pin=dict(id='pack:'+stable,kind='asset-pack',version=1,fp=H,sha256=CEL.digest(pack));return a,identity,pack,pin,K

class Tests(unittest.TestCase):
    def inputs(self):
        return [source('In a station, a clerk waits.','tall',True),source('In a room, a nurse waits.','small',False)]
    def test_two_source_actors_current_appearance(self):
        A,B=self.inputs();out=[]
        for a,r,p,pin,k in (A,B):
            q=AP.actor_packet(a,r,p,pin,k);z=AP.part_packet(q,p,k,p['body'][0]);out.append(z)
            self.assertEqual(z['state'],r[a]['state']);self.assertEqual(z['costume'][0]['anchor'],'neck');self.assertEqual(z['costume'][0]['art'],p['states'][0]['costume'][0]['art']);self.assertEqual(z['part']['geometry'],k['parts']['head']);self.assertFalse('art_approved' in z)
        self.assertEqual([x['hair']['status'] for x in out],['present','absent']);self.assertNotEqual(out[0]['pack'],out[1]['pack']);self.assertNotEqual(out[0]['part']['geometry'],out[1]['part']['geometry'])
    def test_foreign_missing_state_side_palette(self):
        a,r,p,pin,k=self.inputs()[0]
        for mutate in (lambda q:q.pop('states'),lambda q:q['states'][0].update(id='foreign'),lambda q:q['states'][0]['costume'][0].update(anchor='Rwrist',side='L'),lambda q:q['states'][0]['costume'][0].update(joins=['alien']),lambda q:q['materials'].pop('shawl'),lambda q:q['states'][0]['hair'].update(art=None),lambda q:q['states'][0]['hair'].update(status='absent')):
            q=copy.deepcopy(p);mutate(q)
            with self.assertRaises(PC.Hold):AP.actor_packet(a,r,q,pin,k)
        b=copy.deepcopy(p['body'][0]);b['geometry']['frame']='foreign'
        with self.assertRaises(PC.Hold):AP.part_packet(AP.actor_packet(a,r,p,pin,k),p,k,b)
        b,r2,p2,pin2,k2=self.inputs()[1]
        with self.assertRaises(PC.Hold):AP.actor_packet(a,r,p2,pin2,k2)
    def test_review_scope_changes_with_art_and_pose(self):
        a,r,p,pin,k=self.inputs()[0];q=AP.part_packet(AP.actor_packet(a,r,p,pin,k),p,k,p['body'][0]);j=sample_job('head','C');j.update(actor=a,design=pin,part_art=p['body'][0]['art'],material='head',source_appearance=q)
        old=CVR.unit_scope(j,sample_art(j),meas());self.assertIn('active-hair-presence-and-source-attachment',{x['check'] for x in old});self.assertIn('active-costume-and-source-palette-fidelity',{x['check'] for x in old})
        j2=copy.deepcopy(j);j2['source_appearance']['costume'][0]['art']['sha256']='4'*64
        new=CVR.unit_scope(j2,sample_art(j2),meas());self.assertTrue({x['scope_sha256'] for x in old}.isdisjoint({x['scope_sha256'] for x in new}))
        j2['source_appearance']['actor']='foreign'
        with self.assertRaisesRegex(ValueError,'foreign native appearance'):CVR.unit_scope(j2,sample_art(j2),meas())
    def test_production_exact_job_checksum_binds_appearance(self):
        from regress import production_cels as T
        n,i,g,*_=T.data();a,r,p,pin,k=self.inputs()[0];j=n['jobs'][0];j['source_appearance']=AP.part_packet(AP.actor_packet(a,r,p,pin,k),p,k,p['body'][0]);j['id']=PC.digest({k:v for k,v in j.items() if k not in ('id','uses')});self.assertEqual(PC.numeric_view(PC.recipe(n,i,g)),n)
        j['source_appearance']['hair']['status']='absent'
        with self.assertRaisesRegex(ValueError,'numeric job ID invalid'):PC.recipe(n,i,g)
if __name__=='__main__':unittest.main()
