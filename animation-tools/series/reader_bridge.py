"""Authorized local chapter to sealed independent-reader request, no model/fetch.

Inputs: exact independently pinned intake manifest, canonical series registry,
and external chapter-reading-scope-1 JSON. The scope declares series_id, chapter,
variant, edition, ordered_panels, manifest_sha256, registry_sha256,
registry_as_of_chapter, prior_manifests [{chapter,path,sha256}], and
cast_bindings [{panel,figure,entity}]. Prior manifests and all referenced files
must be exact authorized absolute local paths. No source permissions inferred.
Future-bearing registry snapshots are refused: even an older entry's descriptor
or alias may have changed after first appearance. Source/analysis/OCR/recap claims
are not independently verified visual facts. No metric geometry is fabricated.

Output embeds a story-reading-request-1 with extra chapter_context; its
request_sha256 covers the full enriched request. Text consists of verbatim
panel observation excerpts (minimal separators) and exact sentence->panel span
map; all panels, raw records, registry and script remain as typed context.
Existing typed-text launcher must be extended to send these exact request bytes;
plain readings.compare verifies text but not chapter context. This bridge never
launches a reader and never approves release.
"""
import argparse, hashlib, json, math, re, struct, sys
from pathlib import Path
from . import intake, registry as REG
from .core import sha_obj, short, is_sha
from plan import readings, story

VERSION='chapter-reader-bridge-1'
PANEL=re.compile(r'page(\d+)_panel_(\d+)\Z')
class BridgeError(ValueError):pass
def need(ok,why):
    if not ok:raise BridgeError(why)
def sha(raw):
    need(isinstance(raw,bytes),'exact artifact bytes required')
    return hashlib.sha256(raw).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()+b'\n'
def pairs(x):
    d={}
    for k,v in x:
        need(k not in d,'duplicate JSON field '+k);d[k]=v
    return d
def badconst(v):raise BridgeError('nonfinite JSON constant '+v)
def parse(raw,label):
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=badconst)
    except (ValueError,UnicodeError,RecursionError) as exc:raise BridgeError(f'{label}: invalid JSON') from exc
def exact(raw,h,label):need(is_sha(h) and sha(raw)==h,f'{label}: stale or mismatched exact byte hash')
def shape(o,fields,label):need(type(o) is dict and set(o)==set(fields.split()),f'{label}: exact fields required')
def seq(x,label):need(type(x) is list,f'{label}: list required');return x
def integer(x,label,minimum=0):need(type(x) is int and x>=minimum,f'{label}: integer >= {minimum} required');return x
def number(x):return type(x) in (int,float) and math.isfinite(x)
def text(x):return isinstance(x,str) and bool(x.strip())
def norm(x):return ''.join(c for c in str(x).casefold() if c.isalnum())

class Files:
    def __init__(self,roots):
        self.roots=tuple(Path(p).resolve() for p in roots);self.cache={}
        need(bool(self.roots) and all(p.is_dir() for p in self.roots),'authorized local roots required')
    def read(self,ref,label):
        need(type(ref) is dict and isinstance(ref.get('path'),str) and is_sha(ref.get('sha256')),f'{label}: exact file reference required')
        p=Path(ref['path']);q=p.resolve()
        need(p.is_absolute() and p==q and any(q.is_relative_to(r) for r in self.roots) and q.is_file(),f'{label}: missing/noncanonical/outside authorized roots')
        need(not any(x.is_symlink() for x in (p,*p.parents)),f'{label}: symlink refused')
        raw=q.read_bytes();exact(raw,ref['sha256'],label)
        if ref.get('bytes') is not None:need(type(ref['bytes']) is int and ref['bytes']==len(raw),f'{label}: byte count differs')
        if q in self.cache:need(self.cache[q]==sha(raw),f'{label}: input changed')
        self.cache[q]=sha(raw);return raw
    def read_locator(self,path):
        # Catalog locators are independently compared to the catalog item SHA.
        # Capture the actual exact bytes so later registration can pin them.
        q=Path(path).resolve();need(Path(path)==q and any(q.is_relative_to(r) for r in self.roots) and q.is_file(),'locator outside authorized roots')
        raw=q.read_bytes();h=sha(raw)
        if q in self.cache:need(self.cache[q]==h,'locator changed during package construction')
        self.cache[q]=h;return raw
    def verify(self):
        for p,h in self.cache.items():exact(p.read_bytes(),h,'pinned input changed during package construction')

