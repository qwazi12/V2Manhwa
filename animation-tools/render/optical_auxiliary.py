"""Exact optical visual-only and actor-free evidence; never a final film.
Actor-free reuse is deliberately limited to a completely unchanged approved
baseline with one independently approved background-only plate, no additional
set/effect/shadow layers or unresolved optical receiver. No inpainting.
"""
from pathlib import Path
from fractions import Fraction
import tempfile,shutil,time
from types import MappingProxyType
from finish import production_cels as PC,production_cel_worker as CW
from render import optical_parts as O,optical_qualification as Q,proof_on_record as P,raster_provenance as RPV,native_layer_provenance as NL,worker as RW
from film import visual_video as VV,mux_coordinator as MC
from studio import media_authority as MA,observer as OB,signer as SG
from world import background_plan as B
PLATE=O.PLATE;VIDEO=O.VIDEO;MODES=(PLATE,VIDEO)
INTENT="production-optical-empty-plate-intent"
CAPABILITIES=MappingProxyType({})
UNITS=["actor_and_cast_shadow_free","complete_same_view_receiver","same_material_light_state"]
WORKER='render/optical_parts.py'
RULES='optical-auxiliary-1'
need=PC.need

def roles(mode):
    return ['renderrequest',Q.EXECUTION] if mode==VIDEO else ['renderrequest','bloodshotlayers',Q.SOURCE,Q.EXECUTION,'plate','background-plate-catalog',INTENT]

def declaration(mode,o):
    need(mode in MODES and o.get('kind')==mode and PC.AD.ident(o.get('id')) and type(o.get('fps')) is int and o['fps'] in (24,48,60),'wrong optical auxiliary kind/rate')
    if mode==VIDEO:
        PC.keys(o,'id kind path fps','optical visual clip')
        need(o['path']==f'optical-visual-{o["fps"]}.mov','wrong clip path')
    else:
        PC.keys(o,'id kind path fps shot frames frame','optical empty plate')
        f=o['frames'];need(isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]>=0 and f[1]==f[0] and type(o['frame']) is int and o['frame']>=0 and isinstance(o['shot'],str) and o['shot'],'wrong exact native plate tick')
        need(o['path']==f'optical-empty-{o["fps"]}-{o["frame"]}.png','wrong plate path')
    return o

def unchanged_scope(source,scope,expected,plate,catalog):
    # Even a beautiful approved full optical render does not prove an
    # actor-free view. Any added optical change or unsupported layer holds.
    PC.wait(source['approved_frame_sha256']==source['baseline_frame_sha256'],'optical grade/effects changed; independently authored same-view empty optical receiver required')
    PC.wait(not expected['foreground'] and not expected['missing_set_geometry'] and all(x['kind'] in ('background','part') and not x.get('unproven_role') for x in scope['logical'].values()),'set, foreground, cast shadow or unknown geometry requires independently authored clean optical receiver')
    bg=[x for x in scope['logical'].values() if x['kind']=='background']
    PC.wait(len(bg)==1,'single complete background source not established')
    need(bg[0]['source']==plate and bg[0]['catalog']==catalog,'foreign exact approved optical source background')
    return bg[0]

