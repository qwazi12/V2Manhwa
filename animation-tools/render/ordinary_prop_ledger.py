"""Future actual prop-aware full-canvas ledger and hybrid2 compiler.
No legacy prop-omitting ordinary ledger is published; independent layer
observer and actual final readback/runtime enrollment remain separate.
"""
from pathlib import Path
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from render import prop_raster_requests as PR,ordinary_prop_raster as OPR,native_raster_worker as NW,raster_provenance as RPV,native_raster_materialize as RM,bloodshot_scene as BS,raster_source_evidence as NRS
from studio import media_authority as MA
from assets import historical_character_archive as HA
from motion import worker as W
KIND=MODE='ordinary-prop-ledger'
FORMAT='bloodshot-prop-layer-assets-1';RULES='ordinary-prop-ledger-2';WORKER='render/ordinary_prop_ledger.py'
need=PC.need;wait=PC.wait;same=PC.same
def measurement(arr):
    need(isinstance(arr,np.ndarray) and arr.dtype==np.uint8 and arr.ndim==3 and arr.shape[2]==4,'invalid decoded full-canvas BGRA')
    a=arr[:,:,3]
    return dict(decoded_bgra_sha256=W.sha(np.ascontiguousarray(arr).tobytes()),visible_pixels=int(np.count_nonzero(a)),all_zero=not bool(np.any(arr)),opaque=bool(np.all(a==255)))

