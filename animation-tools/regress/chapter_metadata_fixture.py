"""Shared chapter metadata and signed reader fixtures. Not a suite.

The ordinary factory selects panel inputs by suffix. Its reader checks exactly
the first 24 bytes for the signature and dimensions. The pinned fixture ends
there, before even a complete header chunk. It has no pixels or end record.
"""
import hashlib
from pathlib import Path
import shutil
import uuid

from series import intake, registry as REG, reader_bridge as RB
from plan import readings as RD, story
from regress.source_fixture_helpers import T, write_text

HEADER = Path(__file__).with_name("fixtures") / "panel-4x3.header"
HEADER_SHA = "501c8a30dc5edc616c56ac49f6c38180b2ea7335fe42c57350484ae5356def29"


def header_only():
    data = HEADER.read_bytes()
    if len(data) != 24 or hashlib.sha256(data).hexdigest() != HEADER_SHA:
        raise ValueError("The chapter fixture requires the exact 24-byte panel header")
    return data


def copy_header(path):
    data = header_only()
    shutil.copyfile(HEADER, path)
    if path.read_bytes() != data:
        raise ValueError("Panel metadata changed during the fixture copy")


def put(path, d):
    write_text(path, RB.canon(d))
    return path


def fixture(root,series,who,verb,place,assets,*,raw_source=False, write_crop=copy_header, write_json=put):
    d=root/series;(d/'crops').mkdir(parents=True);(d/'records').mkdir();ds=[];script=[];segs=[]
    places=[place]*len(assets) if isinstance(place,str) else list(place)
    for n,asset in enumerate(assets,1):
        room=places[n-1]
        pid=f'page001_panel_{n:03}';short=f'001_{n:03}'
        desc=dict(panel_id=pid,width=4,height=3,file=pid+'.png',role='art',visual_description=f'{who} {verb}.',ocr_text='',lines=[])
        ds.append(desc);write_crop(d/'crops'/desc['file'])
        write_json(d/'records'/f'{short}.json',dict(panel=short,size_px=[4,3],summary=f'{who} {verb}.',setting=f'A {room}.',characters=[dict(who=who,action_now=verb,confidence='certain',box=[.15,.12,.8,.92])],elements=[dict(kind='prop',name=asset)],text=[],unsure_about=[]))
        script.append(dict(scene_id=n,panel_ids=[pid],text=f'Narrator: {who} {verb}.'));segs.append(dict(seg_index=n-1,panel_id=pid,start=n-1,end=n,beats=[]))
    write_json(d/'descriptions.json',ds);write_json(d/'script.json',script);write_json(d/'segments.json',segs)
    write_json(d/'project.json',dict(series=series,url=f'https://example.invalid/{series}/chapter/1',chapter='1',duration=2,n_segments=2))
    m=intake.manifest(d,records=d/'records');reg=REG.Registry(root/(series+'-registry'),series);reg.register_chapter(m)
    p=m['panels'][0];ev=[dict(chapter=1,panel=p['id'],kind='crop',sha256=p['crop']['sha256'])]
    for name,kind in [(who,'character'),*[(x,'location') for x in dict.fromkeys(places)],*[(a,'prop') for a in assets]]:
        G,_=reg.put(dict(id=series+':'+name.lower(),kind=kind,name=name,status='source-confirmed',level=1 if kind=='character' else None,evidence=ev))
        assert not any(g['verdict']=='FAIL' for g in G),G
    reg.save();r=reg.d;scope=dict(format='chapter-reading-scope-1',version=1,series_id=series,chapter=1,variant=m.get('variant'),edition=m.get('edition'),ordered_panels=[p['id'] for p in m['panels']],manifest_sha256=m['manifest_sha256'],registry_sha256=r['registry_sha256'],registry_as_of_chapter=1,prior_manifests=[],cast_bindings=[dict(panel=p['id'],figure=0,entity=series+':'+who.lower()) for p in m['panels']])
    b=tuple(RB.canon(x) for x in (m,r,scope));q=RB.build(*b,{k:RB.sha(x) for k,x in zip(('manifest','registry','scope'),b)},[root])['request']
    return (q,m,r,scope) if raw_source else q

