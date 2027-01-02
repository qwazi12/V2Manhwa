"""Add missing creative choices to a new, pinned original entry.

The caller replays the signed reader history before prepare on the staged
route. Only expected() and entry_ref() may run before that fence. No output
here is a source grant, an owner decision or permission to execute.
"""
from copy import deepcopy
from pathlib import Path

from studio import typed_reader_entry as X

PC,PF,SI,need = X.PC,X.PF,X.SI,X.need
FIELD = 'typed_scene_design_choices'
PROFILE = 'typed_scene_design_profile'


def _ref(home,ref):
    need(type(ref) is dict and set(ref)=={'path','sha256'}
         and type(ref['path']) is str and PC.hash_ok(ref['sha256']),
         'A local JSON document and its independent SHA-256 are required.')
    path = Path(ref['path'])
    need(home.is_absolute() and '..' not in home.parts and path.parent==home
         and path.suffix.lower()=='.json' and str(path)==ref['path'],
         'Keep character setup documents beside the frozen original entry.')
    return path


def expected(home,original,choices):
    """Pure, byte-deterministic projection. Do not open any reader inputs here."""
    from studio import chapter_project_entry as E
    _ref(home,choices)
    factory = original['factory']
    need(original['format']==E.FORMAT and original['mode']=='typed-text'
         and original['seconds']=='natural' and E.ID.fullmatch(original['name'])
         and original.get('reader_pair') and original.get('reading_review')
         and original.get('reader_attestations') and factory.get('typed_scene_source_authority') is True
         and factory.get('typed_scene_pipeline',True) is True and FIELD not in factory
         and PROFILE in factory and PC.canon(factory['fps'])==PC.canon([24,48,60]),
         'An unanswered original story with a frozen character profile is required.')
    result = deepcopy(original)
    result['factory'][FIELD] = dict(choices)
    return result


def entry_ref(home,completed):
    return X._pin(home,'choice-entry-',PC.sha(PF.canon(completed)))


def output_name(name,entry_sha256):
    """Alternate publication prefix only. The project and reader identity stay fixed."""
    from studio import chapter_project_entry as E
    need(E.ID.fullmatch(name) and PC.hash_ok(entry_sha256),'Invalid character entry identity.')
    # Given roots such as the audio intent require stems of at most 64
    # characters. Preserve every digest bit in a filename-safe alphabet.
    from base64 import urlsafe_b64encode
    name0 = 'c-'+urlsafe_b64encode(bytes.fromhex(entry_sha256)).decode('ascii').rstrip('=')
    need(name!=name0,'Choice output identity conflicts with the original setup.')
    return name0


def _reading(spec,read):
    """Use the frozen source and reader inputs, never a caller-supplied roster."""
    from plan import readings as RD
    text = read(spec['source']['ref']).decode('utf-8')
    pair = spec['reader_pair']
    comparison = RD.compare(text,[read(pair[k]) for k in ('first','second')],
                            PC.strict(read(pair['register'])),review=PC.strict(read(spec['reading_review'])))
    need(not (comparison['disagreements'] or comparison['ungrounded'] or comparison['reading']['unresolved']),
         'Unresolved independent readings.')
    return text,comparison['reading']


def _blank_choices(source,reading,digest):
    """Use the existing choices schema. Empty values must fail authoring validation."""
    from studio import character_setup as CS
    jobs = CS.SAS.design_jobs(CS.SAS.source_scope(source,reading,digest))
    subjects = []
    for job in jobs:
        s = job['subject']
        actor = s['kind']=='character'
        metric = dict(height_m=None) if actor else dict(width_m=None,height_m=None,depth_m=None)
        subjects.append(dict(plan_subject=s['source_entity'],canonical_entity=s['canonical_entity'],
                             kind=s['kind'],style=None,palette=None,metric=metric,state=None,
                             costume=None,hair=dict(status=None,description=None) if actor else None))
    return dict(format=CS.SI.CHOICES,source_sha256=digest,subjects=subjects)