def combine(q,F,requests,request_pin,request_set_pin,base,base_rows,prop_rows):
    need(requests['format']==PR.RULES and requests['profile']=='bloodshot' and requests['inputs']['request']==request_pin and request_set_pin['kind']==PR.KIND,'foreign exact ordinary prop request set')
    need(base['format']==BS.FORMAT and base['mode']=='FULL_CANVAS_PREMATTED' and base['request']==q['id'] and same(base['inputs'],q['inputs']),'foreign native base layer recipe')
    need(set(base['rates'])==set(q['rates']),'base layer rate roster missing')
    definitions={x['id']:x for x in F['layerplan']['layers']};need(list(definitions)==q['layers'],'foreign native layer roster')
    req_frames={(f['clock']['rate'],f['clock']['n']):f for f in requests['frames']};need(len(req_frames)==len(requests['frames']),'duplicate prop request frame')
    by_prop={x['artifact']['id']:x for x in prop_rows};need(len(by_prop)==len(prop_rows),'duplicate typed prop raster input')
    base_seen=set();prop_seen=set();out={};surface_objects={r['id']:r['object'] for r in F['movement']['surfaces']}
    for r,Q in sorted(q['rates'].items(),key=lambda z:int(z[0])):
        out[r]=[];need(len(base['rates'][r])==len(Q['frames']),'incomplete native base frames')
        for e,b in zip(Q['frames'],base['rates'][r]):
            clock=dict(rate=r,**e);f=req_frames.pop((r,e['n']),None)
            need(f and same(f['clock'],clock) and all(b[j]==e[j] for j in ('n','i','shot')),'foreign exact ledger native clock')
            order0=PR.base_order(q,F,clock);need(order0==f['base_order'],'current actor/set order differs from exact request')
            need([z['id'] for z in b['layers']]==q['layers'] and b['show']==F['xsheet']['rates'][r]['frames'][e['n']]['show'],'bad native base layer/held exposure')
            layer={}
            for z in b['layers']:
                lid=z['id'];ref=z['raster'];v=base_rows.get(ref['id']);need(v and v['artifact']['kind']=='bloodshot-raster' and v['artifact']['sha256']==ref['sha256'],'foreign/missing exact base raster')
                d=v['measurement'];need(PC.hx(d['decoded_bgra_sha256']) and type(d['visible_pixels']) is int and d['visible_pixels']>=0 and type(d['opaque']) is bool and type(d['all_zero']) is bool and (not d['all_zero'] or (d['visible_pixels']==0 and not d['opaque'])),'missing/inconsistent independently measured base pixels')
                if definitions[lid]['kind']=='background':need(d['opaque'],'background not opaque')
                if f['props'] and definitions[lid]['kind'] in ('shadow','effects'):
                    wait(d['all_zero'],'nonempty shadow/effect requires independent prop region compositor')
                layer[lid]=dict(z,kind=definitions[lid]['kind'],measurement=d);base_seen.add(ref['id'])
            props={u['scope']['prop'] for u in f['props']}
            wait(not any(definitions[z]['kind']=='set' and surface_objects.get(z) in props for z in definitions),'base set contains duplicate prop surface; no whole-prop copy')
            units=[]
            for u in f['props']:
                o=u['ordinary']['declaration'];wait(o is not None,'missing exact prop source raster request')
                a=by_prop.get(o['id']);wait(a is not None,'missing exact ordinary prop raster copy')
                s=u['scope'];need(a['artifact']['kind']==OPR.KIND and a['scope_sha256']==u['scope_sha256'] and same(a['source'],s['source']) and same(a['output'],o) and same(a['request_set'],request_set_pin),'foreign prop copy source/clock/output scope')
                need(a['artifact']['sha256']==a['source_sha256'] and a['source_sha256']==s['source']['sha256'],'prop full-canvas copy bytes changed')
                d=a['measurements'];need(d['visible_pixels']>0 and PC.hx(d['decoded_bgra_sha256']) and d['authority']=='TECHNICAL_EXACT_SOURCE_ALPHA_COPY_ONLY','missing exact measured isolated prop alpha')
                lid=u['logical'];need(lid not in layer and o['id'] not in prop_seen,'prop duplicate native use/role')
                layer[lid]=dict(id=lid,kind='prop',raster=dict(id=a['artifact']['id'],sha256=a['artifact']['sha256']),measurement=d,scope_sha256=u['scope_sha256']);prop_seen.add(o['id'])
                units.append(dict(logical_id=lid,source=s['source'],ordinary=u['ordinary']['constraints'],holds=sorted(set(u['holds']+u['ordinary']['holds']))))
            order,holds=PR.topo(order0,units);wait(order is not None and not holds,'ordinary prop rank/held grip overlap unresolved: '+str(holds)[:160])
            need(set(order)==set(layer),'ordinary whole-prop ledger layer roster differs')
            out[r].append(dict(clock=clock,show=b['show'],layers=[layer[k] for k in order],order=order))
    need(not req_frames and base_seen==set(base_rows) and prop_seen==set(by_prop),'unused or missing exact current base/prop use')
    return dict(format=FORMAT,version=RULES,request=request_pin,prop_requests=request_set_pin,inputs=q['inputs'],size=q['size'],rates=out,
                base=base,base_measurements=base_rows,prop_measurements=sorted(prop_rows,key=lambda x:x['artifact']['id']),
                authority='EXACT_FUTURE_FULL_CANVAS_PROP_LEDGER_NO_RENDER_OR_VISUAL_APPROVAL',production_release=False)

def commands(q,F,ledger,requests,read_measurement):
    """Actual hybrid2 command compilation from exact verified ledger.
    Pure numerical control callback cannot grant any live authority."""
    need(same(ledger,combine(q,F,requests,ledger['request'],ledger['prop_requests'],ledger['base'],ledger['base_measurements'],ledger['prop_measurements'])),'edited prop-aware full layer ledger')
    scenes={}
    for r,frames in ledger['rates'].items():
        slots=[];indices={};rows=[]
        for f in frames:
            row=[]
            for z in f['layers']:
                ref=z['raster'];d=read_measurement(ref);want=z['measurement']
                need(d['decoded_bgra_sha256']==want['decoded_bgra_sha256'] and d['visible_pixels']==want['visible_pixels'],'actual renderer source bytes/alpha differ from independently measured ledger')
                if z['kind']=='background':need(d['opaque'],'actual background transparent')
                rid=ref['id']
                if d['visible_pixels']:
                    if rid not in indices:indices[rid]=len(slots)+1;slots.append(rid)
                    row.extend([1,indices[rid],960,540,0,0,1,0,1,0])
            need(row,'empty actual prop-aware frame');rows.append(' '.join(map(str,row)))
        scenes[r]=(slots,rows)
    return scenes

