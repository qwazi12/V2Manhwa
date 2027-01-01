"""Read-only legacy recap bible crosswalk to independently authorized V2 catalog.

Legacy source tiers, research story_verified, URLs, cast names and asset status
are not V2 panel evidence. No network or legacy imports; no source text or
private paths in the output. Existing catalog/as_of remains the authority.
A match is a reusable reference, not new canon, an asset approval or a release.
"""
import hashlib,re,unicodedata
from series import catalog as C
from series import adapters as A
from series import reader_bridge as RB

FORMAT='legacy-catalog-crosswalk-1'
RULES='legacy-catalog-crosswalk-1'
class AdapterError(ValueError):pass
def need(ok,msg):
    if not ok:raise AdapterError(msg)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def sha(x):return C.sha_obj(x)
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKC',s).casefold() if c.isalnum())
def seq(x,label):
    need(type(x) is list,label+' must be a list');return x
def obj(x,label):
    need(type(x) is dict,label+' must be an object');return x
def string(x,label):
    need(type(x) is str and bool(x.strip()),label+' must be nonempty text');return x
def pin(raw,expected):
    need(type(raw) is bytes and len(raw)>0 and C.is_sha(expected) and digest(raw)==expected,'legacy source hash mismatch')
    try:return obj(RB.parse(raw,'legacy metadata'),'legacy metadata')
    except Exception:raise AdapterError('invalid legacy metadata JSON') from None

def inventory(b):
    """Exact field slots and values internal only. No legacy source URL fetched."""
    rows={};ambiguous=set();names={}
    def add(k,v,kind):
        need(k not in rows,'duplicate metadata slot');rows[k]=(v,kind)
    for i,a in enumerate(seq(b.get('characters',[]),'characters')):
        a=obj(a,'character');name=string(a.get('name'),'character name')
        aliases=seq(a.get('aliases',[]),'aliases')
        for n in [name]+aliases:
            n=norm(string(n,'alias'));need(n,'empty normalized alias');names.setdefault(n,set()).add(i)
        for k in ('name','aliases',*A.BIBLE_FIELDS):
            if k in a and a[k] not in (None,[],{},''):add(f'characters/{i}/{k}',a[k],'fact')
    for n,indices in names.items():
        if len(indices)>1:
            for i in indices:ambiguous.add(i)
    # The original importer preserves research fields but provides no chapter
    # boundary or exact panel spans; source records are advisory only.
    world=obj(b.get('world_setting',{}),'world_setting')
    for k,v in world.items():add('world_setting/'+string(k,'world field'),v,'fact')
    research=obj(b.get('research') or {},'research')
    sources=seq(research.get('sources') or [],'research sources')
    for i,s in enumerate(sources):
        obj(s,'research source');add(f'research/sources/{i}',s,'advisory')
    for i,cl in enumerate(seq(research.get('claims') or [],'research claims')):
        cl=obj(cl,'research claim');string(cl.get('text'),'claim text')
        refs=seq(cl.get('sources',[]),'claim source indices')
        need(all(type(x) is int and 0<=x<len(sources) for x in refs) and len(set(refs))==len(refs),'invalid research grounding source index')
        add(f'research/claims/{i}',cl,'advisory')
    for k in ('story_so_far','story_verified','disputes','world_unverified','factions','terms','rejected_characters'):
        if k in research and research[k] not in (None,[],{},''):add('research/'+k,research[k],'advisory')
    # Unknown extension fields are never silently classified as canon.
    for k,v in b.items():
        if k not in ('series_id','characters','world_setting','research') and v not in (None,[],{},''):add('metadata/'+k,v,'advisory')
    for k,v in research.items():
        if k not in ('sources','claims','story_so_far','story_verified','disputes','world_unverified','factions','terms','rejected_characters') and v not in (None,[],{},''):add('research/'+k,v,'advisory')
    for i,a in enumerate(b.get('characters',[])):
        for k,v in a.items():
            if k not in ('name','aliases',*A.BIBLE_FIELDS) and v not in (None,[],{},''):add(f'characters/{i}/'+k,v,'advisory')
    return rows,ambiguous