def worksheet(project,entry):
    """Only after prepared() and any required reader replay. No new project inputs."""
    from studio import studio_app as APP, character_setup as CS, character_stage_requests as CSR
    setup = entry['character_setup']
    if not setup['questions'] or not setup['orders'] or any('choices' in o for o in setup['orders'].values()):
        return None
    home = Path(entry['project']['path']).parent
    outputs = entry['outputs']
    def read(ref):
        return APP.ref(ref,home)
    orders = PC.strict(read(outputs['department-orders.json']))
    if (len(orders['scenes'])!=1 or orders['profile']['character_mode']!='native-generated'
            or orders['profile']['render_mode']!='ordinary-prop' or orders['profile']['audio_mode']!='wordless'):
        return None
    base = PC.strict(read(entry['project']))
    factory = PC.strict(read(outputs['factory-spec.json']))
    digest = factory['source']['ref']['sha256']
    need(entry['production_blocking'] is True and orders['production_blocking'] is True
         and entry['project']==outputs['project.json']
         and PC.canon(base)==PC.canon(dict(project,stages=project['stages'][:len(base['stages'])]))
         and project['name']==factory['name']==entry['name'] and factory['typed_scene_source_authority'] is True
         and FIELD not in factory and 'typed_scene_design_dispatch' not in factory
         and digest==entry['source']['sha256']==setup['source_sha256']
         and setup['art_approved'] is setup['provider_authorized'] is setup['production_release'] is False
         and project['character_order_scope']==CSR.bind(setup['character_work']),
         'Expected the exact unanswered actor setup.')
    text,reading = _reading(factory,read)
    profile = PC.strict(read(factory[PROFILE]))
    actual,dispatch = CS.typed(text,digest,reading,None,profile,rates=factory['fps'])
    need(dispatch is None and PC.canon(actual)==PC.canon(setup),'Changed original character orders.')
    return _blank_choices(CS.story.text_source(text,'typed story'),reading,digest)


def prepare(home,entry,report_sha256,choices,*,reviewed=False,resume=False):
    """Rebuild the unanswered entry first, then save only the additional spec.

    The normal entry/factory path must prepare the new graph. Replaying this
    function with resume=True never creates a missing file.
    """
    from studio import typed_story_advance as T, character_setup as CS
    need(type(reviewed) is bool and type(resume) is bool and PC.hash_ok(report_sha256)
         and home.resolve(strict=True)==home,'Frozen local character setup required.')
    path = _ref(home,entry)
    answer = _ref(home,choices)
    need(path!=answer,'The original entry cannot supply character choices.')
    stamps = {}

    def remember(ref):
        p = Path(ref['path'])
        need(p.is_relative_to(home) and '..' not in p.parts,'Foreign character metadata.')
        stamp = X.R._local(p)
        need(stamp[1]==ref['sha256'] and stamps.setdefault(p,stamp)==stamp,
             'A frozen setup document changed.')
        return p

    remember(entry)
    spec = PC.strict(SI._local(entry,home))
    completed = expected(home,spec,choices)
    result = entry_ref(home,completed)
    suffix = '-reviewed-entry-report.json' if reviewed else '-entry-report.json'
    report = dict(path=str(home/(spec['name']+suffix)),sha256=report_sha256)
    remember(report)
    folder,saved,row,base = T._entry(path,entry['sha256'],report_sha256,reviewed=reviewed)
    need(folder==home and report==saved and base is not None
         and ('reader_prefix' in spec)==reviewed and row['character_setup']['questions']
         and 'character-dispatch.json' not in row['outputs']
         and {'department-orders.json','production-scope.json'}<=row['outputs'].keys(),
         'Only a held original character setup may accept missing choices.')
    for ref in row['outputs'].values():
        remember(ref)
    orders = PC.strict(T.APP.ref(row['outputs']['department-orders.json'],home))
    need(len(orders['scenes'])==1 and orders['production_blocking'] is True
         and base['render_mode']==orders['profile']['render_mode']=='ordinary-prop'
         and orders['profile']['audio_mode']=='wordless'
         and orders['profile']['character_mode']=='native-generated',
         'One ordinary wordless source scene required.')

    # APP.prepared already replayed the original comparison. Reread its exact
    # pinned inputs here to validate the new subject roster against that story.
    def read(ref):
        remember(ref)
        return T.APP.ref(ref,home)

    source = spec['source']['ref']
    text,reading = _reading(spec,read)
    profile = PC.strict(read(spec['factory'][PROFILE]))
    need(answer not in stamps and Path(result['path']) not in {*stamps,answer},'Aliased metadata.')
    remember(choices)
    doc = PC.strict(SI._local(choices,home))
    setup,_ = CS.typed(text,source['sha256'],reading,doc,profile,rates=spec['factory']['fps'])
    prior = row['character_setup']
    need(setup['orders'] and setup['orders'].keys()==prior['orders'].keys()
         and PC.canon(setup['bindings'])==PC.canon(prior['bindings'])
         and all('choices' in setup['orders'][who] and 'choices' not in prior['orders'][who]
                 for who in setup['orders'])
         and setup['provider_authorized'] is setup['art_approved'] is setup['production_release'] is False,
         'Character choices must cover the same unapproved original cast.')

    def fresh():
        need(home.resolve(strict=True)==home and all(X.R._local(p)==s for p,s in stamps.items()),
             'Frozen entry or submitted choices changed during preparation.')

    fresh()
    if not resume:
        X._write(home,result,PF.canon(completed))
    need(X._present(home,result) and SI._local(result,home)==PF.canon(completed),
         'Expected the exact, separately saved character entry.')
    fresh()
    return result
