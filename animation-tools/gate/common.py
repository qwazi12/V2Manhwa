import json,subprocess,shutil,hashlib
from pathlib import Path
def o(**p): return dict(type='object',properties=p,required=list(p),additionalProperties=False)
def a(i): return dict(type='array',items=i)
def e(*v): return dict(type='string',enum=list(v))
S={'type':'string'}; N={'type':'number'}; I={'type':'integer'}; T={'type':'boolean'}; BOX=dict(type='array',items=N,minItems=4,maxItems=4)
CX=shutil.which('codex') or '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ask(work,name,schema,prompt,images=(),effort='high',draw=False,timeout=1500):
    """One Codex call. Raises on any failure, so a broken check can never count as a pass."""
    work=Path(work).resolve(); work.mkdir(parents=True,exist_ok=True); r=work/f'{name}.reply.json'; r.unlink(missing_ok=True)
    c=[CX,'exec','-C',str(work),'--skip-git-repo-check','-s','workspace-write' if draw else 'read-only','-o',str(r),'-c',f'model_reasoning_effort="{effort}"','-c','approval_policy="never"','-c','web_search="disabled"']
    if schema: (work/f'{name}.schema.json').write_text(json.dumps(schema)); c+=['--output-schema',str(work/f'{name}.schema.json')]
    c+=['--enable' if draw else '--disable','image_generation']
    for x in ('browser_use','browser_use_external','computer_use','in_app_browser','apps','plugins'): c+=['--disable',x]
    for f in images: c+=['-i',str(Path(f).resolve())]
    p=subprocess.run(c+['-'],input=prompt,text=True,capture_output=True,timeout=timeout); (work/f'{name}.log').write_text(p.stdout[-5000:]+p.stderr[-5000:])
    if p.returncode or not r.exists(): raise RuntimeError(f'{name}: no answer, see {name}.log')
    return json.loads(r.read_text()) if schema else r.read_text()