def manifest(M,label):
    need(type(M) is dict and M.get('format')==intake.FORMAT,f'{label}: invalid manifest')
    need(is_sha(M.get('manifest_sha256')) and sha_obj({k:v for k,v in M.items() if k!='manifest_sha256'})==M['manifest_sha256'],f'{label}: internal manifest hash differs')
    integer(M.get('chapter'),label+' chapter',1);need(text(M.get('series_id')),'series required')
    ps=seq(M.get('panels'),label+' panels');need(bool(ps),'no panels');order=[];last=(-1,-1)
    for i,p in enumerate(ps):
        pid=p.get('id');m=PANEL.fullmatch(pid or '') if isinstance(pid,str) else None;need(m is not None,'malformed panel ID')
        key=tuple(map(int,m.groups()))
        need(key>last and p.get('short')==short(pid) and type(p.get('order')) is int and p['order']==i and (p.get('page'),p.get('n'))==key and pid not in order,'duplicate/reordered panel or wrong coordinates')
        need(type(p.get('record')) is dict and is_sha(p['record'].get('sha256')),'missing panel record hash')
        for d in ('width','height'):integer(p.get(d),'panel dimension',1)
        order.append(pid);last=key
    need(type(M['counts'].get('panels')) is int and M['counts']['panels']==len(ps),'panel count differs')
    counts=M['counts']
    for key,want in (('analysis_records',sum(bool(p.get('analysis')) for p in ps)),
                     ('crops_on_disk',sum(bool((p.get('crop') or {}).get('sha256')) for p in ps)),
                     ('pages',len(seq(M.get('pages'),'manifest pages')))):
        need(type(counts.get(key)) is int and counts[key]==want,f'manifest {key} count differs')
    return order

def panel_ledger(M):return {p['id']:dict(crop=(p.get('crop') or {}).get('sha256'),record=p['record']['sha256']) for p in M['panels']}

def scope(S,M,R,F):
    shape(S,'format version series_id chapter variant edition ordered_panels manifest_sha256 registry_sha256 registry_as_of_chapter prior_manifests cast_bindings','scope')
    need(S['format']=='chapter-reading-scope-1' and type(S['version']) is int and S['version']==1,'invalid scope')
    for k in ('series_id','chapter','variant','edition','manifest_sha256'):need(S[k]==M.get(k),'authorized chapter scope differs: '+k)
    need(type(S['chapter']) is int and type(S['registry_as_of_chapter']) is int and S['registry_as_of_chapter']==M['chapter'],'registry snapshot must be as of current chapter')
    need(S['ordered_panels']==manifest(M,'current'),'authorized ordered source inventory differs (dropped/inserted/reordered panel)')
    need(type(R) is dict and R.get('format')==REG.FORMAT and R.get('series_id')==M['series_id'],'foreign series registry')
    need(R.get('registry_sha256')==S['registry_sha256'] and is_sha(R.get('registry_sha256')) and sha_obj({k:v for k,v in R.items() if k not in ('revision','registry_sha256')})==R['registry_sha256'],'registry digest differs')
    expected={str(M['chapter']):M}
    for p in seq(S['prior_manifests'],'prior manifest refs'):
        shape(p,'chapter path sha256','prior manifest');ch=integer(p['chapter'],'prior chapter',1)
        need(ch<M['chapter'] and str(ch) not in expected,'duplicate/future prior manifest')
        old=parse(F.read(p,'prior manifest'),'prior manifest');manifest(old,'prior')
        need(old['chapter']==ch and old['series_id']==M['series_id'] and old.get('edition')==M.get('edition'),'foreign prior chapter/edition')
        expected[str(ch)]=old
    need(type(R.get('chapters')) is dict and set(R['chapters'])==set(expected),'stale/missing/unpinned/future registry chapter inventory')
    for ch,old in expected.items():
        row=R['chapters'][ch]
        need(row.get('manifest_sha256')==old['manifest_sha256'] and row.get('panels')==panel_ledger(old),f'chapter {ch}: stale registry manifest/panel evidence')

