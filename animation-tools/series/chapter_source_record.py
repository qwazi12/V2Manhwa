"""Registered chapter source package replay. No media generation or network.

A record pins exact selected local inputs and the frozen package. Every gate
invocation independently replays current and historical signed source grants
and original byte reads. A sealed package alone is not current permission.
The private source roster remains local and must be registered by the factory.
"""
import argparse,datetime,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from series import reader_bridge as RB
from studio import chapter_project_entry as CE,signer as SG
from motion import worker as W

FORMAT='chapter-source-record-1';SPEC='chapter-source-replay-spec-1';RULES='chapter-source-record-1'
KIND='chapter-source-record'
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def now():return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def pin(i,r):return dict(id=i,version=r['version'],fingerprint=r['fingerprint'],sha256=r['sha256'])
def validate_row(i,r):
    need(type(i) is str and i and type(r) is dict and set(r) in ({'version','fingerprint','sha256','path','kind','draft','draws','parents'},{'version','fingerprint','sha256','path','kind','draft','draws','parents','guard_parents'}),'invalid registered source row')
    need(type(r['version']) is int and r['version']>0 and W.ishex(r['sha256']) and W.ishex(r['fingerprint']) and type(r['draft']) is bool,'invalid source pin')
    need(type(r['path']) is str and type(r['kind']) is str and r['draws'] is None,'invalid selected source type')
class RegisteredFiles(RB.Files):
    """No file is opened unless exact actual registered path/hash is in roster."""
    def __init__(self,home,rows):
        super().__init__([home]);self.rows=rows;self.by_path={};self.used=set()
        for i,r in rows.items():
            validate_row(i,r)
            if r['kind']=='code':continue
            p=Path(r['path']);need(p.is_absolute() and p==p.resolve() and any(p.is_relative_to(x) for x in self.roots) and not any(x.is_symlink() for x in (p,*p.parents)),'selected source path outside local home')
            need(p not in self.by_path,'duplicate source path in registered roster')
            self.by_path[p]=(i,r)
    def read(self,ref,label):
        p=Path(ref['path']);need(p in self.by_path,'source file not independently registered')
        i,r=self.by_path[p];need(r['kind'] in ('data','panel','report') and ref['sha256']==r['sha256'],'source reference does not match exact registered kind/hash')
        h,raw=W.regular(str(p),'registered chapter source',capture=True)
        need(h==r['sha256'] and (ref.get('bytes') is None or (type(ref['bytes']) is int and ref['bytes']==len(raw))),'registered source bytes differ')
        need(p not in self.cache or self.cache[p]==h,'source changed during read')
        self.cache[p]=h;self.used.add(i);return raw
    def read_locator(self,path):
        p=Path(path);need(p in self.by_path,'catalog locator not independently registered')
        _,r=self.by_path[p]
        return self.read(dict(path=str(p),sha256=r['sha256']),'catalog source locator')
    def verify(self):
        for p,h in self.cache.items():need(W.regular(str(p),'registered chapter source')[0]==h,'source changed during replay')

def spec(source):return dict(format=SPEC,source=source)

def collect(source,home,*,trust,checked_at):
    """Entry-time local authoring helper. Capture actual reads only, no future
    locators or unrequested assets. Does not authorize a production record.
    """
    F=RB.Files([home]);package,status,_=CE.chapter(source,F,trust,checked_at)
    need(package is not None,'current chapter source not authorized')
    F.verify()
    return package,status,[dict(path=str(p),sha256=h) for p,h in sorted(F.cache.items())]

def derive(rows,spec_id,package_id,*,trust,checked_at):
    """Pure data replay against registered selected roles. The caller must be
    the actual runner snapshot or current manifest gate, not arbitrary PASS."""
    need(type(rows) is dict and spec_id!=package_id and spec_id in rows and package_id in rows,'missing distinct source roles')
    for i,r in rows.items():validate_row(i,r)
    a=rows[spec_id];b=rows[package_id]
    need(a['kind']==b['kind']=='data' and not a['draft'] and not b['draft'],'source specification/package require exact given data roles')
    home=Path(a['path']).parent.resolve();F=RegisteredFiles(home,rows)
    S=RB.parse(F.read(dict(path=a['path'],sha256=a['sha256']),'chapter replay spec'),'chapter replay spec')
    need(type(S) is dict and set(S)=={'format','source'} and S['format']==SPEC,'wrong source replay spec')
    package=RB.parse(F.read(dict(path=b['path'],sha256=b['sha256']),'frozen chapter package'),'frozen chapter package')
    result,status,_=CE.chapter(S['source'],F,trust,checked_at)
    need(result is not None and status['status']=='AUTHORIZED_LOCAL_SOURCE','current/historical original source permission or bytes unavailable')
    need(result==package,'frozen chapter package differs from current independent source replay')
    # Exact complete selected input closure; extras cannot be unaccounted
    # sources or future chapters. Code parents are checked by runner itself.
    expected={i for i,r in rows.items() if r['kind']!='code'}
    need(expected==F.used,'selected raw source roster is incomplete or contains unused inputs')
    F.verify()
    q=package['request'];ctx=q['chapter_context']
    out=dict(format=FORMAT,version=RULES,authority='LIVE_SOURCE_REPLAY_ONLY_NO_SEMANTIC_VISUAL_OR_RELEASE_AUTHORITY',
             source_spec=pin(spec_id,a),package=pin(package_id,b),inputs=[pin(i,rows[i]) for i in sorted(F.used-{spec_id,package_id})],
             series_id=status['series_id'],chapter=status['chapter'],as_of=S['source']['at'],catalog_sha256=status['catalog_sha256'],as_of_sha256=status['as_of_sha256'],
             manifest_sha256=status['manifest_sha256'],request_sha256=q['request_sha256'],context_sha256=ctx['context_sha256'],
             authorized_items=status['authorized_items'],unresolved_count=len(ctx['unresolved']),status='HOLD' if ctx['unresolved'] else 'SOURCE_REPLAY_MATCH')
    return out

