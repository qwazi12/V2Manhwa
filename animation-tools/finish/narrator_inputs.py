"""Exact original supplied narrator role selection; metadata only.

The original PCM is a typed narration-source-audio root, never generic
data, an SFX source, a generated worker stem or a guard-only substitute.
This does not independently approve speech, timing, rights or a mix.
"""
KEYS=('text','audio','words','scope','plan')
KINDS={k:'narration-source-audio' if k=='audio' else 'data' for k in KEYS}

def select(q,parents,records,selected,*,need):
    need(type(q) is dict and set(q)=={'format',*KEYS} and q['format']=='narration-set-1','wrong exact narration set format')
    P={r['id']:r for r in parents};need(len(P)==len(parents)==len(KEYS),'narrator must bind exact five archive sources')
    selected=set(selected);result={}
    for k in KEYS:
        hit=[i for i,r in P.items() if r['sha256']==q[k]]
        need(len(hit)==1 and hit[0] in selected and hit[0] in records,'missing/ambiguous direct narrator archive '+k)
        i=hit[0];a=records[i];ref=P[i]
        fp=a.get('fp',a.get('fingerprint'))
        need(a['kind']==KINDS[k] and not a.get('draft') and ref['fp']==fp and all(ref[z]==a[z] for z in ('sha256','version')),'foreign/stale narrator archive '+k)
        if k=='audio':need(not a.get('parents') and not a.get('guard_parents'),'narrator audio is not an original typed source root')
        result[k]=i
    need(set(result.values())==set(P),'aliased or extra narrator archive role')
    return result
