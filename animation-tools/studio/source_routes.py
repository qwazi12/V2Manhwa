"""Lazy registered source/design route adapters; avoid legacy import cycle."""
from pathlib import Path
from world import state_gate as WG
from motion import worker as W
CSR_RULE='chapter-source-record-1'
DJ_RULE='design-job-set-10'
DAJ_RULE='design-art-jobs-3'
DAC_RULE='design-art-candidate-set-2'
DRS_RULE='design-return-source-1'
DAR_RULE='design-raw-provenance-1'
DCP_RULE='design-art-candidate-pack-1'
PLAN_RULE='chapter-plan-source-record-1'
OSR_RULE='original-story-source-record-2'
ODI_RULE='original-design-intent-3'
ODI_OWNER='original-design-authority'
ODI_OWNER_RULE='owner-original-design-intent-1'
CDO_RULE='character-design-observation-5'
CDR_RULE='character-sheet-recipe-5'
CDA_RULE='candidate-design-adoption-4'
C2P_RULE='c2-unsigned-package-1'
NCR_RULE='native-character-reuse-2'
HCR_RULE='historical-character-readoption-jobs-2'
HCA_RULE='historical-character-archive-3'
HCO_RULE='historical-character-asset-observation-1'
HCG_RULE='historical-current-component-geometry-1'
HCC_RULE='historical-character-asset-candidate-1'
NAV_RULE='navigation-proposal-record-1'
AWO_RULE='articulation-work-orders-1'
AAJ_RULE='articulation-assembly-jobs-2'
APE_RULE='articulation-pose-evidence-2'
AOX_RULE='articulation-observer-acquisition-1'
AOX_MASK_RULE='articulation-visible-acquisition-1'
AOX_RESPONSE_RULE='articulation-response-acquisition-1'
AOJ_RULE='articulation-observer-job-2'
AOR_RULE='articulation-observer-return-1'
AAP_RULE='articulation-amodal-proof-2'
AMI_SOURCE_RULE='articulation-amodal-intake-source-2'
AMI_MASK_RULE='articulation-amodal-intake-mask-1'
AMI_PACKET_REVIEW='independent-amodal-packet-review'
AMI_PACKET_REVIEW_RULE='independent-amodal-packet-review-1'
AOB_RULE='articulation-pose-observation-1'
AMODAL_REVIEW='independent-amodal-review'
AMODAL_REVIEW_RULE='independent-amodal-review-1'
PCL_RULE='articulation-component-calibration-2'
PRP_RULE='articulation-pose-raster-plan-1'
PRR_RULE='articulation-pose-raster-1'
C2M_RULE='c2-metadata-1'
C2SIG_RULE='c2-sheet-signature-1'
C2_DESIGN_OWNER='c2-design-owner'
C2_DESIGN_OWNER_RULE='owner-c2-design-1'
C2_SHEET_OWNER='c2-sheet-owner'
C2_SHEET_OWNER_RULE='owner-c2-sheet-1'
DVM_RULE='design-view-materialized-2'
CCO_RULE='component-art-observation-2'
CCR_RULE='component-catalog-recipe-1'
CCM_RULE='component-materialized-2'
CCV_RULE='multiview-component-catalog-1'
CCL_RULE='approved-multiview-asset-pack-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def csr_gate(c):
    from series import chapter_source_record as CSR
    need(CSR.RULES==CSR_RULE,'chapter source rule drift')
    return CSR.gate(c)
def design_gate(c):
    from assets import design_jobs as DJ
    need(DJ.RULES==DJ_RULE,'design jobs rule drift')
    return DJ.gate(c)
def design_art_gate(c):
    from assets import design_dispatch as DA
    need(DA.RULES==DAJ_RULE,'design art job rule drift')
    return DA.gate(c)
def design_candidate_gate(c):
    from assets import design_dispatch as DA
    need(DA.RETURN_RULES==DAC_RULE,'design candidate rule drift')
    return DA.return_gate(c)
def design_return_source_gate(c):
    from assets import design_returns as DR
    need(DR.SOURCE_RULES==DRS_RULE,'design return source rule drift')
    return DR.source_gate(c)
def design_raw_gate(c):
    from assets import design_returns as DR
    need(DR.RULES==DAR_RULE,'design raw rule drift')
    return DR.raw_gate(c)
def design_candidate_pack_gate(c):
    from assets import design_returns as DR
    need(DR.PACK_FORMAT==DCP_RULE,'design pack rule drift')
    return DR.pack_gate(c)
