"""Exact tool roots for unsigned story intake. No tool launch or approval."""
import os
from pathlib import Path

from manifest import _stable_source_sha
from studio import provider_tool_inputs as PTI, typed_candidate_requests as CA
from studio import typed_return_requests as TR

PC,RUN,need = TR.PC,TR.RUN,TR.need
PROVIDER = PTI.V.PDR.TOOL[0]
RENDERER = CA.ROOTS[CA.EXE][0]
RENDER_STAGE = CA.PREFIX+CA.EXE


def inspect(project,home,target):
    """Identify only tools explicitly supplied to the current factory graph.

    Called after replay of the original entry, profile and setup. Ordinary
    registration still pins each tool's own kind, bytes and physical identity.
    The independent PDR-01 and BSE-01 gates remain mandatory.
    """
    need(project.get('render_mode')=='ordinary-prop' and TR.applies(project),
         'Original typed design setup required for tool intake.')
    stages = project['stages']
    by = {s['id']:s for s in stages}
    need(len(by)==len(stages),'Repeated stage in source inventory.')
    out = {sid:PC.source_outputs(s,home,RUN.PL.POLICY,RUN.R) for sid,s in by.items()}
    original = PTI.bindings(project,by,out,home)
    slots = {PTI.ROOTS[k] for k,(_,kind) in PTI.V.ROLES.items()
             if kind==PROVIDER and k+'-input' in original}
    need(PTI.ROOTS['design-tool-'+PROVIDER] in slots,
         'The shared design job requires its own original executable.')
    if RENDER_STAGE in by:
        st = by[RENDER_STAGE]
        f, = st['files']
        pin = st['assets'][f]['sha256']
        CA._refs({CA.EXE:dict(path=f,sha256=pin)})
        need(st==dict(id=RENDER_STAGE,department=CA.ROOTS[CA.EXE][1],kind=RENDERER,
                      files=[f],assets={f:{'sha256':pin,'is':'exact caller-pinned '+RENDER_STAGE[4:]}}),
             'Foreign original renderer input.')
        slots.add(RENDER_STAGE)
    need(slots=={sid for sid,s in by.items() if s.get('kind') in (PROVIDER,RENDERER)},
         'Unexpected executable source role.')

    holds = []
    for sid in sorted(slots):
        s = by[sid]
        f, = s['files']
        p = Path(f)
        kind = s['kind']
        need(kind in RUN.PL.POLICY['given'] and p.is_absolute() and str(p)==f
             and (p.is_relative_to(home) or p.is_relative_to(RUN.R)) and not p.is_relative_to(target)
             and p.resolve(strict=True)==p and p.is_file() and p.stat().st_nlink==1
             and p.suffix.lower() not in RUN.MEDIA and 0<p.stat().st_size<=CA.RT.IB.MAX_EXE
             and sum(g.casefold()==f.casefold() for st in stages for g in st.get('files',()))==1,
             'Unsafe, oversized, missing or repeated original tool.')
        before = _stable_source_sha(p)
        need(before[1]==s['assets'][f]['sha256'] and not RUN.media_signature(p),
             'Changed or media-bearing tool input.')
        if not os.access(p,os.X_OK):
            # Existing inert text rehearsals can still produce an unsigned
            # inventory. Never carry these forward as working tools.
            need(p.suffix.lower() in ('.json','.txt','.md','.csv') and not p.stat().st_mode & 0o111,
                 'Unusable executable source.')
            holds.append(dict(stage=sid,code='INERT_EXECUTABLE_SOURCE',gate='source-record',
                              rule='PDR-01' if kind==PROVIDER else 'BSE-01',
                              reason='The pinned tool is non-executable. Its source check cannot pass.'))
        need(_stable_source_sha(p)==before,'Original tool changed during inspection.')
    return slots,holds