def plate_facts(m,d,role):
    a=d['parents'][4];return SG.facts(action='independent-optical-empty-receiver',project=m.project,artifact=a['id'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='optical-empty-'+role,rule='OAX-PLATE',rule_version=RULES,entity=a['id'],unit='plate',units=UNITS,decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def independent_plate(m,d,clock,parents,image):
    from render import optical_production as OP
    PC.keys(d,'format clock parents image capability observer facts owner reviewer','independent optical empty receiver intent')
    need(d['format']==INTENT+'-1' and d['clock']==clock and d['parents']==parents and d['image']==image,'foreign independent empty receiver scope')
    need(d['facts']=={u:'OBSERVED_MATCH' for u in UNITS},'missing or contradicted actor-free/cast-shadow-free complete receiver evidence')
    OP.signatures(m,d,plate_facts)
    need(isinstance(d['capability'],str),'wrong receiver observer capability');name=CAPABILITIES.get(d['capability']);PC.wait(name is not None and OB.enrollment(name)['origin']=='real','independent optical actor-free/cast-shadow-free observer unavailable')
    r=d['observer'];need(r.get('receipt',{}).get('observer')==name and r.get('parts')==[dict(id=u,verdict='OBSERVED_MATCH') for u in UNITS],'wrong independent receiver observer facts')
    ok,why=OB.trusted(r,parents[4]['sha256'],dict(shot=clock['shot'],frame=clock['n'],i=clock['i'],fps=int(clock['rate'])),dict(parents=parents,image=image),UNITS)
    PC.wait(ok,'actual independent empty receiver observation unavailable: '+why)

def input_gate(c):
    a=c.m.d['artifacts'][c.id];v,msg='PASS','typed supplied independent receiver intent only'
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c))
        need(rec[c.id][0]==Path(c.file).resolve() and not a.get('draft') and a['kind']==INTENT and RPV.jd(rec,c.id).get('format')==INTENT+'-1','foreign independent empty receiver source')
    except (Exception,SystemExit) as e:v,msg='FAIL',str(e)[:300]
    return [dict(rule='OAX-INPUT',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact typed supplied independent receiver intent',evidence=dict(kind='measured',checker='render/optical_auxiliary.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]

def clip_rows(q,F,exe,rate):
    expected=RW.roster(q,F['movement']);need(str(rate) in expected,'foreign clip rate')
    rows=[r for r in exe['frames'] if r['clock']['rate']==str(rate)]
    want=expected[str(rate)];need(0<len(rows)==len(want)<=VV.MAX_FRAMES,'incomplete clip frame roster')
    out=[]
    for row,w in zip(rows,want):
        need(row['clock']==dict(rate=str(rate),**w) and row['path']==f'{rate}/f{w["n"]}.png' and [row['width'],row['height']]==q['size'] and type(row['bytes']) is int and row['bytes']>0 and PC.hx(row['image_sha256']) and PC.hx(row['decoded_bgr_sha256']),'wrong exact optical frame/PTS')
        out.append(dict(row,**w))
    return out

def prepare(m,root,project,ids,guards,o):
    mode=o['kind'];MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)
    st=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}',WORKER,mode] and not s.get('diagnostic')]
    need(len(st)==1 and st[0]['inputs']==list(ids),'wrong exact selected optical auxiliary stage')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    need([rec[i][1]['kind'] for i in ids]==roles(mode) and all(rec[i][1]['kind']=='code' for i in guards),'wrong selected exact optical auxiliary role')
    PC.approved(c,live,[*ids,*guards]);qi=ids[0];ei=ids[1] if mode==VIDEO else ids[3];exe=RPV.jd(rec,ei);q,F=Q.D.verified_request(live,c,rec,qi)
    need(exe['request']==PC.pin(rec[qi][1]) and exe['format']==Q.EXECUTION+'-1','foreign approved optical execution')
    if mode==VIDEO:
        rows=clip_rows(q,F,exe,o['fps']);folder=rec[ei][0].parent/str(o['fps']);need(folder.resolve()==folder and {p.name for p in folder.iterdir()}=={f'f{n}.png' for n in range(len(rows))},'foreign optical execution frame directory')
        return live,c,rec,(q['size'],rows,folder)
    _,li,si,_,pi,ci,ii=ids
    src=RPV.jd(rec,si);need(src['request']==PC.pin(rec[qi][1]) and src['baseline']==PC.pin(rec[li][1]) and exe['source']==PC.pin(rec[si][1]),'foreign approved optical source/baseline')
    _,_,sc=O.source_scopes(live,c,rec,qi,li,ei);k=(str(o['fps']),o['frame']);need(k in sc,'foreign optical plate export frame');ex,z,image,path=sc[k];cl=ex['clock']
    need(cl['shot']==o['shot'] and cl['i']==o['frames'][0],'foreign optical plate camera tick')
    source=[x for x in src['frames'] if all(x['clock'][v]==cl[v] for v in ('rate','n','i','shot'))];need(len(source)==1,'missing exact native optical source frame')
    bg=unchanged_scope(source[0],z,ex,NL.pin(rec[pi][1]),NL.pin(rec[ci][1]))
    from policy import POLICY
    catalog,_=RPV.plate_catalog(live,rec,ci,RPV.Context(c,POLICY));p=catalog[pi]
    need(p['guide_shot']==cl['shot'] and p['guide_i']==cl['i'] and p['role']=='background-only' and p['actor_placeholders'] is False and p['size']==q['size'],'wrong independently approved clean plate camera/role')
    intent=RPV.jd(rec,ii)
    independent_plate(live,intent,cl,[PC.pin(rec[i][1]) for i in ids[:-1]],image)
    # Catalog visual-art and plate migration gates must actually clear through
    # PC.approved. Do not silently allow old catalog technical-only approval.
    raw=RPV.stable(rec,pi,P.MAX_PNG);candidate=P.safe_bytes(path,P.MAX_PNG)
    need(P.sha(candidate)==image['sha256'],'actual optical frame differs')
    import cv2,numpy as np
    im=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    need(im is not None and im.dtype==np.uint8 and im.ndim==3 and im.shape[:2]==(q['size'][1],q['size'][0]) and im.shape[2] in (3,4) and (im.shape[2]==3 or np.all(im[:,:,3]==255)),'non-opaque source plate')
    PC.wait(O.RD.space(raw) is not None and O.RD.space(raw)==O.RD.space(candidate),'exact optical plate color space differs; independently approved encoding needed')
    descriptor=dict(made_from=dict(format=RULES,clock=cl,request=PC.pin(rec[qi][1]),baseline=PC.pin(rec[li][1]),source=PC.pin(rec[si][1]),execution=PC.pin(rec[ei][1]),source_plate=bg['source'],source_catalog=bg['catalog'],layers=[bg['raster']]),removed=sorted(x['raster']['id'] for x in z['logical'].values() if x['kind']=='part'))
    return live,c,rec,(raw,descriptor)