def compile_scene(q,F,ledger,requests,read):
    """Future signed scene compiler only, no launch."""
    MA.active('ordinary-prop-scene','ordinary-prop-render-candidate','ordinary-prop-render-readback')
    w,h=q['size'];need(type(w) is int and type(h) is int and 16<=w<=3840 and w*9==h*16,'bounded exact hybrid2 canvas')
    cache={};total=0;measures={}
    def readme(ref):
        nonlocal total
        rid=ref['id']
        if rid not in cache:
            raw=read(ref);need(W.sha(raw)==ref['sha256'],'actual source raster bytes changed')
            total+=len(raw);need(total<=BS.MAX_BYTES and len(cache)<BS.MAX_IMAGES,'bounded actual prop scene asset budget')
            arr=RPV.decode_image(raw,q['size'],'raster');d=measurement(arr);cache[rid]=(ref['sha256'],raw,d['visible_pixels'],d['opaque']);measures[rid]=d
        need(cache[rid][0]==ref['sha256'],'raster reused with inconsistent hash')
        return measures[rid]
    scenes=commands(q,F,ledger,requests,readme);return scenes,cache

def declaration(id):
    need(PC.AD.ident(id),'invalid ordinary prop ledger ID');return dict(id=id,kind=KIND,path=id+'/ordinary-prop-ledger.json')
def empty_scope(project,q,F,work,scope,requests,refs,physics):
    """Replay empty work on every clock. An offscreen prop still counts."""
    need(project['render_mode']=='ordinary-prop' and project['fps']==[24,48,60]
         and set(q['rates'])=={'24','48','60'} and all(r['frames'] for r in q['rates'].values()),
         'complete ordinary all-rate request required for an empty prop roster')
    need(F['movement']['things']=={} and q['project']==project['name'],
         'foreign project or hidden native prop')
    need(physics['format']==PR.PW.PPP.FORMAT and physics['art']==physics['measurements']=={}
         and work['prop_role_roster']==work['inputs']['art']==work['rows']==work['holds']==[]
         and work['all_numeric_orders_known'] is True
         and not any(o['role']=='prop' for o in F['layout']['objects']),
         'current physics, source layout and prop work must prove no props')
    for k,v in [('stage','stage'),('actor_tracks','tracks'),('motion','motion'),('camera','camera')]:
        need(same(physics['roles'][k],work['inputs'][v]),'wrong physics source for '+k)
    need(all(f['units']==f['holds']==[] for f in scope['frames'])
         and requests['declarations']==[] and all(
             f['props']==f['ordinary_holds']==f['ordinary_deferred_auxiliary']==[]
             for f in requests['frames']), 'unresolved prop scope, art or raster work')
    need(same(requests,PR.project_plan(project,work,scope,q,F,refs)),
         'changed or incomplete all-rate empty prop evidence')


def require_empty(m,c,rec,qi,pi,wi,li,q,F,req):
    """Require exact work and layer scope as direct parents and recheck
    their independent current witnesses before accepting an empty use set.
    """
    from gateset import witness_rows
    from policy import POLICY
    def pinned(i):
        return PC.pin(rec[i][1])
    def current(i,gate,expected):
        a=rec[i][1]
        rows=witness_rows(m,i,a['version'],a['fp'],gate,POLICY['gates'][a['kind']][gate])
        wait(rows and [(r['rule'],r['verdict']) for r in rows]==[(r,'PASS') for r in expected],
             'current independent '+gate+' evidence required for empty prop scope')
    def parents(i,ids):
        actual=PC.selected(rec[i][1])
        need(len(actual)==len(ids) and set(actual)==set(ids),'foreign empty prop proof parent')
    parents(pi,[qi,wi,li])
    parents(li,[qi,wi])
    current(wi,'prop-render-work',['PRW-01','PRW-02'])
    current(li,'prop-layer-scope',['PLS-01'])
    current(pi,'prop-raster-requests',['PRRS-01'])
    work=RPV.jd(rec,wi)
    inputs=work['inputs']
    slots={k:inputs[k]['id'] for k in ('layout','physics','stage','tracks')}
    parents(wi,[qi,*slots.values()])
    need(all(same(inputs[k],pinned(i)) for k,i in slots.items())
         and slots['physics'] in m._all_upstream(qi),'foreign current physics or prop work')
    current(slots['physics'],'production',['PPP-01'])
    physics=RPV.jd(rec,slots['physics'])
    layout=RPV.jd(rec,slots['layout'])
    stage=RPV.jd(rec,slots['stage'])
    tracks=RPV.jd(rec,slots['tracks'])
    want=PR.PW.plan(stage,F['movement'],F['camera'],F['xsheet'],F['layerplan'],
                    tracks,layout,[],{},inputs)
    need(same(work,want),'stale source prop geometry or native role roster')
    refs=dict(request=pinned(qi),work=pinned(wi),layer_scope=pinned(li))
    empty_scope(c.project,q,dict(F,layout=layout),work,RPV.jd(rec,li),req,refs,physics)


