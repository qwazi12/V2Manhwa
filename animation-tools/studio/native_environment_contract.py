"""Source-bound native environment production roles. One shared transport,
no implicit dispatch, no generated source permission or live enrollment."""
WORKER='world/environment_art_jobs.py';RET='world/environment_art_returns.py'
MODES={'environment-art-intent-request':'environment-art-intent-request','environment-art-dispatch-intent':'environment-art-dispatch-intent','background-layout-authoring-request':'background-layout-authoring-request','background-layout-authoring-result':'background-layout-authoring-result','background-layout':'background-layout-adopt','environment-art-work-orders':'environment-art-work-orders','environment-art-jobs':'design-art-jobs','environment-art-observation':'environment-art-observation','background-plates':'environment-plate-materialize','environment-props':'environment-prop-materialize','background-catalog':'environment-plate-catalog','environment-return-bytes':'design-art-return-bytes','environment-raw':'design-art-raw','environment-batch':'design-candidate-batch','environment-pack':'design-candidate-pack'}
def counts(*k):
    from collections import Counter
    return dict(Counter(k))
def build(r,source_mode,tools,*,supplied=False):
    def v(n,k,**kw):return r(n,'background',k,**kw)
    def t(n,k,**kw):return v('environment-'+n,k,**kw)
    request=v('background-layout-authoring-request','background-layout-authoring-request',direct=('source-normalized','character-source-context','plan','stage','motion','camera','picture','world-directives'),workers=('world/native_layout_authoring.py',),exact_parents=counts('story-source','original-story-source-record' if source_mode=='typed-text' else 'chapter-source-record','plan-2','stage','motion','camera','picture-plan','world-directives'))
    result=v('background-layout-authoring-result','background-layout-authoring-result',direct=(request,),workers=('world/native_layout_authoring.py',),exact_parents=counts('background-layout-authoring-request'))
    v('background-layout','background-layout',direct=('motion','camera','picture',request,result),anc=('world-directives',),workers=(WORKER,),exact_parents=counts('motion','camera','picture-plan','background-layout-authoring-request','background-layout-authoring-result'))
    work=t('art-work-orders','environment-art-work-orders',direct=('background-layout','motion','camera','picture','stage','actor-tracks',result),workers=(WORKER,),exact_parents=counts('background-layout','motion','camera','picture-plan','stage','actor-state-tracks','background-layout-authoring-result'))
    # Supplied background procurement never requires a provider. Retain
    # optional independently authorized provider work for observed props only.
    if supplied:
        original=v
        def v(n,k,**kw):
            kw['optional']=True;return original(n,k,**kw)
    command=t('tool-provider-command','provider-command')
    model=t('tool-provider-model','provider-model')
    design_tools=tuple(x for x in tools if x in ('art-provider-executable','art-provider-config'))+(command,model)
    intent_req=t('art-intent-request','environment-art-intent-request',direct=(work,*design_tools),workers=('world/native_environment_intent.py',),exact_parents=counts('environment-art-work-orders','provider-executable','provider-config','provider-command','provider-model'))
    intent=t('art-dispatch-intent','environment-art-dispatch-intent',direct=(intent_req,),many=True,workers=('world/native_environment_intent.py',),exact_parents=counts('environment-art-intent-request'))
    # All source refs are exact existing authorized normalized story/panel
    # analysis ancestry selected by the actual work-order worker. No new
    # generic evidence root is introduced for the native layout.
    jobs=t('art-jobs','design-art-job-set',direct=(work,),any_=(intent,),anc=('background-layout',),many=True,workers=('assets/design_dispatch.py',))
    pr=t('provider-request','provider-request',direct=(work,*design_tools),any_=(jobs,intent),many=True)
    ex=t('executor','provider-executor-attestation',any_anc=(pr,),many=True)
    ready=t('studio-readiness','studio-readiness',any_anc=(ex,),many=True)
    budget=t('budget','provider-budget',any_=(pr,),many=True,exact_parents=counts('provider-request'))
    attests=tuple(t(k,k,many=True) for k in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'))
    flight=t('preflight','provider-preflight',any_=(pr,*attests),many=True,exact_parents=counts('provider-request','provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'))
    readiness=t('readiness','provider-readiness',any_=(pr,ready),many=True,exact_parents=counts('provider-request','studio-readiness'))
    led=t('ledger','provider-ledger',any_=(pr,budget),many=True)
    auth=t('authorization','art-execution-authorization',any_=(jobs,pr,budget,flight,readiness,led),any_anc=(ex,),many=True,workers=('finish/art_execution.py',),exact_parents=counts('design-art-job-set','provider-request','provider-budget','provider-preflight','provider-readiness','provider-ledger'))
    start=t('started','provider-process-start-attestation',any_=(auth,ex),many=True,workers=('studio/art_executor_runtime.py',))
    content=t('terminal-content','provider-terminal-delivery-evidence',any_=(jobs,auth),any_anc=(start,),many=True,exact_parents=counts('design-art-job-set','art-execution-authorization'))
    term=t('terminal','provider-terminal-attestation',any_=(auth,content),any_anc=(start,),many=True,exact_parents=counts('art-execution-authorization','provider-terminal-delivery-evidence'))
    bill=t('billing-record','provider-billing-record',any_=(auth,),many=True,exact_parents=counts('art-execution-authorization'))
    bs=t('billing-source','provider-charge-source',any_=(auth,pr,bill),many=True,exact_parents=counts('art-execution-authorization','provider-request','provider-billing-record'))
    charge=t('charge','provider-charge-attestation',any_=(auth,term,bs),many=True,exact_parents=counts('art-execution-authorization','provider-terminal-attestation','provider-charge-source'))
    settle=t('settlement','provider-settlement-attestation',any_=(auth,term,charge,content),many=True,exact_parents=counts('art-execution-authorization','provider-terminal-attestation','provider-charge-attestation','provider-terminal-delivery-evidence'))
    terminal=(auth,content,term,charge,settle)
    terminal_k=counts('design-art-job-set','art-execution-authorization','provider-terminal-delivery-evidence','provider-terminal-attestation','provider-charge-attestation','provider-settlement-attestation')
    source=t('return-bytes','design-art-return-bytes',any_=(jobs,*terminal),many=True,workers=('assets/design_returns.py',),exact_parents=terminal_k)
    raw=t('raw','design-art-raw',any_=(jobs,*terminal,source),many=True,workers=('assets/design_returns.py',),exact_parents={**terminal_k,'design-art-return-bytes':1})
    batch=t('batch','design-art-candidate-set',any_=(jobs,*terminal,raw),many=True,workers=('assets/design_returns.py',))
    pack=t('pack','design-art-candidate-pack',any_=(jobs,batch),many=True,workers=('assets/design_returns.py',))
    obs=t('art-observation','environment-art-observation',direct=(work,),any_=(jobs,pack,raw),many=True,workers=(RET,),exact_parents=counts('design-art-job-set','environment-art-work-orders','design-art-candidate-pack','design-art-raw'))
    common=('background-layout','motion','camera','picture')
    if not supplied:v('background-plates','plate',direct=common,any_=(obs,raw),many=True,workers=(RET,))
    t('props','environment-prop-rgba',direct=common,any_=(obs,raw),many=True,optional=True,workers=(RET,))
    if supplied:
        v=original
        supplied_roles(v,common,work)
    v('background-catalog','background-plate-catalog',direct=(*common,'background-plates',*(('supplied-background-donor-plate',) if supplied else ())),workers=(RET,))

# Separate original donor roster prevents artificial self-cycles. A target may
# be a same-view original or a reviewed cross-view projection. An original
# donor is itself one exact current native view in the catalog, used once;
# it cannot replace the remaining target catalogue or native view coverage.
def supplied_roles(v,common,work):
    from world import supplied_background_adoption as A,supplied_background_projection as P
    v(A.SOURCE,A.SOURCE,mode='supplied',many=True)
    v(A.REQUEST,A.REQUEST,direct=(work,),any_=(A.SOURCE,),many=True,workers=(A.WORKER,),exact_parents=counts(A.SOURCE,'environment-art-work-orders'))
    v(A.OBS,A.OBS,direct=(work,),any_=(A.REQUEST,A.SOURCE),many=True,workers=(A.WORKER,),exact_parents=counts(A.REQUEST,A.SOURCE,'environment-art-work-orders'))
    v(A.ADOPT,A.ADOPT,direct=(work,),any_=(A.REQUEST,A.SOURCE,A.OBS),many=True,workers=(A.WORKER,),exact_parents=counts(A.OBS,A.REQUEST,A.SOURCE,'environment-art-work-orders'))
    v('supplied-background-donor-plate','plate',direct=(*common,work),any_=(A.ADOPT,A.OBS,A.REQUEST,A.SOURCE),many=True,optional=True,workers=(A.WORKER,),exact_parents=counts(*A.PLATE_ROLES))
    v(P.REQUEST,P.REQUEST,direct=(work,),any_=('supplied-background-donor-plate',),many=True,optional=True,workers=(P.WORKER,),exact_parents=counts(*P.ROLES[P.REQUEST]))
    v(P.CANDIDATE,P.CANDIDATE,direct=(work,),any_=(P.REQUEST,'supplied-background-donor-plate'),many=True,optional=True,workers=(P.WORKER,),exact_parents=counts(*P.ROLES[P.CANDIDATE]))
    v(P.OBS,P.OBS,direct=(work,),any_=(P.CANDIDATE,P.REQUEST,'supplied-background-donor-plate'),many=True,optional=True,workers=(P.WORKER,),exact_parents=counts(*P.ROLES[P.OBS]))
    v('background-plates','plate',direct=(*common,work),many=True,workers=(A.WORKER,P.WORKER))

def supplied_coordinator(role):
    from world import supplied_background_adoption as A,supplied_background_projection as P
    if role in (A.REQUEST,A.OBS,A.ADOPT,*P.MODES):return role
    if role=='supplied-background-donor-plate':return A.PLATE
    if role=='background-plates':return (A.PLATE,P.PLATE)
    return None

def supplied_plate_roles(mode,kinds):
    from world import supplied_background_adoption as A,supplied_background_projection as P
    return kinds==(A.PLATE_ROLES if mode==A.PLATE else P.PLATE_ROLES if mode==P.PLATE else [])