def envelopes(q,who,verb,place,assets,*,corroborate=True):
    ctx=q['chapter_context'];text=q['text'];source=story.text_source(text)
    U={u['id']:u for u in source['units']}
    places=[place]*len(assets) if isinstance(place,str) else list(place)
    files=[]
    for prefix in ('a','b'):
        records=[];person=prefix+'person';location=prefix+'place'
        def rec(i,typ,u,quote,**kw):records.append(dict(id=prefix+i,type=typ,unit=u,quote=quote,**kw))
        for n,p in enumerate(ctx['panels']):
            def unit(field):
                s=next(z for z in p['spans'] if z['field']==field)
                hits=[u['id'] for u in U.values() if u['at'][0]<=s['at'][0] and u['at'][1]>=s['at'][1]]
                assert len(hits)==1,(s,hits,U)
                return hits[0]
            summary=unit('summary');detail=unit('characters[0].who + action_now');setting=unit('setting');prop=unit('elements[0].name')
            room=places[n];place_id='place'+str(places.index(room));location=prefix+place_id
            if n==0:
                rec('person','entity',summary,who,what='person',name=who)
            else:rec('personref'+str(n),'reference',summary,who,means=[person],among=[person])
            if places.index(room)==n:rec(place_id,'entity',setting,'A '+room,what='place',name=room)
            else:rec('placeref'+str(n),'reference',setting,'A '+room,means=[location],among=[location])
            rec('prop'+str(n),'entity',prop,assets[n],what='thing',name=assets[n])
            event=prefix+'event'+str(n);rec('event'+str(n),'event',summary,verb,verb=verb[:-1],actor=person)
            rec('detailref'+str(n),'reference',detail,who,means=[person],among=[person])
            if corroborate:rec('corrob'+str(n),'corroboration',detail,verb,event=event,verb=verb[:-1],actor=person)
            else:rec('duplicate'+str(n),'event',detail,verb,verb=verb[:-1],actor=person)
        doc=dict(format=RD.FORMAT,reader='reader-'+prefix,kind='person',recorded_as='fixture',made_at=T,source_sha256=q['source_sha256'],records=records,request_sha256=q['request_sha256'],chapter_context_sha256=ctx['context_sha256'],chapter_coverage=[dict(kind=r['kind'],id=r['id'],sha256=r['sha256'],status=r['allowed'][0]) for r in ctx['response_contract']['required']])
        files.append(RB.canon(doc))
    reg=RD.new_register(text,q)
    for f in files:RD.register(reg,f,text,T,chapter_request=q)
    return files,reg

def entry(project_home, trust, people, name,who,verb,places,props,*,chapter_pipeline=False, build=fixture):
    from series import catalog as CAT
    from studio import chapter_project_entry as E, signer as SG
    h=project_home/name;h.mkdir();q,m,r,scope=build(h,name,who,verb,places,props,raw_source=True)
    doc=b'isolated signed synthetic chapter grant';cat=CAT.new(name);CAT.permit(cat,'grant','owner',T,RB.sha(doc));loc=CAT.from_manifest(cat,m,'fixture',T,'grant',b'isolated fixture scope')
    sig=CAT.permission_facts(cat,cat['permissions'][0]);own=people['owner'];sig.update(signer=own.principal,key_id=own.id,event=uuid.uuid4().hex,time=T);sig=dict(sig,sig=own.sign(SG.canon(sig)))
    def ref(n,v):
        p=h/n;raw=v if type(v) is bytes else RB.canon(v);write_text(p, raw);return dict(path=str(p),sha256=RB.sha(raw))
    src=dict(catalog=ref('catalog.json',cat),manifest=ref('manifest.json',m),registry=ref('registry.json',r),scope=ref('scope.json',scope),locator_map=ref('locators.json',loc),permission_records={'grant':dict(document=ref('permission.txt',doc),signature=ref('sig.json',sig))},at=T)
    package,_,_=E.chapter(src,RB.Files([h]),trust,T);q=package['request'];f,reg=envelopes(q,who,verb,places,props)
    spec=dict(format=E.FORMAT,name=name,mode='chapter',source=src,seconds='natural',factory=dict(fps=[24,48,60],**({'chapter_scene_pipeline':True} if chapter_pipeline else {})),reader_pair=dict(first=ref('first.json',f[0]),second=ref('second.json',f[1]),register=ref('register.json',reg)))
    raw=RB.canon(spec);report=E.entry(raw,RB.sha(raw),h,trust=trust,checked_at=T);return h,report