def derive(m,c,rec,selected,guards):
    MA.active(MODE);roles={k:[i for i in selected if rec[i][1]['kind']==k] for k in ('renderrequest',PR.KIND,'bloodshot-raster',OPR.KIND)}
    if not roles[OPR.KIND]:
        for kind in (PR.PW.KIND,PR.PLS.KIND):
            roles[kind]=[i for i in selected if rec[i][1]['kind']==kind]
            need(len(roles[kind])==1,'missing independent empty prop work or layer scope')
    need(len(roles['renderrequest'])==len(roles[PR.KIND])==1 and roles['bloodshot-raster']
         and len(selected)==len(set(selected)) and set(selected)=={i for v in roles.values() for i in v},
         'exact selected request/prop request set/base rasters and prop evidence required')
    PC.approved(c,m,[*selected,*guards]);qi,q,F=NW.request_scope(m,c,rec,selected);pi=roles[PR.KIND][0];req=RPV.jd(rec,pi)
    need(qi in PC.selected(rec[pi][1]) and req['inputs']['request']==PC.pin(rec[qi][1]),'foreign current ordinary prop request set')
    if not roles[OPR.KIND]:
        require_empty(m,c,rec,qi,pi,roles[PR.PW.KIND][0],roles[PR.PLS.KIND][0],q,F,req)
    bases={};specs=[];cache={}
    for i in roles['bloodshot-raster']:
        NRS.raster_scope(m,c.project,i);a=rec[i][1];ss=NW.derive_recipe(m,c,rec,PC.selected(a),qi,q,F,cache)
        need(a['id']==ss['id'] and ss['parents']==[PC.pin(rec[j][1]) for j in PC.selected(a)],'stale actual native base raster recipe')
        z=ss['recipe']['source'];src=z['cel'] if z['kind']=='part' else z['plate'] if z['kind']=='background' else z['auxiliary_paint']
        source=RPV.decode_image(RPV.stable(rec,src['id'],RPV.P.MAX_PNG),q['size'],'plate' if z['kind']=='background' else 'raster')
        arr=RPV.decode_image(RPV.stable(rec,i,RPV.P.MAX_PNG),q['size'],'raster')
        need(np.array_equal(arr,RM.pixels(ss['recipe'],source,q['size'])),'actual native base raster differs from independently approved source recipe')
        bases[i]=dict(artifact=PC.pin(a),measurement=measurement(arr));specs.append((ss,a))
    base,_=NW.ledger_recipe(q,F,specs)
    from gateset import Ctx
    props=[OPR.inspect(Ctx(c.root,c.project,rec[i][0],m=m,id=i)) for i in roles[OPR.KIND]]
    return combine(q,F,req,PC.pin(rec[qi][1]),PC.pin(rec[pi][1]),base,bases,props)