def result(o,rec,ids,guards,sha):
    return dict(format=RULES,mode=o['kind'],output=o|{'sha256':sha},selected=[PC.pin(rec[i][1]) for i in ids],guards=[PC.pin(rec[i][1]) for i in guards],production_eligible=False,authority='EXACT_OPTICAL_AUXILIARY_ONLY')

def stage(m,root,project,ids,guards,output,o,*,approved_media=False,mode):
    need(approved_media is True and mode==o.get('kind'),'no current optical auxiliary media permission');MA.active(mode)
    live,c,rec,data=prepare(m,root,project,ids,guards,o)
    from render import native_raster_worker as W
    if mode==PLATE:raw,_=data;MA.active(mode);f=W.atomic_stage(live,output,o['path'],raw);sha=P.sha(raw)
    else:
        size,rows,folder=data;tools=VV.active_tools(mode);deadline=time.monotonic()+1800
        out=MC.target(CW.attempt_folder(live,output),o)
        with tempfile.TemporaryDirectory() as tmp:
            private=Path(tmp).resolve();frames=private/'frames';frames.mkdir()
            for row in rows:(frames/f'f{row["n"]}.png').write_bytes(VV.source(folder,row,size))
            movie=private/'clip.mov';VV.isolated(VV.command(tools['ffmpeg']['path'],frames,o['fps'],movie),private,tools,deadline,mode=mode)
            identity=VV.readback(private,movie,tools,o['fps'],size,rows,deadline,mode=mode)
            CW.snapshot_same(live,c,rec,ids,guards);MA.active(mode)
            for row in rows:VV.source(folder,row,size)
            with out.open('xb') as dst,movie.open('rb') as src:shutil.copyfileobj(src,dst)
        MC.assert_only(Path(output),out);need(MC.MW._file_identity(out)==identity,'visual clip changed');f=out;sha=identity['sha256']
    CW.snapshot_same(live,c,rec,ids,guards);MA.active(mode);need(MC.MW._file_identity(f)['sha256']==sha,'auxiliary output changed')
    return result(o,rec,ids,guards,sha)