def compare(raw,expected_sha,*,series_id,chapter,at,checked_at,catalog,catalog_sha,
            manifests,resolver,verify,bindings=()):
    """Recompute exact historical AND current catalog authority, then match.
    bindings are explicit caller-supplied crosswalk records, not a grant:
    {slot, value_sha256, fact_id, subject, field}; values must exactly match.
    Unknown/unbound legacy metadata remains HOLD and is never copied to reader.
    """
    b=pin(raw,expected_sha)
    need(type(series_id) is str and re.fullmatch('[a-z0-9][a-z0-9-]*',series_id) is not None,'explicit series id required')
    need(b.get('series_id',series_id)==series_id and catalog.get('series_id')==series_id,'foreign series')
    need(C.sealed(catalog) and C.is_sha(catalog_sha) and catalog['catalog_sha256']==catalog_sha,'catalog pin mismatch')
    need(type(chapter) is int and chapter>0 and C.utc(at)<=C.utc(checked_at),'invalid chapter/as-of cutoff')
    need(type(verify) is C.VerifiedPermissions and type(resolver) is C.LocalResolver,'verified permission and local resolver required')
    rows,ambiguous=inventory(b)
    known={}
    for x in bindings:
        need(type(x) is dict and set(x)=={'slot','value_sha256','fact_id','subject','field'},'binding fields differ')
        slot=x['slot'];need(type(slot) is str and slot in rows and slot not in known and rows[slot][1]=='fact','unknown, duplicate or advisory binding')
        need(x['value_sha256']==sha(rows[slot][0]) and all(type(x[k]) is str and C.ID.fullmatch(x[k]) for k in ('fact_id','subject','field')),'binding identity or value hash differs')
        known[slot]=x
    # Independent inventory cannot silently omit a prior chapter.
    selected=C._independent_inventory(catalog,chapter,manifests)
    need(set(selected)=={x['chapter'] for x in catalog['chapters'] if x['chapter']<=chapter},'incomplete prior/current chapter inventory')
    old=C.as_of(catalog,chapter,at,manifests=manifests,resolver=resolver,verify=verify)
    now=C.as_of(catalog,chapter,checked_at,manifests=manifests,resolver=resolver,verify=verify)
    for answer,t in ((old,at),(now,checked_at)):
        need(not any(f['verdict']=='FAIL' for f in C.check_as_of(catalog,chapter,t,answer,manifests=manifests,resolver=resolver,verify=verify)),'independent catalog recheck failed')
    current={f['id']:f for f in now['facts'] if f['kind']=='fact'}
    earlier={f['id']:f for f in old['facts'] if f['kind']=='fact'}
    # Historical source permission does not license current access.
    expected={(x['chapter'],i['id']) for x in catalog['chapters'] if x['chapter']<=chapter for i in x['items']}
    live=C._horizon(catalog,chapter,at,resolver,verify,manifests)&C._horizon(catalog,chapter,checked_at,resolver,verify,manifests)
    full=bool(expected) and live==expected
    out=[]
    for slot,(value,kind) in sorted(rows.items()):
        x=known.get(slot);reason='LEGACY_METADATA_NO_CHAPTER_EVIDENCE';ref=None
        if kind=='advisory':reason='ADVISORY_RESEARCH_NOT_CANON'
        elif slot.startswith('characters/') and int(slot.split('/')[1]) in ambiguous:reason='AMBIGUOUS_LEGACY_IDENTITY'
        elif x:
            f=earlier.get(x['fact_id']);g=current.get(x['fact_id'])
            if not full:reason='CURRENT_OR_HISTORICAL_SOURCE_AUTHORITY_MISSING'
            elif not f or not g:reason='FACT_NOT_CURRENT_AND_AS_OF_OR_CONFLICTED'
            elif (f['subject'],f['field'])!=(x['subject'],x['field']) or sha(f['value'])!=sha(value) or f!=g:reason='FACT_IDENTITY_OR_VALUE_CONFLICT'
            else:reason='EXACT_EXISTING_AUTHORIZED_FACT_REFERENCE';ref=f['id']
        # Slot keys themselves can contain legacy world names; hash rather than
        # disclose arbitrary key content from an untrusted metadata document.
        out.append(dict(slot_sha256=sha(slot),value_sha256=sha(value),kind=kind,reason=reason,catalog_fact=ref))
    assets=[]
    if full:
        now_assets={x['id']:x for x in now['assets']}
        assets=[dict(id=x['id'],entity=x['entity'],sha256=x['sha256'],status='SOURCE_BYTES_VERIFIED_DESIGN_APPROVAL_SEPARATE')
                for x in old['assets'] if now_assets.get(x['id'])==x]
    r=dict(format=FORMAT,rule=RULES,authority='CROSSWALK_ONLY_NO_CANON_PROMOTION_OR_ASSET_APPROVAL',series_id=series_id,chapter=chapter,at=at,checked_at=checked_at,
           legacy_sha256=expected_sha,catalog_sha256=catalog_sha,as_of_sha256=old['answer_sha256'],current_as_of_sha256=now['answer_sha256'],
           complete_source_inventory=full,rows=out,assets=assets,holds=sum(x['catalog_fact'] is None for x in out),status='NEEDS REVIEW')
    r['receipt_sha256']=sha(r);return r