def registry_context(R,M,F,unresolved):
    entries=R.get('entries');need(type(entries) is dict,'registry entries required')
    ch=M['chapter'];chapters=R['chapters'];safe={}
    for key,e in sorted(entries.items()):
        need(type(e) is dict and e.get('id')==key and text(key),'registry entry ID mismatch')
        need(is_sha(e.get('sha256')) and sha_obj({k:v for k,v in e.items() if k not in REG._VOL})==e['sha256'],'registry entry digest differs')
        gates=REG.validate(e,set(entries));need(not any(r['verdict']=='FAIL' for r in gates),f'{key}: invalid registry record')
        unresolved.extend(dict(code=r['rule'],entity=key,reason=r['observed']) for r in gates if r['verdict']=='NEEDS REVIEW')
        for k in ('first_seen','last_seen'):
            x=e.get(k);need(x is None or type(x) is int and 1<=x<=ch,f'{key}: future/malformed {k}')
        own=set()
        for x in seq(e.get('evidence'),'registry evidence'):
            c=integer(x.get('chapter'),'source chapter',1);p=x.get('panel');kind=x.get('kind');h=x.get('sha256');ref=(c,p,kind,h)
            need(c<=ch and str(c) in chapters and kind in ('crop','record') and is_sha(h) and (chapters[str(c)]['panels'].get(p) or {}).get(kind)==h and ref not in own,f'{key}: duplicate/stale/future/wrong evidence')
            own.add(ref)
        for c,ids in (e.get('sightings') or {}).items():
            need(isinstance(c,str) and c.isdecimal() and str(int(c))==c and 1<=int(c)<=ch and c in chapters,'future/invalid sighting')
            need(type(ids) is list and len(ids)==len(set(ids)) and all(i in chapters[c]['panels'] for i in ids),'foreign/duplicate sighting')
        assets=[];seen=set()
        for a in seq(e.get('assets'),'assets'):
            aid=(a.get('asset_id'),a.get('state'));need(aid not in seen and text(aid[0]),'duplicate/missing asset');seen.add(aid)
            files=seq(a.get('files'),'asset files');need(bool(files) and REG.asset_sha(files)==a.get('asset_sha256'),'asset file digest differs')
            refs=set();public=[]
            for f in files:
                need(text(f.get('role')) and f.get('path') not in refs,'duplicate asset file/role missing');refs.add(f.get('path'));F.read(f,'asset file')
                public.append(dict(role=f['role'],sha256=f['sha256']))
            allowed=set(own)
            for costume in entries.values():
                if costume.get('kind')=='costume' and costume.get('owner')==key and costume.get('state')==a.get('state'):
                    allowed.update((x.get('chapter'),x.get('panel'),x.get('kind'),x.get('sha256')) for x in costume.get('evidence') or [])
            for ref in seq(a.get('derived_from'),'asset provenance'):
                need(type(ref) is list and len(ref)==4 and type(ref[0]) is int and ref[0]<=ch and tuple(ref) in allowed,'asset uses wrong/stale/future source')
            assets.append({**{k:a.get(k) for k in ('asset_id','kind','state','status','provenance','asset_sha256','derived_from','version','approval')},'files':public})
            if a.get('status')!='approved':unresolved.append(dict(code='ASSET_NOT_APPROVED',entity=key,asset=a['asset_id']))
        safe[key]={**{k:e.get(k) for k in ('id','kind','name','aliases','level','owner','state','status','basis','first_seen','last_seen','descriptor','unknowns','version','sha256','evidence')},'assets':assets,'authority':'registry status is a source-linked claim, not independent verification'}
    return safe

def candidates(label,entries,kind):
    if not text(label):return []
    scores={};t=label.casefold();full=norm(label)
    for k,e in entries.items():
        if e['kind']!=kind:continue
        for a in [e.get('name'),k.split(':')[-1],*(e.get('aliases') or [])]:
            if text(a) and (norm(a)==full or re.search(r'(?<!\w)'+re.escape(a.casefold())+r'(?!\w)',t)):
                scores[k]=max(scores.get(k,0),len(norm(a)))
    return sorted(k for k,v in scores.items() if v==max(scores.values())) if scores else []