def declared(c,i):
    d=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==i];need(len(d)==1,'missing unique optical auxiliary declaration');return d[0]

def plate_reference(c,m,rec,j):
    # Consumed by actual part observer only after current approved plate gate.
    a=rec[j][1];o=declared(c,j)
    # Different stage token: do not re-access source bytes here. Replay the
    # typed descriptor from approved exact source parents via current frame.
    from studio import gateset as GS
    findings=GS.witness_rows(m,j,a['version'],a['fp'],'optical-empty-plate-proof',RULES)
    PC.wait(findings and all(x['verdict']=='PASS' for x in findings),'independent optical empty plate replay unavailable')
    need(len(findings)==1 and isinstance(findings[0].get('plate_descriptor'),dict),'empty plate typed descriptor missing')
    return findings[0]['plate_descriptor']

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='OAX-PLATE' if mode==PLATE else 'OAX-VIDEO'
    def f(v,msg,**extra):return [dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact independently approved actor-free same-camera source or decoded lossless optical-only clip',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker='render/optical_auxiliary.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),**extra)]
    try:
        MA.active(mode);o=declared(c,c.id);need(not a['draft'],'draft optical auxiliary')
        ids,guards=PC.selected(a),PC.guarded(a);live,ctx,rec,data=prepare(c.m,c.root,c.project,ids,guards,o)
        p=Path(c.file).resolve();need(p==live.file(c.id).resolve() and MC.MW._file_identity(p)['sha256']==a['sha256'],'foreign auxiliary bytes')
        if mode==PLATE:
            raw,desc=data;need(P.safe_bytes(p,P.MAX_PNG)==raw,'empty plate bytes differ')
            ans=f('PASS','exact independent approved unchanged optical receiver only',plate_descriptor=dict(path=p.relative_to(live.root.resolve()).as_posix(),sha256=a['sha256'],**desc))
        else:
            size,rows,folder=data;tools=VV.active_tools(mode)
            for row in rows:VV.source(folder,row,size)
            with tempfile.TemporaryDirectory() as tmp:
                private=Path(tmp).resolve();movie=private/'clip.mov';shutil.copyfile(p,movie);need(MC.MW._file_identity(movie)['sha256']==a['sha256'],'clip copy changed')
                VV.readback(private,movie,tools,o['fps'],size,rows,time.monotonic()+1800,mode=mode)
            ans=f('PASS','every decoded optical RGB and exact native PTS; no audio')
        CW.snapshot_same(live,ctx,rec,ids,guards);MA.active(mode);return ans
    except (PC.Hold,MA.Refused,NL.Hold,RPV.Hold) as e:return f('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:return f('FAIL',str(e)[:300])

REGISTRY=[dict(id=r,token=r,family='render',department='quality',purpose='exact current optical auxiliary replay',applies_to=['studio'],checker='render/optical_auxiliary.py:gate',inputs=[k],unit='item',tolerance='exact approved receiver/clock and decoded pixels',tolerance_source='independent native same-view plate or actual optical execution',severity='blocking',controls=['optical_auxiliary:test_unchanged_scope' if k==PLATE else 'optical_auxiliary:test_clip_clock'],faults=['optical_auxiliary:test_reject_changes','optical_auxiliary:test_no_scope']) for r,k in [('OAX-PLATE',PLATE),('OAX-VIDEO',VIDEO)]]

REGISTRY.append(dict(id='OAX-INPUT',family='render',department='quality',purpose='typed supplied independent receiver intent only',applies_to=['studio'],checker='render/optical_auxiliary.py:input_gate',inputs=[INTENT],unit='item',tolerance='exact typed source',tolerance_source='registered source input',severity='blocking',controls=[],faults=['optical_auxiliary:test_no_scope']))
