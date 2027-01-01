"""Helpers for disposable metadata fixtures. Not a suite."""
import json
import os


def write_text(path, raw):
    """Only canonical UTF-8 text belongs in the signed reader records."""
    path.write_text(raw.decode("utf-8"), encoding="utf-8", newline="")
    if path.read_bytes() != raw:
        raise ValueError("Canonical fixture text changed on disk")


def pin(i,k,h='a'*64):return dict(id=i,kind=k,version=1,fp='b'*64,sha256=h)

T='2026-12-31T00:00:00Z'
def attach_accountability(p,m,people):
    # Raw source/reader/register/review artifacts have already been registered
    # by the actual first ordinary runner. Create only disposable test signatures
    # using separate reader keys and exact live artifact identity, then register
    # the new source root before the fixture owner signs complete source scope.
    from motion import worker as W
    from plan import readings as RD
    from studio import reader_attestation as RA
    P=json.loads(p.read_bytes());st=next(s for s in P['stages'] if s['id']=='reading-normalization');source=next(s for s in P['stages'] if s['id']=='source-normalization')['inputs'][0];by={}
    for i in st['inputs']:
        if m.d['artifacts'].get(i,{}).get('kind')!='data' or i==source:continue
        doc=W.exact_json(m.file(i).read_bytes(),'fixture actual registered source');by.setdefault(doc['format'],[]).append(i)
    d=RA.create(m,source,by[RD.REGISTER][0],by[RD.FORMAT],by['reading-review-1'][0],[people['reader-a'],people['reader-b']],people['reviewer']);path=p.parent/'reader-accountability.json';raw=W.canon(d);write_text(path, raw)
    i='src:'+path.name;m.register(i,'data',os.path.relpath(path,m.root),draft=False,note='disposable independently signed reader accountability source');sid='reader-accountability';P['stages'].insert(P['stages'].index(st),dict(id=sid,department='intake',kind='data',files=[str(path)],assets={str(path):{'sha256':W.sha(raw),'is':'disposable signed independent reader accountability'}}))
    for s in P['stages']:
        if s.get('run',[])[-1:] in (['normalize-reading'],['compile-plan']):s['needs'].append(sid);s['inputs'].append(i)
    write_text(p, W.canon(P));return d