def descriptions(M,F):
    A=M.get('artifacts');need(type(A) is dict,'source artifacts missing')
    art={k:parse(F.read(ref,'chapter artifact '+k),k) for k,ref in A.items()}
    for p in seq(M.get('pages'),'raw pages'):F.read(p,'raw page')
    if M.get('layout')=='recap-project':rows=art.get('descriptions.json')
    elif M.get('layout')=='hand-written':
        rows=(art.get('handover.json') or {}).get('panels')
        sz=seq(art.get('panels.json'),'handwritten dimensions');sizes={x['panel_id']:(x.get('w'),x.get('h')) for x in sz}
        need(len(sizes)==len(sz),'duplicate handwritten dimensions')
    else:raise BridgeError('unknown chapter layout')
    need(type(rows) is list and [x.get('panel_id') for x in rows]==[p['id'] for p in M['panels']],'raw ordered descriptions differ')
    for p,r in zip(M['panels'],rows):
        need(sha_obj(r)==p['record']['sha256'],'raw panel description hash differs')
        dim=(r.get('width'),r.get('height')) if M['layout']=='recap-project' else sizes.get(p['id'])
        need(dim==(p['width'],p['height']),'raw dimensions differ')
        if M['layout']=='recap-project':need(r.get('role')==p.get('role'),'raw panel role differs')
    return rows,art

def narration(M,art,unresolved):
    script=art.get('script.json') if M['layout']=='recap-project' else (art.get('handover.json') or {}).get('lines')
    if script is None:unresolved.append(dict(code='NO_NARRATION'));script=[]
    script=seq(script,'script');segments=seq(art.get('segments.json') or [],'segments')
    order={p['id']:i for i,p in enumerate(M['panels'])};last=-1;scenes=set();seen=set()
    for i,s in enumerate(script):
        ids=s.get('panel_ids') or ([s['panel']] if s.get('panel') else [])
        need(type(ids) is list and ids and len(ids)==len(set(ids)) and all(x in order for x in ids),'narration names wrong/duplicate panel')
        pos=[order[x] for x in ids];need(pos==sorted(pos) and pos[0]>=last,'narration panel order rewinds');last=pos[-1]
        sid=s.get('scene_id',s.get('scene',i));need(type(sid) in (str,int) and sid not in scenes,'duplicate narration scene');scenes.add(sid);seen.update(ids)
        need(isinstance(s.get('text'),str),'missing narration text')
    last=-1;end=None;ids=set()
    for s in segments:
        p=s.get('panel_id');i=s.get('seg_index');a,b=s.get('start'),s.get('end')
        need(p in order and type(i) is int and i>=0 and i not in ids and order[p]>=last,'wrong/duplicate/reordered recap segment')
        need(number(a) and number(b) and 0<=a<b and (end is None or a>=end),'invalid recap timestamp')
        ids.add(i);last=order[p];end=b
    need(len(script)==M['counts']['script_scenes'] and len(segments)==M['counts']['recap_segments'],'narration counts differ')
    return dict(script=script,segments=segments,script_sha256=(M['artifacts'].get('script.json') or M['artifacts'].get('handover.json') or {}).get('sha256'),
                segments_sha256=(M['artifacts'].get('segments.json') or {}).get('sha256'),panels_without_script=sorted(set(order)-seen,key=order.get),
                authority='editorial recap reference only, not verified visual events or measured animation timing')