def from_manifest(c,record):
    # Reload actual current manifest; selected refs exact.  Validate guard
    # metadata recursively without opening unexpected source paths first.
    from studio.manifest import Manifest,record_fingerprint,dependency_refs
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);seen=set();active=set()
    def walk(i):
        need(i not in active,'manifest ancestry cycle')
        if i in seen:return
        a=m.d['artifacts'].get(i);need(a is not None and record_fingerprint(a)==a['fp'],'unregistered or changed lineage')
        active.add(i)
        for r in dependency_refs(a):
            child=m.d['artifacts'].get(r['id']);need(child is not None and (child['version'],child['fp'],child['sha256'])==(r['version'],r['fp'],r['sha256']),'stale source lineage')
            walk(r['id'])
        active.remove(i);seen.add(i)
    walk(c.id);a=m.d['artifacts'][c.id];need(a['kind']==KIND and m.file(c.id).resolve()==c.file.resolve() and W.regular(str(c.file.resolve()),'source replay record')[0]==a['sha256'],'wrong registered source replay record')
    rows={}
    for ref in a['parents']:
        i=ref['id'];v=m.d['artifacts'][i];p=m.file(i)
        need(not any(x.is_symlink() for x in (p,*p.parents)),'registered source path is symbolic')
        rows[i]=dict(version=v['version'],fingerprint=v['fp'],sha256=v['sha256'],path=str(p.resolve()),kind=v['kind'],draft=v['draft'],draws=v.get('draws'),parents=v['parents'],**({'guard_parents':v['guard_parents']} if v.get('guard_parents') else {}))
    return m,rows

def gate(c):
    def finding(v,why):
        a=c.m.d['artifacts'][c.id]
        return [dict(rule='CSR-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='exact selected current original source inventory, signed authority and frozen package replay',evidence=dict(kind='measured',source='independent current local source replay and owner permission',checker='series/chapter_source_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        m,rows=from_manifest(c,None)
        d=RB.parse(c.file.read_bytes(),'source record')
        wanted=derive(rows,d['source_spec']['id'],d['package']['id'],trust=m.trust,checked_at=now())
        need(d==wanted,'record differs from live source replay')
        _,after=from_manifest(c,d);need(rows==after,'selected source lineage changed during replay')
        need(wanted['status']=='SOURCE_REPLAY_MATCH','source context has unresolved obligations')
        return finding('PASS','current and historical exact registered source permission, inventory and package replay matched; no semantic or visual judgment')
    except (Exception,SystemExit):
        return finding('FAIL','current original source/permission replay refused, stale, incomplete or unresolved')

def worker(inputs,spec_id,package_id,output):
    # Snapshot bytes from actual runner. Validate lazy selected source reads
    # instead of eagerly opening arbitrary supplied paths.
    p=Path(inputs).resolve();h,raw=W.regular(str(p),'runner source snapshot',capture=True)
    rows=RB.parse(raw,'runner source snapshot')
    out=derive(rows,spec_id,package_id,trust=SG.PINNED,checked_at=now())
    need(W.regular(str(p),'runner source snapshot')[0]==h,'runner snapshot changed')
    W.atomic_output(Path(output),{'chapter-source-record.json':W.canon(out)+b'\n'})
    return out

REGISTRY=[dict(id='CSR-01',family='chapter-source-record',purpose='replay original registered chapter inputs and current/historical source grants against exact frozen package',applies_to=['studio'],inputs=[SPEC,'chapter-reader-package-1'],unit='item',tolerance='exact bytes and signed scope',tolerance_source='current local original source grants',department='intake',severity='blocking',checker='series/chapter_source_record.py:gate',controls=['f_chapter_source_record:test_registered_gate_and_live_replay'],faults=['f_chapter_source_record:test_raw_changed_refused','f_chapter_source_record:test_missing_or_extra_refused','f_chapter_source_record:test_permission_revoked_refused'])]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--spec',required=True);p.add_argument('--package',required=True);p.add_argument('--output',required=True)
    a=p.parse_args()
    try:worker(a.inputs,a.spec,a.package,a.output);return 0
    except (Exception,SystemExit):print('REFUSED: current registered chapter source replay failed',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
