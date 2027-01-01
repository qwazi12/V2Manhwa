"""Unsigned, in-memory job and receipt shapes. No files or delivery implementation."""
from finish import art_authority_shape as AS, art_dispatch as AD


def pin(i,kind):
    return dict(id=i,kind=kind,version=1,fp=AD.digest(['fp',i]),sha256=AD.digest(i))


def records(project,work,rows):
    """A complete nominal metadata set for mutations, with no real evidence or budget."""
    h = AD.digest
    a = dict(format=AS.AUTH_FORMAT,version=AS.AUTH_FORMAT,project=project,issued_ns=5,
             job_set=work,jobs=sorted(j['id'] for j in rows),inputs=[pin('original','data')],
             closure_sha256=h('closure'),provider_request_sha256=h('request'),scope_sha256=h('scope'),
             budget=dict(id='budget',version=1,sha256=h('budget'),preflight_sha256=h('preflight'),
                         readiness_sha256=h('readiness'),signed_events=['TEST_ONLY'],trust_sha256=h('absent')),
             reservation=dict(attempt_id='attempt-1',ordinal=1,reserved_micro=100,quota_units=1,
                              credit_units=0,deadline_ns=10),
             owner_art_event='TEST_ONLY',source_event='TEST_ONLY',executable_sha256=h('no executable'),
             command_sha256=h('no command'),adapter='inert-adapter',may_launch=False,provider_invoked=False)
    a['authorization_sha256'] = h(a)
    common = dict(project=project,authorization_sha256=a['authorization_sha256'],status='completed',
                  provider_request_sha256=a['provider_request_sha256'],attempt_id=a['reservation']['attempt_id'])
    delivery = dict(format='provider-terminal-delivery-evidence-1',adapter=a['adapter'],
                    executable_sha256=a['executable_sha256'],command_sha256=a['command_sha256'],
                    files=[dict(job=j['id'],canvas=j['canvas'],bytes=20,sha256=h(j['id'])) for j in rows],
                    **common)
    charge = dict(format='provider-art-charge-1',budget_key='fixture-budget',charged_micro=20,
                  charge_basis='provider-ledger',terminal_evidence_sha256=h('terminal'),**common)
    return a,delivery,charge
