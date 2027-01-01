"""Bounded in-process memo of costly independent return-set measurements.

Never reads a persisted PASS or returns authority. Each consumer MUST have
already reread the actual selected/guard byte closure and independently pass
current source, machine witness and signed-human gates. The cache rechecks
those conditions itself for the exact returned set. It only saves duplicate
geometry/join decoding for immutable identical inputs within one runner; each
raster's actual decoded pixel equality remains independently checked.
"""
from collections import OrderedDict
from pathlib import Path
import copy
from finish import production_cels as PC,art_dispatch as AD
from studio import signer as SG
MAX_ENTRIES=4
_CACHE=OrderedDict()
def clear(m):
    path=str(Path(m.path).resolve())
    for k in list(_CACHE):
        if k[0]==path:_CACHE.pop(k,None)
def _memo(key,compute):
    if key in _CACHE:
        value=_CACHE.pop(key);_CACHE[key]=value;return copy.deepcopy(value)
    value=compute();_CACHE[key]=copy.deepcopy(value)
    while len(_CACHE)>MAX_ENTRIES:_CACHE.popitem(last=False)
    return value

def read(m,c,rec,return_id):
    """Actual live independent PC3 return measurement; no caller verifier."""
    from gateset import Ctx,witness_rows
    from policy import POLICY
    a=m.d['artifacts'][return_id];PC.need(a['kind']==PC.RETURN_KIND and not a.get('draft'),'production return kind required')
    # PC.approved traverses selected AND guarded ancestors with current source
    # authority, exact signed reviews and actual in-process machine witnesses.
    PC.approved(c,m,[return_id]);rv=POLICY['gates'][PC.RETURN_KIND]['visual-art'];rows=witness_rows(m,return_id,a['version'],a['fp'],'visual-art',rv)
    PC.wait(rows and all(x.get('verdict')!='FAIL' for x in rows) and not m.findings(return_id,'visual-art',rule_version=rv),'current independently reviewed return-set evidence unresolved')
    ids=sorted({return_id}|m._all_upstream(return_id));PC.need(all(i in rec and rec[i][1]==m.d['artifacts'][i] for i in ids),'exact current readback closure absent')
    closure=[dict(artifact=PC.pin(rec[i][1]),path=str(rec[i][0]),draft=bool(rec[i][1].get('draft'))) for i in ids]
    proof=AD.digest(dict(closure=closure,source=m.d['source'],trust=SG.stamp(m.trust),rule=rv,tool=m.verdict(return_id,'visual-art',rv)['tool'],evidence=rows,scope=m.d.get('scope_id')))
    k=(str(Path(m.path).resolve()),return_id,proof)
    def compute():
        value=PC.inspect_returns(Ctx(c.root,c.project,rec[return_id][0],m=m,id=return_id))
        PC.wait(value[1] and all(f['verdict']=='PASS' for f in value[1]),'independent production return joins unresolved')
        return value
    return _memo(k,compute)
