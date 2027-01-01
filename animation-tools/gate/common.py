import hashlib
from pathlib import Path
def o(**p): return dict(type='object',properties=p,required=list(p),additionalProperties=False)
def a(i): return dict(type='array',items=i)
def e(*v): return dict(type='string',enum=list(v))
S={'type':'string'}; N={'type':'number'}; I={'type':'integer'}; T={'type':'boolean'}; BOX=dict(type='array',items=N,minItems=4,maxItems=4)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
LEGACY_PROVIDER_BLOCK = 'legacy provider route disabled; use registered studio execution with current source, owner, budget and independent verifier authority'
def ask(work,name,schema,prompt,images=(),effort='high',draw=False,timeout=1500):
    """Retired direct provider route; never creates files or invokes a process."""
    raise RuntimeError(LEGACY_PROVIDER_BLOCK)
