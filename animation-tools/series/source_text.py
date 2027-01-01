"""One pure exact source/package text reader, without runner imports."""
from motion import worker as W
from plan import readings as RD
def need(x,msg):
    if not x:raise ValueError(msg)
def source_text(raw,mode):
    if mode=='typed-text':return raw.decode('utf-8'),None
    need(mode=='chapter-package','unknown source format')
    doc=W.exact_json(raw,'chapter reader package');need(doc.get('format')=='chapter-reader-package-1','expected independently built chapter package')
    q=doc['request'];RD.chapter_contract(q,q['text']);need(doc.get('request_sha256')==q['request_sha256'] and doc.get('source_sha256')==q['source_sha256'],'chapter package source/request seal differs')
    return q['text'],q