def original_design_intent_gate(c):
    from assets import original_authoring as OA
    need((OA.RULES,OA.OWNER_GATE,OA.OWNER_RULE)==(ODI_RULE,ODI_OWNER,ODI_OWNER_RULE),'original authoring rule drift')
    return OA.gate(c)
def original_source_gate(c):
    from series import original_source_record as OS
    need(OS.RULES==OSR_RULE,'original source rule drift')
    return OS.gate(c)
def component_observation_gate(c):
    from assets import component_catalog as CC
    need(CC.OBS_RULE==CCO_RULE,'component observation rule drift')
    return CC.observation_gate(c)
def component_recipe_gate(c):
    from assets import component_catalog as CC
    need(CC.RECIPE==CCR_RULE,'component recipe rule drift')
    return CC.recipe_gate(c)
def component_materialized_gate(c):
    from assets import component_catalog as CC
    need(CC.MAT_RULE==CCM_RULE,'component materialization rule drift')
    return CC.materialized_gate(c)
def component_multiview_gate(c):
    from assets import component_catalog as CC
    need(CC.MULTI==CCV_RULE,'multiview component rule drift')
    return CC.multiview_gate(c)
def component_link_gate(c):
    from assets import component_catalog as CC
    need(CC.LINK==CCL_RULE,'multiview link rule drift')
    return CC.link_gate(c)
def design_observation_gate(c):
    from assets import design_adoption as DA
    need(DA.OBS_RULES==CDO_RULE,'design observation rule drift')
    return DA.observation_gate(c)
def design_recipe_gate(c):
    from assets import design_adoption as DA
    need(DA.RECIPE_RULES==CDR_RULE,'design recipe rule drift')
    return DA.recipe_gate(c)
def design_view_materialized_gate(c):
    from assets import design_view_materialization as DVM
    need(DVM.RULES==DVM_RULE,'materialized design view rule drift')
    return DVM.gate(c)
def design_adoption_gate(c):
    from assets import design_adoption as DA
    need(DA.ADOPT_RULES==CDA_RULE,'design adoption rule drift')
    return DA.adoption_gate(c)
