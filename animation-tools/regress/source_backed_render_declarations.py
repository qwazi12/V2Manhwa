"""Source-backed final metadata lookup: no actual clip, codec or observer.

Exercise the four actual worker helpers (and native video gate stopping at
private source read), with two distinct source-only project declarations.
"""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import run as _bootstrap_runner
from film import visual_video as V,ordinary_prop_visual_video as PV
from render import observed_render as O,native_render_assets as NA,ordinary_prop_scene_bridge as B
from studio import role_output as RO,run as RUN
from finish import production_cels as PC
from manifest import Manifest

class Tests(unittest.TestCase):
    def test_two_source_declarations(self):
        for label,rate in [('story-guard-corridor',24),('story-clerk-platform',60)]:
            with tempfile.TemporaryDirectory() as t:
                root=Path(t).resolve();story=root/'source.txt';story.write_text(label)
                # These are text metadata fixture bytes, NOT video or images.
                f=root/'clip-metadata.json';f.write_text('{}');candidate=root/'candidate-metadata.json';candidate.write_text('{}')
                m=Manifest(root/'manifest.json',project=label);m.register('candidate','bloodshot-render-candidate',candidate.name);m.register('clip','video',f.name,parents=['candidate'])
                o=dict(id='clip',kind='video',path=f'visual-{rate}.mov',fps=rate)
                po=dict(id='prop-clip',kind=PV.MODE,path=f'prop-visual-{rate}.mov',fps=rate)
                project=dict(name=label,stages=[dict(id='source',department='intake',kind='data',files=[str(story)]),
                  dict(id='visual',department='render',run=['{py}','film/visual_video.py',V.MODE],inputs=['candidate','motion','shots'],makes=[o]),
                  dict(id='prop-visual',department='render',run=['{py}',PV.WORKER,PV.MODE],inputs=['prop-candidate','motion','shots','amodal'],makes=[po])])
                c=SimpleNamespace(project=project,id='clip',m=m,file=f)
                # Positive metadata path before any real pixel/codec scope.
                self.assertEqual(V.output_declaration(c),o)
                rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()};videos=O.clip_declarations(c,m,rec,['clip'],'candidate')
                self.assertEqual(videos,{str(rate):dict(path=f.name,sha256=rec['clip'][1]['sha256'])})
                NA.verified_video_declarations(project,root,rec,m.d['artifacts'],['clip'],[(str(rate),f.name,rec['clip'][1]['sha256'])])
                self.assertEqual(B.prop_clip_declaration(project,'prop-clip'),po)
                self.assertEqual(RUN.coordinator_mode(project['stages'][1]),V.MODE)
                self.assertEqual(RUN.coordinator_mode(project['stages'][2]),PV.MODE)
                # Gate reaches the authorization/closure boundary rather than
                # KeyError('makes'); no source media access or codec invoked.
                with patch.object(V.MA,'active'),patch.object(PC,'exact',side_effect=PC.Hold('fixture stop before private media')) as called,patch.object(V,'active_tools',side_effect=AssertionError('no codec')):
                    rows=V.gate(c);self.assertEqual(rows[0]['verdict'],'NEEDS REVIEW');called.assert_called_once()
                with self.assertRaises(ValueError):O.clip_declarations(c,m,rec,['clip','clip'],'candidate')
                with self.assertRaises(ValueError):O.clip_declarations(c,m,rec,['clip'],'other-candidate')
                with self.assertRaises(ValueError):NA.verified_video_declarations(project,root,rec,m.d['artifacts'],['clip'],[('48',f.name,rec['clip'][1]['sha256'])])
                with self.assertRaises(ValueError):NA.verified_video_declarations(project,root,rec,m.d['artifacts'],['clip'],[(str(rate),f.name,'e'*64)])
                for edit in ('duplicate','foreign-kind','malformed-stage','source-with-makes','source-with-run','invalid-rate'):
                    p=copy.deepcopy(project);a=p['stages'][1]['makes'][0]
                    if edit=='duplicate':p['stages'][2]['makes'][0]['id']='clip'
                    elif edit=='foreign-kind':a['kind']='data'
                    elif edit=='malformed-stage':p['stages'].append(dict(id='broken',run=['{py}','dummy.py']))
                    elif edit=='source-with-makes':p['stages'][0]['makes']=[a]
                    elif edit=='source-with-run':p['stages'][0]['run']=['{py}','dummy.py']
                    else:a['fps']=str(rate)
                    c.project=p
                    with self.assertRaises(ValueError,msg=edit):V.output_declaration(c)
                    with self.assertRaises(ValueError,msg=edit):O.clip_declarations(c,m,rec,['clip'],'candidate')
                    with self.assertRaises(ValueError,msg=edit):NA.verified_video_declarations(p,root,rec,m.d['artifacts'],['clip'],[(str(rate),f.name,rec['clip'][1]['sha256'])])
                bad=copy.deepcopy(project);bad['stages'][1]['makes'][0]['id']='prop-clip'
                with self.assertRaises(ValueError):B.prop_clip_declaration(bad,'prop-clip')
                bad=copy.deepcopy(project);bad['stages'][2]['makes'][0]['kind']='video'
                with self.assertRaises(ValueError):B.prop_clip_declaration(bad,'prop-clip')
                print(label,rate,'four exact metadata declaration paths',flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
