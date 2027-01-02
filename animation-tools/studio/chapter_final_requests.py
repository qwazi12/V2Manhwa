"""Declare the existing whole-chapter mux and playback jobs.

Only the ordinary continuation callback supplies IDs or reuses declarations.
This module handles graph metadata. Nothing here qualifies a codec, records
an observation, reads media or authorizes publication.
"""
from film import scene_global_final_review as F, scene_global_mux as M
from studio import chapter_global_source_scope as CG, role_output as RO

RATES = F.V.RATES
COMMON = ('visual_admission', 'state_admission', 'audio_admission', 'audio_master', 'audio_pcm')
VISUAL = ('master', 'clip', 'review')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def chapter_links(roles, source, parents):
    """Check the exact upstream chapter links again on publication replay."""
    for key in ('state_admission', 'visual_admission', 'audio_admission'):
        need(parents(roles[key]).count(source) == 1, 'foreign chapter source in ' + key)
    v = roles['visual_admission']
    c, m = roles['visual_clip'], roles['visual_master']
    a, p = roles['audio_admission'], roles['audio_pcm']
    need(parents(c).count(v) == 1 and parents(p).count(a) == 1,
         'foreign visual clip or sound mix admission')
    for key, expected in (('visual_master', [v, c]), ('visual_review', [v, c, m]), ('audio_master', [a, p])):
        ids = parents(roles[key])
        need(len(ids) == len(expected) and set(ids) == set(expected), 'unrelated chapter ' + key + ' inputs')


def inputs(global_roles, by, owners, requests):
    """Resolve existing and pending roles identically, without inventing approval."""
    from studio import run as RUN
    need(type(global_roles) is dict and type(requests) is list, 'expected canonical chapter declarations')
    rates = global_roles.get('rates', {})
    need(type(rates) is dict and set(rates) <= {str(r) for r in RATES}, 'foreign chapter visual rate')
    missing = [k for k in ('source_scope', *COMMON) if not global_roles.get(k)]
    for rate in RATES:
        row = rates.get(str(rate), {})
        need(type(row) is dict and set(row) <= set(VISUAL), 'foreign visual delivery role')
        missing.extend('visual ' + k + ' at ' + str(rate) for k in VISUAL if not row.get(k))
    if missing:
        return {}, ['missing exact chapter inputs before final assembly: ' + ', '.join(missing)]
    pending = {q['id']: q for q in requests}
    need(len(pending) == len(requests) and not set(pending) & set(by), 'duplicate chapter stage identity')
    selected = {}
    def bind(i, kind, rate=None):
        RO.scoped(i, 'metadata.json')
        need(i in owners and i not in selected, 'missing or aliased chapter final input ' + i)
        sid, o = owners[i]
        need(o['id'] == i and o['kind'] == kind and o.get('fps') == rate
             and (rate is None or type(o['fps']) is int), 'wrong final source kind or rate for ' + i)
        if sid in by:
            st = by[sid]
            need(not st.get('diagnostic') and RUN.coordinator_mode(st) == kind
                 and len(st['makes']) == 1 and st['makes'][0]['id'] == i,
                 'foreign or diagnostic final predecessor ' + i)
        else:
            st = pending.get(sid)
            need(st and st['mode'] == kind and st['params']['output_id'] == i
                 and st['params'].get('fps') == rate, 'foreign pending final predecessor ' + i)
        selected[i] = st['inputs']
        return i
    source = bind(global_roles['source_scope'], CG.KIND)
    common = {k: bind(global_roles[k], M.CHAPTER_STATE if k == 'state_admission' else M.BASE[k])
              for k in COMMON}
    ordered = {}
    for rate in RATES:
        row = rates[str(rate)]
        roles = dict(common)
        for k in VISUAL:
            key = 'visual_' + k
            roles[key] = bind(row[k], M.BASE[key], rate)
        chapter_links(roles, source, selected.__getitem__)
        ordered[rate] = [roles[k] for k in M.BASE]
    return ordered, []


def extend_global_requests(add, global_roles, by, owners, requests):
    """Fill an incomplete continuation or replay the same exact jobs in order."""
    need(callable(add), 'ordinary chapter request callback required')
    ordered, holds = inputs(global_roles, by, owners, requests)
    return _extend(add,ordered,holds,[] if holds else [global_roles['source_scope']])


def _extend(add,ordered,holds,reserved):
    """Use one exact three-rate continuation after origin-specific validation."""
    result = dict(roles={}, holds=holds, can_execute=False, owner_release_required=True, production_release=False)
    if holds:
        return result
    need(list(ordered)==list(RATES) and all(len(ids)==len(M.BASE)==len(set(ids))
         for ids in ordered.values()), 'complete distinct final inputs required in rate order')
    used = {*reserved, *(i for row in ordered.values() for i in row)}
    def stage(role, mode, ids, rate=None):
        suffix = role if rate is None else role + '-' + str(rate)
        i = add('global', suffix, mode, ids, params={} if rate is None else {'fps': rate})
        RO.scoped(i, 'metadata.json')
        need(i not in used, 'aliased global final output ' + i)
        used.add(i)
        return i
    final = {}
    reviews = []
    for rate, base in ordered.items():
        admission = stage('mux-admission', M.ADMISSION, base, rate)
        output = stage('mux-output', M.OUTPUT, [*base, admission], rate)
        decoded = stage('mux-decoded', M.DECODED, [*base, admission, output], rate)
        review = stage('playback-review', F.REVIEW, [admission, output, decoded], rate)
        final[str(rate)] = dict(admission=admission, mixed_output=output, decoded=decoded, review=review)
        reviews.append(review)
    complete = stage('playback-complete', F.COMPLETE, reviews)
    result['roles'].update(final_rates=final, final_complete=complete)
    holds.append('Final declarations require qualified private mux and decode, independent playback at every rate and separate owner approval.')
    return result