def build(manifest_bytes,registry_bytes,scope_bytes,expected_hashes,authorized_roots,*,files=None):
    need(type(expected_hashes) is dict and set(expected_hashes)=={'manifest','registry','scope'},'exact independently trusted input pins required')
    for k,b in zip(('manifest','registry','scope'),(manifest_bytes,registry_bytes,scope_bytes)):exact(b,expected_hashes[k],k)
    M,R,S=(parse(b,k) for k,b in zip(('manifest','registry','scope'),(manifest_bytes,registry_bytes,scope_bytes)))
    manifest(M,'current');F=Files(authorized_roots) if files is None else files;need(F.roots==tuple(Path(p).resolve() for p in authorized_roots),'source reader roots differ');scope(S,M,R,F)
    unresolved=[];entries=registry_context(R,M,F,unresolved);descs,art=descriptions(M,F);narr=narration(M,art,unresolved)
    bindings={}
    for b in seq(S['cast_bindings'],'cast bindings'):
        shape(b,'panel figure entity','binding');k=(b['panel'],integer(b['figure'],'figure'))
        need(k not in bindings and b['panel'] in S['ordered_panels'] and b['entity'] in entries and entries[b['entity']]['kind']=='character','wrong/duplicate cast binding');bindings[k]=b['entity']
    used=set();chunks=[];panels=[];offset=0
    for p,desc in zip(M['panels'],descs):
        pid=p['id'];spans=[];figures=[];elements=[];analysis=None;location=None;local_text={}
        def add(value,origin,field,h):
            nonlocal offset
            if not text(value):return
            # Same exact quotation repeated in one panel is one lexical span
            # with multiple source-attribution rows, not a repeated event.
            if value in local_text:a,b=local_text[value]
            else:
                if chunks:offset+=2
                a=offset;offset+=len(value);b=offset;chunks.append(value);local_text[value]=(a,b)
            spans.append(dict(panel=pid,at=[a,b],field=field,source_kind=origin,record_sha256=h,text=value))
        crop=p.get('crop')
        if crop and crop.get('sha256'):
            raw=F.read(crop,'crop '+pid)
            need(len(raw)>=24 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[16:24]==struct.pack('>II',p['width'],p['height']) and crop.get('status')=='present','crop header/dimensions/status differs')
        else:unresolved.append(dict(code='MISSING_CROP',panel=pid))
        ref=p.get('analysis')
        if ref:
            analysis=parse(F.read(ref,'panel analysis '+pid),'analysis')
            need(analysis.get('panel')==p['short'] and analysis.get('size_px')==[p['width'],p['height']] and ref.get('agrees') is True,'analysis identifies wrong panel/dimensions')
            h=ref['sha256']
            for field in ('summary','setting'):add(analysis.get(field),'panel-analysis-claim',field,h)
            setting=analysis.get('setting')
            if text(setting):
                loc=candidates(setting,entries,'location')
                location=dict(label=setting,entity=loc[0] if len(loc)==1 else None,candidates=loc,
                              authority='source-label match, not metric or visual verification')
                if len(loc)!=1:unresolved.append(dict(code='UNRESOLVED_LOCATION',panel=pid,candidates=loc))
            for i,c in enumerate(seq(analysis.get('characters') or [],'figures')):
                label=c.get('who');cand=candidates(label,entries,'character');k=(pid,i);explicit=bindings.get(k)
                if explicit is not None:need(explicit in cand,'wrong cast binding for panel figure');used.add(k)
                entity=explicit or (cand[0] if len(cand)==1 else None)
                if not entity:unresolved.append(dict(code='AMBIGUOUS_OR_UNKNOWN_CAST',panel=pid,figure=i,candidates=cand))
                elif c.get('confidence') not in ('certain','confirmed'):unresolved.append(dict(code='FIGURE_IDENTITY_REVIEW',panel=pid,figure=i,entity=entity))
                figures.append(dict(index=i,label=label,entity=entity,candidates=cand,authority='source-label match, not independent identity proof'))
                action=c.get('action_now')
                if text(label) and text(action):add(label+': '+action,'panel-analysis-claim',f'characters[{i}].who + action_now',h)
                elif text(action):add(action,'panel-analysis-claim',f'characters[{i}].action_now',h)
                else:unresolved.append(dict(code='MISSING_ACTION_OBSERVATION',panel=pid,figure=i))
            for i,e in enumerate(seq(analysis.get('elements') or [],'elements')):
                kind={'weapon':'prop','prop':'prop','location':'location','environment':'location'}.get(e.get('kind'),'effect')
                label=e.get('name');cand=candidates(label,entries,kind)
                elements.append(dict(index=i,label=label,kind=kind,entity=cand[0] if len(cand)==1 else None,candidates=cand))
                if kind in ('prop','location') and len(cand)!=1:unresolved.append(dict(code='UNRESOLVED_ASSET_OR_PLACE',panel=pid,index=i,candidates=cand))
                add(label,'panel-analysis-claim',f'elements[{i}].name',h)
            for i,x in enumerate(seq(analysis.get('text') or [],'panel lines')):
                if text(x.get('text')):add(x['text'],'panel-analysis-dialogue-claim',f'text[{i}].text',h)
                else:unresolved.append(dict(code='UNREAD_PANEL_LINE',panel=pid,index=i))
            if analysis.get('unsure_about'):unresolved.append(dict(code='ANALYST_UNCERTAIN',panel=pid,claims=analysis['unsure_about']))
        elif p.get('role') in ('art',None):unresolved.append(dict(code='MISSING_PANEL_ANALYSIS',panel=pid))
        # Raw description and OCR stay grounded even if a separate analysis
        # exists. Preserve distinct wording; exact within-panel repeats share
        # one span (do not turn different sources' descriptions into events).
        add(desc.get('visual_description'),'source-description-claim','visual_description',p['record']['sha256'])
        add(desc.get('ocr_text'),'source-ocr-claim','ocr_text',p['record']['sha256'])
        for j,line in enumerate(seq(desc.get('lines') or [],'description lines')):
            need(type(line) is dict,'malformed raw source line')
            if text(line.get('text')):add(line['text'],'source-ocr-line-claim',f'lines[{j}].text',p['record']['sha256'])
            else:unresolved.append(dict(code='UNREAD_SOURCE_LINE',panel=pid,index=j))
        if not spans and p.get('role')!='credits':unresolved.append(dict(code='NO_PANEL_TEXT',panel=pid))
        panels.append(dict(panel=pid,short=p['short'],order=p['order'],role=p.get('role'),dimensions=[p['width'],p['height']],
                           description_record_sha256=p['record']['sha256'],crop_sha256=(crop or {}).get('sha256'),analysis_sha256=(ref or {}).get('sha256'),
                           description=desc,analysis=analysis,figures=figures,elements=elements,location=location,spans=spans,credit_only=p.get('role')=='credits'))
    need(used==set(bindings),'stale cast binding references missing figure')
    source_text='\n\n'.join(chunks);need(bool(source_text.strip()),'no textual panel evidence for reader')
    request=readings.request(source_text);flat=[x for u in panels for x in u['spans']];mapping=[]
    for u in story.text_source(source_text)['units']:
        a,b=u['at'];hits=[x for x in flat if x['at'][0]<b and a<x['at'][1]]
        need(bool(hits) and len({x['panel'] for x in hits})==1,'reader sentence crosses panel boundaries')
        mapping.append(dict(unit=u['id'],at=[a,b],panel=hits[0]['panel'],spans=[x['at'] for x in hits]))
    ctx=dict(format='chapter-reading-context-1',series_id=M['series_id'],chapter=M['chapter'],variant=M.get('variant'),edition=M.get('edition'),
             source_sha256=request['source_sha256'],input_sha256=expected_hashes,manifest_sha256=M['manifest_sha256'],registry_sha256=R['registry_sha256'],
             ordered_panels=S['ordered_panels'],panels=panels,reader_unit_map=mapping,registry_context=entries,
             world_reference=(R.get('series') or {}).get('world'),world_authority='registry context only, no invented metric scene',
             narration=narr,unresolved=unresolved,authority='source integration only, no independent semantic/visual approval',
             reader_guidance='Excerpts anchored to one panel describe that same panel. Do not invent an internal time order or duplicate repeated descriptions. Registry inference, narration and analysis labels are context/claims, not proven visual events. Report unresolved items. For a second distinct visual-description claim of the SAME canonical panel, use record type corroboration (id,type,unit,quote,event,actor,verb,target if any) referencing the already-read exact event, with exact verb and actor/target reference in this unit; never count it as another action. Do not corroborate dialogue, separate panels, explicit repeated/temporal events, different actor/target, or uncertain aliases. Report ambiguity instead.')
    ctx['response_contract']=dict(format='chapter-reading-coverage-1',required=readings.chapter_requirements(ctx),
        instruction='Echo request_sha256 and chapter_context_sha256. Return chapter_coverage with exact kind/id/sha256 and status for every required row. Read spans need substantive exact records; unresolved source/context stays blocked. Context-only acknowledges evidence, not verified visual facts.')
    ctx['context_sha256']=sha_obj(ctx);base=request['request_sha256'];request['chapter_context']=ctx
    request['request_sha256']=readings.X.sha({k:v for k,v in request.items() if k!='request_sha256'})
    F.verify()
    return dict(format='chapter-reader-package-1',version=1,bridge_version=VERSION,status='BLOCKED' if unresolved else 'NEEDS REVIEW',
                production_blocking=True,standard_request_sha256=base,source_sha256=request['source_sha256'],request_sha256=request['request_sha256'],request=request)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('manifest','registry','scope'):
        p.add_argument('--'+k,type=Path,required=True);p.add_argument('--'+k+'-sha256',required=True)
    p.add_argument('--authorized-root',action='append',required=True);a=p.parse_args(argv)
    try:
        ks=('manifest','registry','scope');out=build(*(getattr(a,k).read_bytes() for k in ks),{k:getattr(a,k+'_sha256') for k in ks},a.authorized_root)
        sys.stdout.buffer.write(canon(out));return 3 if out['status']=='NEEDS REVIEW' else 1
    except (BridgeError,OSError,ValueError,TypeError,KeyError) as exc:
        sys.stderr.write('BLOCKED: '+str(exc)+'\n');return 2

if __name__=='__main__':raise SystemExit(main())