def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed current media-only prop ledger stage required')
    MA.active(MODE);MA.require(m,project,MODE,declared);need(declared==declaration(declared['id']),'wrong typed ordinary prop ledger declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'prop ledger changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def f(v,msg,rule='OPL-01'):
        return dict(rule=rule,verdict=v,entity=c.id,unit='prop-native-ledger',shot='all',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=msg,expected='complete independently current whole-prop/base ledger and actual ordered source rasters; separate independent visual/readback authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        MA.active(MODE);HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE)
        m,ctx,rec=CW.selected_tree(c.m,c.root,c.project,PC.selected(a),PC.guarded(a));d=derive(m,ctx,rec,PC.selected(a),PC.guarded(a))
        need(Path(c.file).resolve()==m.file(c.id).resolve() and W.sha(Path(c.file).read_bytes())==a['sha256'] and same(d,CEL.read(c.file)),'edited or stale actual whole-prop ledger')
        CW.snapshot_same(m,ctx,rec,PC.selected(a),PC.guarded(a))
        return [f('PASS','complete actual exact prop/base pixels and constrained layer order; downstream post-candidate OPL-02 remains mandatory')]
    except (PC.Hold,MA.Refused,HA.Hold) as e:return [f('NEEDS REVIEW',str(e)[:250])]
    except (Exception,SystemExit) as e:return [f('FAIL',str(e)[:250])]
REGISTRY=[dict(id=r,family='prop-render',department='render',purpose=p,applies_to=['prop','frame','layer'],checker=WORKER+':gate',inputs=['renderrequest',PR.KIND,'bloodshot-raster',OPR.KIND],unit='prop-native-ledger',tolerance='exact native source pixels and physically constrained order',tolerance_source='current native request and independently source-approved images',severity='blocking',controls=['f_ordinary_prop_consumer:test_complete_order_and_native_commands'],faults=['f_ordinary_prop_consumer:test_wrong_alpha_or_stale_source','f_ordinary_prop_consumer:test_nonempty_aux_and_missing_prop','f_ordinary_prop_consumer:test_no_media_scope']) for r,p in [('OPL-01','exact whole-prop and existing base scene ledger')]]

SCENE_MODE='ordinary-prop-scene'
def scene_declaration(id):
    need(PC.AD.ident(id),'invalid prop scene declaration ID');return dict(id=id,kind=SCENE_MODE,path=id+'/ordinary-prop-scene.json')
def prepare_scene(m,root,project,selected,guards,declared,*,approved_media=False):
    """Actual future renderer command preparation, no scene writes/launch.
    An exact current technical source ledger PASS is mandatory. Final
    independent actual assembled OPL-02 is downstream of the candidate,
    never an impossible pre-render output dependency.
    """
    need(approved_media is True,'explicit signed prop scene media scope required')
    MA.active(SCENE_MODE,'ordinary-prop-render-candidate','ordinary-prop-render-readback');MA.require(m,project,SCENE_MODE,declared)
    need(declared==scene_declaration(declared['id']),'wrong exact prop scene preparation scope')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);by={rec[i][1]['kind']:i for i in selected}
    need(len(selected)==3 and set(by)=={'renderrequest',PR.KIND,KIND},'exact current request/prop raster request/ordinary prop ledger required')
    qi,pi,li=(by[k] for k in ('renderrequest',PR.KIND,KIND))
    PC.approved(c,live,[*selected,*guards])
    from gateset import witness_rows
    rv=RULES;la=rec[li][1];rows=witness_rows(live,li,la['version'],la['fp'],'prop-layer-ledger',rv)
    wait(rows and all(z['verdict']=='PASS' for z in rows) and any(z['rule']=='OPL-01' and z['evidence']['kind']=='measured' for z in rows),'actual independently current technical prop source layer ledger unavailable')
    q=RPV.jd(rec,qi);req=RPV.jd(rec,pi);d=RPV.jd(rec,li)
    need(d['request']==PC.pin(rec[qi][1]) and d['prop_requests']==PC.pin(rec[pi][1]) and {qi,pi}<=set(PC.selected(la)),'foreign current prop ledger request')
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in NW.RQ.ROLES}
    allowed={i for i in PC.selected(la) if rec[i][1]['kind'] in ('bloodshot-raster',OPR.KIND)};used=set()
    def read(ref):
        i=ref['id'];need(i in allowed and rec[i][1]['sha256']==ref['sha256'],'raster not exact selected prop/base ledger input')
        PC.approved(c,live,[i]);used.add(i);return RPV.stable(rec,i,RPV.P.MAX_PNG)
    scenes,cache=BS.plan(q,F,d,read,prop_requests=req);need(used==allowed,'unused selected prop/base raster')
    CW.snapshot_same(live,c,rec,selected,guards)
    return scenes,cache
