"""Exact source-bound lighting and C3 palette numeric metadata only; no media."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from render import actor_material_palette as P,native_render_acquisition as N,raster_provenance as RP
from gates import rendered as RD
from world import environment_art_jobs as EJ
def observer_fixture():
    region=dict(id='anonymous-1',part='hand',side='L',material='unknown',runs=[[0,8]],landmarks={'wrist':dict(state='visible',pixel=[0,0]),'finger':dict(state='visible',pixel=[1,0])},samples=[dict(pixel=[0,0],rgb=[1,2,3])])
    ans=dict(format=N.ANSWER,canvas=[8,8],regions=[region],unknown=[],relations=[])
    g=dict(part='hand',side='L',state='visible',runs=[[0,8]],unknown=None,colours=[[3,2,1]],joints={'wrist':[0,0],'finger':[1,0]})
    return ans,{'actor-one:L:hand':g}
class Tests(unittest.TestCase):
    def controls(self,actor,light,correct,wrong):
        ids={'q':'renderrequest','m':'motion','c':'camera','p':'picture-plan','pack':'asset-pack','bg':'background-observation','work':EJ.KIND}
        A={k:dict(id=k,kind=v,version=1,fp='a'*64,sha256=f'{j+1:064x}',draft=False,parents=[]) for j,(k,v) in enumerate(ids.items())};A['q']['guard_parents']=[dict(id='bg')];A['bg']['parents']=[dict(id='work')];rec={k:(Path(k),v) for k,v in A.items()};pin=lambda k:RP.pin(A[k])
        q={'inputs':{'movement':{'id':'m'},'camera':{'id':'c'},'layerplan':{'id':'p'},'designs':[{'id':'pack'}]}}
        bg={'format':'native-background-observation-2','authority':'EXACT_BACKGROUND_SOURCE_ART_PIXELS_ONLY_NOT_FINAL_COMPOSITE','inputs':{EJ.KIND:pin('work')}}
        work={'format':EJ.FORMAT,'version':EJ.RULES,'inputs':{k:pin(j) for k,j in [('motion','m'),('camera','c'),('picture-plan','p')]},'jobs':[dict(id='scene-job',scope={'role':'background','state':{'lighting':light}},uses=[dict(rate=str(r),frame=0,i=0,shot='s') for r in (24,48,60)])]}
        ap=dict(actor=actor,pack=pin('pack'),part=dict(id='Lhand',side='L',material={'palette_key':'hand','rgb_by_light':{'neutral':wrong,light:correct}}),costume=[],hair={'status':'absent'})
        scope={(str(r),0):dict(i=0,shot='s',logical={actor+'.Lhand':dict(actor=actor,part='Lhand',kind='part',state='visible',source_appearance=ap)}) for r in (24,48,60)}
        M={'skeletons':{actor:{'character':actor}}};docs={'bg':bg,'work':work}
        return q,M,scope,rec,docs,ap
    def test_actual_material_light_scope_two_contexts(self):
        for actor,light,correct,wrong in [('station-clerk','dusk',[10,30,100],[240,160,20]),('harbor-worker','studio',[200,80,10],[20,200,200])]:
            q,M,sc,rec,docs,ap=self.controls(actor,light,correct,wrong);lid=actor+'.Lhand'
            with patch.object(RP,'jd',side_effect=lambda r,i:docs[i]):P.bind(q,M,sc,rec,'q')
            for rate in (24,48,60):
                palette=sc[str(rate),0]['actor_palette'][lid];self.assertEqual(palette['colours'],[correct[::-1]])
                ans,geo=observer_fixture();g=next(iter(geo.values()));g['colours']=[wrong[::-1]];a=ans['regions'][0];a['material']='hand';a['samples'][0]['rgb']=wrong
                # Legacy LP palette could be chosen to match wrong observed
                # lighting, and material unknown was not checked. Exact
                # current C3 named palette now overrides that input.
                self.assertEqual(N.associate(ans,{lid:g},N.CAPS)['unknown'],[])
                g['actor_palette']=palette;self.assertIn('actor-material-palette-mismatch:'+lid,N.associate(ans,{lid:g},N.CAPS)['unknown'])
                a['samples'][0]['rgb']=correct;self.assertEqual(N.associate(ans,{lid:g},N.CAPS)['unknown'],[])
                a['material']='unknown';self.assertIn('actor-material-light:'+lid,N.associate(ans,{lid:g},N.CAPS)['unknown'])
                fake=NS(native_layers=sc,P=NS(actor={lid:actor},colours=lambda *_:[wrong[::-1]]));self.assertEqual(RD.Judge.colours(fake,NS(r=str(rate),n=0,i=0),lid),[correct[::-1]])
            # No approved current lighting variant means no neutral fallback.
            del ap['part']['material']['rgb_by_light'][light]
            with patch.object(RP,'jd',side_effect=lambda r,i:docs[i]):P.bind(q,M,sc,rec,'q')
            self.assertIsNone(sc['24',0]['actor_palette'][lid]['colours']);self.assertEqual(sc['24',0]['actor_palette'][lid]['unknown'],['hand'])
            docs['work']['inputs']['camera']['sha256']='0'*64
            with patch.object(RP,'jd',side_effect=lambda r,i:docs[i]):
                with self.assertRaisesRegex(ValueError,'foreign source palette'):P.bind(q,M,sc,rec,'q')
    def test_overlapping_current_actor_identity_two_lighting_states(self):
        for actor,other,light,body,cloth,distinct in [('station-clerk','teacher','dusk',[150,100,90],[155,100,90],[20,220,220]),('harbor-worker','sailor','studio',[45,80,190],[48,80,190],[230,200,10])]:
            a,g=observer_fixture();r=a['regions'][0];r['runs']=[[0,10]];r['samples'][0]['rgb']=cloth;r['material']='glove';g=next(iter(g.values()));g['runs']=[[0,10]];g['colours']=[cloth[::-1]]
            def appearance(who,body_rgb,cloth_rgb,*,missing=False):
                return dict(actor=who,part=dict(id='Lhand',side='L',material={'palette_key':'hand','rgb_by_light':{'neutral':body,**({} if missing else {light:body_rgb})}}),costume=[dict(name='glove',side='L',joins=['hand'],material={'palette_key':'glove','rgb_by_light':{'neutral':cloth,**({} if missing else {light:cloth_rgb})}})],hair={'status':'absent'})
            # Source A 100% and overlapping B 80% share the same observed
            # source material palette and both projected hand landmarks. The
            # old 15%-difference winner could pass the wrong visible actor.
            one=actor+'.Lhand';two=other+'.Lhand';g['actor_palette']=P.source(appearance(actor,body,cloth),'Lhand',light);b=copy.deepcopy(g);b.update(state='occluded',runs=[[0,8]],actor_palette=P.source(appearance(other,body,cloth),'Lhand',light));geo={one:g,two:b}
            d=N.associate(a,geo,N.CAPS);self.assertFalse(d['associated']);self.assertIn('ambiguous-actor-material-identity:'+one+':'+two,d['unknown'])
            # A different approved palette for this exact lighting/state
            # (not neutral or an invented correction) excludes B by colour.
            b['actor_palette']=P.source(appearance(other,distinct,distinct),'Lhand',light);self.assertEqual(N.associate(a,geo,N.CAPS)['unknown'],[])
            # Missing B's actual named palette cannot exclude the rival.
            b['actor_palette']=P.source(appearance(other,distinct,distinct,missing=True),'Lhand',light);self.assertTrue(any('ambiguous-actor-material-identity' in x for x in N.associate(a,geo,N.CAPS)['unknown']))
            # Real independent landmark separation resolves the rival even
            # where the current colour reference coincides.
            b['actor_palette']=P.source(appearance(other,body,cloth),'Lhand',light);b['joints']={'wrist':[5,5],'finger':[6,5]};self.assertEqual(N.associate(a,geo,N.CAPS)['unknown'],[])
            # Below the ordinary association geometry threshold, near-colour
            # another actor isn't enough to create a new false hold.
            b['joints']=copy.deepcopy(g['joints']);b['runs']=[[0,3]];self.assertEqual(N.associate(a,geo,N.CAPS)['unknown'],[])
    def test_shared_approved_material_roles_not_false_hold(self):
        # Actual C3 component-workorder contract supports hair using head
        # material and separately sourced L/R costume pieces sharing one
        # material name. No art generated; these are public synthetic source
        # fixture metadata and actual deterministic recipe validation.
        from f_component_jobs import data,C
        from assets import pack as PK
        S,K,D,O,A,I,pins,refs=data();I['hair']=dict(status='present',material='head',source_fact='hair');A['facts'][0]['value']=dict(status='present',material='head')
        jobs=C.recipe(S,K,D,O,A,I,pins,refs);self.assertEqual(sum(j['role'].startswith('component-hair:') for j in jobs['jobs']),4)
        m=PK.material('head',S);ap=dict(part=dict(id='head',side='C',material=m),costume=[],hair=dict(status='present',material=copy.deepcopy(m)))
        got=P.source(ap,'head','neutral');self.assertEqual(got['materials'],{'head':m['rgb_by_light']['neutral']});self.assertEqual(len(got['colours']),1)
        ap['hair']['material']['rgb_by_light']['dusk']=[1,2,3]
        with self.assertRaisesRegex(ValueError,'conflicting'):P.source(ap,'head','neutral')
        S,K,D,O,A,I,pins,refs=data();S['costume']=[dict(name='lapel',side=s,anchor='neck',joins=['torso']) for s in 'LR'];S['palette']['neutral']['lapel']=[40,50,60]
        jobs=C.recipe(S,K,D,O,A,I,pins,refs);self.assertEqual(sum(j['role'].startswith('component-costume:lapel:') for j in jobs['jobs']),8)
        c=PK.material('lapel',S);ap=dict(part=dict(id='torso',side='C',material=PK.material('torso',S)),costume=[dict(**x,material=copy.deepcopy(c)) for x in S['costume']],hair=dict(status='absent'))
        got=P.source(ap,'torso','neutral');self.assertEqual(set(got['materials']),{'torso','lapel'});self.assertEqual(got['materials']['lapel'],[40,50,60])
        ap['costume'][1]['material']['palette_key']='LAPEL'
        with self.assertRaisesRegex(ValueError,'conflicting'):P.source(ap,'torso','neutral')
if __name__=='__main__':unittest.main(verbosity=2)