def chapter_plan(c):
    def row(v,msg,kind='measured'):
        a=c.m.d['artifacts'][c.id];return dict(rule='CPS-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact selected chapter package + current signed original source replay record; no detached historical permission',evidence=dict(kind=kind,source='actual current registered source/package/plan ancestry and independent chapter permission replay',checker='studio/source_routes.py',checker_version=PLAN_RULE,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];parents=[ref['id'] for ref in a['parents']]
        packages=[];records=[]
        for i in parents:
            b,p=S[i]
            if b['kind']=='chapter-source-record':records.append(i)
            if b['kind']!='data':continue
            try:d=W.exact_json(Path(p).read_bytes(),'source document')
            except (ValueError,TypeError,UnicodeError):continue
            if isinstance(d,dict) and d.get('format')=='chapter-reader-package-1':packages.append(i)
        if not packages and not records:return []
        need(len(packages)==1,'missing or ambiguous exact selected chapter package')
        if not records:
            return [row('NEEDS REVIEW' if a['draft'] else 'FAIL','chapter plan lacks current exact independently verified source replay record','declared' if a['draft'] else 'measured')]
        need(len(records)==1,'ambiguous selected source replay record')
        pi=packages[0];ri=records[0];need(a['draft'] or not S[ri][0].get('draft'),'non-draft plan cannot use draft source replay');d=WG.read(S[ri][1]);b,p=S[pi];want=dict(id=pi,version=b['version'],fingerprint=b['fp'],sha256=b['sha256'])
        need(d.get('package')==want,'chapter source replay record selects another package or a stale version')
        need(pi in {q['id'] for q in S[ri][0]['parents']},'chapter source replay has no exact direct package')
        from gateset import Ctx
        rr=csr_gate(Ctx(c.root,c.project,m.file(ri),m=m,id=ri))
        need(rr and all(f['verdict']=='PASS' for f in rr),'current signed source replay failed; cannot reuse historical authorization')
        need(WG.snapshot(c)[1]==S,'source replay lineage changed')
        return [row('PASS','exact selected chapter package and independent current original signed source replay matched; no semantic approval')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def plan_gate(c):
    from studio import chapter_scene_ordinary as Q
    if Q.applies(c,Q.PLAN):return Q.gate(c)
    from studio import scene_ordinary_plan as SOP
    if SOP.applies(c):return SOP.gate(c)
    from narration import timing_record as NTR
    from studio import plan_compilation as AP
    return NTR.plan_gate(c)+chapter_plan(c)+AP.gate(c)
REGISTRY=[dict(id='CPS-01',family='chapter-plan-source-record',purpose='require exact direct chapter source and current source replay for native plan',applies_to=['studio'],inputs=['plan-2','chapter-reader-package-1','chapter-source-record-1'],unit='item',tolerance='exact selected source package version fingerprint hash plus live source permit',tolerance_source='current signed authority source replay',department='intake',severity='blocking',checker='studio/source_routes.py:chapter_plan',controls=['source_routes:test_current_signed_record_exact_plan'],faults=['source_routes:test_missing_or_foreign_record']) ]

def c2_package_gate(c):
    from assets import c2_package as C2P
    need(C2P.RULES==C2P_RULE,'C2 package rule drift')
    return C2P.gate(c)

def c2_metadata_gate(c):
    from assets import c2_metadata as CM
    need(CM.RULES==C2M_RULE and CM.SIG_RULES==C2SIG_RULE,'C2 metadata rule drift')
    return CM.gate(c)

def articulation_orders_gate(c):
    from assets import rig_successors as RS
    need(RS.ORDER_RULES==AWO_RULE,'articulation order rule drift')
    return RS.order_gate(c)


def articulation_assembly_jobs_gate(c):
    from assets import articulation_pipeline as AP
    need(AP.JOBS_RULES==AAJ_RULE,'articulation assembly job rule drift')
    return AP.jobs_gate(c)

def articulation_pose_evidence_gate(c):
    from assets import articulation_pipeline as AP
    need(AP.EV_RULES==APE_RULE,'articulation pose evidence rule drift')
    return AP.pose_gate(c)

def navigation_proposal_gate(c):
    from motion import navigation_record as NAV
    need(NAV.RULES==NAV_RULE,'navigation proposal rule drift')
    return NAV.gate(c)


def articulation_raster_gate(c):
    from assets import articulation_raster as PR
    need(PR.CAL_RULE==PCL_RULE and PR.PLAN_RULE==PRP_RULE and PR.RULES==PRR_RULE,'pose raster rule drift')
    return PR.gate(c)


def articulation_observer_gate(c):
    from assets import articulation_observer as AO
    need(AO.JOB_RULE==AOJ_RULE and AO.RETURN_RULE==AOR_RULE and AO.AMODAL_RULE==AAP_RULE and AO.OBS_RULE==AOB_RULE,'independent pose observation rule drift')
    return AO.gate(c)

def native_character_reuse_gate(c):
    from assets import native_character_reuse as NCR
    need(NCR.RULES==NCR_RULE,'native character reuse rule drift')
    return NCR.gate(c)


def articulation_acquisition_gate(c):
    from assets import articulation_acquisition as ACQ
    need(ACQ.FORMAT==AOX_RULE and ACQ.MASK_RULE==AOX_MASK_RULE and ACQ.RESPONSE_RULE==AOX_RESPONSE_RULE,'independent pose acquisition rule drift')
    return ACQ.gate(c)


def articulation_amodal_intake_gate(c):
    from assets import articulation_amodal_intake as AMI
    need(AMI.SOURCE_RULE==AMI_SOURCE_RULE and AMI.MASK_RULE==AMI_MASK_RULE and AMI.PACKET_REVIEW==AMI_PACKET_REVIEW and AMI.PACKET_REVIEW_RULE==AMI_PACKET_REVIEW_RULE,'independent amodal intake rule drift')
    return AMI.gate(c)


def historical_character_archive_gate(c):
    from assets import historical_character_archive as HCA
    need(HCA.RULES==HCA_RULE and HCA.CANDIDATE_RULE==HCC_RULE,'historical character archive rule drift')
    return HCA.gate(c)


def historical_character_readoption_gate(c):
    from assets import historical_character_readoption as HCR
    need(HCR.RULES==HCR_RULE,'historical re-adoption job rule drift')
    return HCR.gate(c)


def historical_character_observation_gate(c):
    from assets import historical_character_observation as HCO
    need(HCO.IND_RULE==HCO_RULE and HCO.GEOM_RULE==HCG_RULE,'historical observation rule drift')
    return HCO.gate(c)
