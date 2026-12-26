"""GREY PREVIEW of baked movement data: every shot from five views at once, joined into one film at 24 frames a second.
grey_preview.py BAKE.json PLAN.py OUT_DIR  ->  OUT_DIR/grey.mp4 and one clip per shot. A diagnostic to look at, never the film."""
import sys,json,subprocess,importlib.util; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H),str(H.parent/'grey3d')]; import blocking
B=json.loads(Path(sys.argv[1]).read_text())['frames']; sp=importlib.util.spec_from_file_location('plan',sys.argv[2]); P=importlib.util.module_from_spec(sp); sp.loader.exec_module(P); O=Path(sys.argv[3]); O.mkdir(parents=True,exist_ok=True); L=[]
for s in P.SHOTS:
    held=[b for (a,h),(b,j) in zip(s.get('meet',[])[::2],s.get('meet',[])[1::2])]+s.get('falling',[]); R,SP,ns,who=blocking.check(B,s,held=held); blocking.views(B,s,SP,ns,who,O/s['id']); L.append(f"file '{s['id']}.mp4'")
(O/'list.txt').write_text('\n'.join(L)+'\n'); subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','list.txt','-c','copy','-fflags','+bitexact','-map_metadata','-1','grey.mp4'],cwd=O,check=True); print(len(L),'shots joined')
