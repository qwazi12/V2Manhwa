"""Distinct prop-candidate visual-only lossless clip. Future signed media mode.
Never substitutes for actor, scene, semantic or release review."""
from fractions import Fraction
from pathlib import Path
from film import visual_video as V
from finish import production_cels as PC,production_cel_worker as CW
from render import ordinary_prop_proof as PP,ordinary_prop_amodal as OPA,ordinary_prop_runtime as RT,ordinary_prop_scene_bridge as B,raster_provenance as RPV
from studio import media_authority as MA
from assets import historical_character_archive as HA
import tempfile,time,shutil
MODE='ordinary-prop-visual-video';RULES='ordinary-prop-visual-video-1';WORKER='film/ordinary_prop_visual_video.py'
need=PC.need

def declaration(o):
    need(set(o)=={'id','kind','path','fps'} and o['kind']==MODE and type(o['fps']) is int and o['fps'] in (24,48,60) and o['path']==f"prop-visual-{o['fps']}.mov" and PC.AD.ident(o['id']),'exact distinct prop visual declaration');return o

def roster(C,M,S,Q,rate):
    _,expected=V.FIN.clock_records(M,S,Q,rate);size=Q['size'];N=len(expected)
    need(0<N<=V.MAX_FRAMES and C.get('kind')==PP.CANDIDATE and C.get('format')==PP.RULES and C.get('authority')=='ACTUAL_ISOLATED_PROP_CANDIDATE_NOT_VISUAL_OR_RELEASE' and C.get('size')==size and set(C['rates'])==set(Q['rates'])=={'24','48','60'},'foreign prop candidate roster')
    rows=C['rates'][str(rate)];need(len(rows)==N,'missing/extra exact prop candidate frames')
    for row,(n,i,s) in zip(rows,expected):
        t=Fraction(n,rate);need(type(row['n']) is int and type(row['i']) is int and (row['n'],row['i'],row['shot'])==(n,i,s) and row['path']==f'{rate}/f{n}.png' and row['time']==[t.numerator,t.denominator] and row['t_ns']==n*10**9//rate and [row['width'],row['height']]==size and PC.hx(row['image_sha256']) and PC.hx(row['decoded_bgr_sha256']),'foreign prop candidate frame or clock')
    return size,rows

def scope(c,m,rec,selected,guards,rate):
    MA.active(MODE);by=RT.exact_roles(rec,selected,(PP.CANDIDATE,'motion','shot-plan',OPA.ALL));ci,mi,si,oi=(by[k] for k in (PP.CANDIDATE,'motion','shot-plan',OPA.ALL))
    PC.approved(c,m,[*selected,*guards]);HA.require_read_scope(m,c.project,oi,OPA.WORKER,OPA.ALL);B.live_gate(m,rec,oi,'prop-amodal',OPA.RULES,['OPA-04','OPL-02'])
    C,_=RT.read_current(c,m,rec,ci);O=RPV.jd(rec,oi);need(O['candidate']==PC.pin(rec[ci][1]) and not O['holds'] and O['force_proof'],'current independently measured prop scope missing')
    qi=C['request']['id'];need(qi in PC.selected(rec[ci][1]) and C['request']==PC.pin(rec[qi][1]),'foreign prop request lineage')
    Q=RPV.jd(rec,qi);need(Q['inputs']['movement']['id']==mi and mi in PC.selected(rec[si][1]),'foreign motion or shot lineage')
    size,rows=roster(C,RPV.jd(rec,mi),RPV.jd(rec,si),Q,rate);folder=rec[ci][0].parent/str(rate)
    need(folder.resolve()==folder and {p.name for p in folder.iterdir()}=={f'f{n}.png' for n in range(len(rows))},'foreign prop candidate files');return size,rows,folder

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False,timeout=1800):
    need(approved_media is True,'explicit signed private prop video media scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    d=declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    size,rows,folder=scope(c,live,rec,selected,guards,d['fps']);tools=V.active_tools(MODE);deadline=time.monotonic()+min(timeout,1800);out=V.MC.target(p,d)
    with tempfile.TemporaryDirectory() as tmp:
        private=Path(tmp).resolve();frames=private/'frames';frames.mkdir()
        for row in rows:(frames/f"f{row['n']}.png").write_bytes(V.source(folder,row,size))
        movie=private/'clip.mov';V.isolated(V.command(tools['ffmpeg']['path'],frames,d['fps'],movie),private,tools,deadline,mode=MODE)
        identity=V.readback(private,movie,tools,d['fps'],size,rows,deadline,mode=MODE)
        CW.snapshot_same(live,c,rec,selected,guards);MA.active(MODE)
        for row in rows:V.source(folder,row,size)
        with out.open('xb') as dst,movie.open('rb') as src:shutil.copyfileobj(src,dst)
    V.MC.assert_only(p,out);need(V.MC.MW._file_identity(out)==identity,'published prop visual clip differs')
    return V.MC.result(MODE,rec,selected,guards,d,identity)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):
        return dict(rule='PVV-01',verdict=v,entity=c.id,unit='frames',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='exact independent actual prop candidate decoded RGB and native timestamps, no audio or semantic approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        MA.active(MODE);HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE)
        hits=[s for s in c.project['stages'] if len(s.get('makes',[]))==1 and s['makes'][0]['id']==c.id]
        need(len(hits)==1 and hits[0].get('run')==['{py}',WORKER,MODE] and not hits[0].get('diagnostic'),'exact signed distinct prop visual stage')
        d=declaration(hits[0]['makes'][0]);rec=PC.exact(c.m,c,c.id);selected=[i for i in PC.selected(a) if rec[i][1]['kind']!='code'];guards=PC.guarded(a);size,rows,folder=scope(c,c.m,rec,selected,guards,d['fps'])
        tools=V.active_tools(MODE)
        for z in rows:V.source(folder,z,size)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp).resolve();movie=p/'clip.mov';need(V.MC.MW._file_identity(c.file)['sha256']==a['sha256'],'actual registered prop clip differs')
            shutil.copyfile(c.file,movie);need(V.MC.MW._file_identity(movie)['sha256']==a['sha256'],'actual private clip changed')
            V.readback(p,movie,tools,d['fps'],size,rows,time.monotonic()+1800,mode=MODE)
        need(PC.exact(c.m,c,c.id)==rec,'current prop visual closure changed');return [row('PASS','all independently decoded RGB/PTS prop clip frames match')]
    except Exception as e:return [row('NEEDS REVIEW' if isinstance(e,PC.Hold) or 'authorized' in str(e) else 'FAIL',e)]

REGISTRY=[dict(id='PVV-01',family='ordinary-prop-video',department='final',purpose='actual independent visual-only native RGB and exact clock readback of current distinct prop candidate',applies_to=['studio'],inputs=['ordinary-prop-render-candidate','motion','shot-plan','ordinary-prop-amodal-complete'],unit='frames',tolerance='exact current decoded RGB/PTS frame roster; no audio or semantic approval',tolerance_source='actual current candidate and pinned independent codec/inspection scope',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual authorized prop visual media/codec/backend not enrolled',faults=['f_ordinary_prop_scene_bridge:test_visual_roster_clock_and_foreign','f_ordinary_prop_scene_bridge:test_no_source_read'])]
