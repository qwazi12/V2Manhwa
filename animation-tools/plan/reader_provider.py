"""Subscription-only reader provider boundary. No live provider call is enabled.

The installed CLI recipes are explicit and version/hash pinned, but there is no
trusted subscription-only/overage preflight or completed studio authorization
path. Those must be wired before a real command can be launched. A self-written
approval flag, API key, token, CLI login status or nominal plan credit is not a
spend authorization. This module deliberately cannot log in, read/copy auth
files, enable paid credits or run model prompts against real providers.

A local mock executable can supply provider-shaped output through the same
existing dual reader launcher. The private wrapper checks raw request bytes,
typed/story or whole chapter contract, provider envelope, reader identity,
request/source seals, and emits only a valid story-reading-1 JSON. Mock output
can never claim live evidence. A bounded single attempt per independent reader
avoids repeated requests after a cap; explicit fresh job ID needed for retry.
Rate/usage cap, auth, refusal, malformed output, missing response and timeout
classification is preserved without publishing the private reader outputs.
Both submissions are still registered atomically by reader_launch before open.
No paid API, provider model invocation, rendering, download or secret env.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from plan import reader_launch as L,readings as R

VERSION='reader-provider-1'
PROVIDERS={'claude-code','codex'}
MAX=4*1024*1024
CAP=75; AUTH=76; REFUSED=77; BAD=78; BUDGET=79
EXIT_REASON={CAP:'provider_usage_cap',AUTH:'subscription_auth_unavailable',REFUSED:'provider_refused',BAD:'invalid_provider_response',BUDGET:'unverified_or_paid_usage'}
SUBSCRIPTIONS={'claude-code':'claude.ai-subscription','codex':'chatgpt-subscription'}

class ProviderError(ValueError):pass
class Blocked(ProviderError):
    def __init__(self,code,why):self.code=code;super().__init__(why)

def need(ok,msg):
    if not ok:raise ProviderError(msg)
def verified_bytes(p,h):
    p=Path(p);need(p.is_absolute() and p.resolve()==p and p.is_file(),'approved path must be resolved absolute regular file')
    b=p.read_bytes();need(L.sha(b)==h,'pinned file bytes changed');return b

def installed_candidates():
    """Path inventory only; no credential files or login probes."""
    h=Path.home()
    return {'claude-code':h/'.local/bin/claude',
            'codex':Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex')}
def inspect_installed():
    """Version and help only. No auth/status/model command, no config contents."""
    result={}
    for name,path in installed_candidates().items():
        if not path.is_file():result[name]=dict(status='UNAVAILABLE');continue
        p=path.resolve();need(os.access(p,os.X_OK),'installed CLI is not executable')
        # No inherited API keys or provider environment, ephemeral HOME.
        with tempfile.TemporaryDirectory(prefix='provider-help-') as d:
            env={'PATH':'/usr/bin:/bin','HOME':d,'TMPDIR':d,'LANG':'C.UTF-8'}
            ver=subprocess.run([str(p),'--version'],cwd=d,env=env,capture_output=True,timeout=10)
            cmd=[str(p),'--help'] if name=='claude-code' else [str(p),'exec','--help']
            hlp=subprocess.run(cmd,cwd=d,env=env,capture_output=True,timeout=10)
        version=ver.stdout.decode('utf-8','replace').strip()
        if ver.returncode or hlp.returncode or not version or len(version)>160:
            result[name]=dict(status='UNAVAILABLE');continue
        expected=('--print','--restricted','--tools','--strict-mcp-config','--json-schema','--no-session-persistence') if name=='claude-code' else ('--ignore-user-config','--ephemeral','--no-read-memories','--no-subagents','--web-search','--output-schema','--output-last-message')
        help_text=hlp.stdout.decode('utf-8','replace')
        result[name]=dict(status='CLI_FOUND_NOT_AUTHORIZED' if all(x in help_text for x in expected) else 'UNSUPPORTED_CLI',
             executable=str(p),executable_sha256=L.sha(p.read_bytes()),version=version,help_sha256=L.sha(hlp.stdout),
             required_flags=list(expected),subscription_status='UNVERIFIED',billing_status='UNVERIFIED')
    return result

def command_recipe(provider,installed):
    """Non-executable recipe, pending approval and independent preflight.
    The schema placeholder is supplied by the trusted integration. No user
    free-form args/model endpoints/config/credentials can extend allowlist."""
    need(provider in PROVIDERS,'unsupported provider')
    need(installed.get('status')=='CLI_FOUND_NOT_AUTHORIZED','provider CLI unavailable or unsupported')
    exe=Path(installed['executable']);expected=installed_candidates()[provider].resolve()
    need(exe==expected,'unsupported provider executable path')
    verified_bytes(exe,installed['executable_sha256'])
    if provider=='claude-code':
        # --bare disables OAuth/keychain and instead accepts API keys; forbidden.
        argv=[str(exe),'--print','--restricted','--tools','','--strict-mcp-config','--mcp-config','{"mcpServers":{}}','--disable-slash-commands','--no-session-persistence','--permission-mode','dontAsk','--output-format','json','--json-schema','{inline-json-schema}']
    else:
        argv=[str(exe),'-a','never','exec','--ignore-user-config','--ephemeral','--skip-git-repo-check','--sandbox','read-only','--no-read-memories','--no-subagents','--web-search','disabled','--json','--output-schema','{schema-file}','--output-last-message','{private-last-message}']
    return dict(provider=provider,subscription=SUBSCRIPTIONS[provider],argv=argv,executable_sha256=installed['executable_sha256'],version=installed['version'],
                status='BLOCKED',reason='verified subscription authentication, no-paid-overage preflight, completed studio and scoped owner approval required',executable=False)

def request_contract(raw,sha):
    need(L.sha(raw)==sha,'exact provider request bytes differ')
    q=L.parse(raw,'provider request');need(isinstance(q,dict) and isinstance(q.get('text'),str),'invalid request')
    if 'chapter_context' in q:R.chapter_contract(q,q['text'])
    else:need(q==R.request(q['text']),'typed source request seal differs')
    return q

def budget_contract(b):
    need(type(b) is dict and b==dict(currency='USD',additional_spend_microusd=0,subscription_only=True,max_attempts_per_reader=1),'only zero additional spend, subscription-only, one bounded attempt supported')
    return b

def structured_schema(q,reader=None,live=False):
    """Provider handoff schema describing exact required reading top fields.
    Existing readings.load remains the semantic authority; structured provider
    response is not sufficient approval or proof of source understanding."""
    fields={'format':{'const':'story-reading-1'},'reader':{'const':reader} if reader is not None else {'type':'string'},'kind':{'const':'model'},'recorded_as':{'const':'live' if live else 'fixture'},'made_at':{'type':'string'},
            'source_sha256':{'const':q['source_sha256']},'records':{'type':'array','items':{'type':'object'},'minItems':1}}
    if 'chapter_context' in q:
        fields.update(request_sha256={'const':q['request_sha256']},chapter_context_sha256={'const':q['chapter_context']['context_sha256']},
                      chapter_coverage={'type':'array','items':{'type':'object','required':['kind','id','sha256','status'],
                      'properties':{k:{'type':'string'} for k in ('kind','id','sha256','status')},'additionalProperties':False}})
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

def no_paid_claim(obj):
    # Envelope may report token counts, but cannot claim a charge or an
    # unknown billing value even in a simulated subscription-only result.
    if isinstance(obj,dict):
        for k,v in obj.items():
            if k in ('total_cost_usd','cost_usd','charge_usd','additional_spend_microusd','credits_spent'):
                if type(v) not in (int,float) or v!=0:raise Blocked(BUDGET,'fixture envelope reports paid or unknown usage')
            elif k not in ('structured_output','text'):no_paid_claim(v)
    elif isinstance(obj,list):
        for v in obj:no_paid_claim(v)

def parse_provider(provider,raw,request,name,*,mock=True):
    """Explicit known provider wrapper shapes; no heuristic extraction or
    markdown stripping. Provider refusal/cap classification never fabricates a
    reading. Actual CLI envelope/structured-output compatibility unproven."""
    need(provider in PROVIDERS,'unsupported provider')
    if not mock:raise Blocked(BUDGET,'live provider adapter disabled')
    try:
        if provider=='claude-code':
            x=L.parse(raw,'Claude envelope')
            need(type(x) is dict and x.get('type')=='result','unsupported Claude result envelope')
            no_paid_claim(x)
            subtype=x.get('subtype');errs=x.get('errors',[])
            if subtype in ('error_rate_limit','error_max_usage','error_usage_limit'):raise Blocked(CAP,'provider usage cap')
            if subtype in ('error_authentication','error_subscription'):raise Blocked(AUTH,'subscription unavailable')
            if subtype in ('error_max_budget_usd','error_budget'):raise Blocked(BUDGET,'provider budget unavailable')
            if x.get('is_error') is True or subtype!='success':raise Blocked(REFUSED,'provider refused')
            need(x.get('is_error') is False and not errs,'ambiguous provider result')
            # Structured output only. No reading synthesized from prose result.
            answer=x.get('structured_output')
            need(isinstance(answer,dict),'Claude missing structured output')
        else:
            rows=[L.parse(line,'Codex event') for line in raw.splitlines() if line]
            need(rows and all(type(r) is dict and type(r.get('type')) is str for r in rows),'malformed Codex JSONL')
            no_paid_claim(rows)
            terminal=[r for r in rows if r['type'] in ('turn.completed','turn.failed')]
            need(len(terminal)==1 and rows[-1] is terminal[0],'missing or duplicate terminal turn event')
            for r in rows:
                if r['type'] in ('error','turn.failed'):
                    code=(r.get('error') or {}).get('code') if isinstance(r.get('error'),dict) else r.get('code')
                    if code in ('usage_limit_reached','rate_limit_exceeded','insufficient_quota'):raise Blocked(CAP,'provider usage cap')
                    if code in ('auth_required','authentication_error','subscription_required'):raise Blocked(AUTH,'subscription unavailable')
                    if code in ('billing_required','budget_exceeded'):raise Blocked(BUDGET,'provider budget unavailable')
                    raise Blocked(REFUSED,'provider failed/refused')
            final=[r['item'] for r in rows if r['type']=='item.completed' and isinstance(r.get('item'),dict) and r['item'].get('type')=='agent_message']
            need(len(final)==1 and isinstance(final[0].get('text'),str),'expected exactly one structured final message')
            answer=L.parse(final[0]['text'].encode(),'Codex structured message')
        need(isinstance(answer,dict),'missing reading answer')
        # Any claimed cost/credit usage in mock envelope is unsupported, except
        # a synthetic token counter. Never label provider charge measured zero.
        if answer.get('recorded_as')!='fixture' or answer.get('kind')!='model':raise Blocked(BAD,'mock cannot claim live evidence')
        body=L.canon(answer)
        result=R.load(body,request['text'],request if 'chapter_context' in request else None)
        need(R.X.name_of(result['reader'])==R.X.name_of(name),'provider returned wrong reader identity')
        return body
    except Blocked:raise
    except (ValueError,TypeError,KeyError,AttributeError) as exc:raise Blocked(BAD,'invalid provider envelope or reading') from exc

def wrapper(config_path):
    """Child invoked only by reader_launch; stdout contains exact accepted
    reading, never raw envelope or diagnostics. Fixed mock fixture, not live."""
    raw=Path(config_path).read_bytes();c=L.parse(raw,'wrapper config')
    need(type(c) is dict and set(c)=={'format','mode','provider','reader','request_sha256','fixture','fixture_sha256','budget'},'invalid provider wrapper config')
    need(c['format']=='reader-provider-wrapper-1' and c['mode']=='mock','live provider CLI disabled')
    budget_contract(c['budget']);need(c['provider'] in PROVIDERS,'unsupported provider')
    qraw=sys.stdin.buffer.read(MAX+1);need(len(qraw)<=MAX,'provider request bound exceeded')
    q=request_contract(qraw,c['request_sha256']);env=verified_bytes(c['fixture'],c['fixture_sha256']);need(len(env)<=MAX,'provider output bound exceeded')
    return parse_provider(c['provider'],env,q,c['reader'])

def run_mock_pair(source,source_sha,request_bytes,request_sha,fixture_refs,budget,output_root,job,*,timeout=10):
    """Executable mocked provider envelopes via existing independent launcher.
    No real provider binaries run. Pair receipt is published atomically with the
    launcher job, including exact wrapper/interpreter hashes and fixture pins.
    fixture_refs: [{provider,reader,path,sha256},...] one per provider."""
    budget_contract(budget);need(type(timeout) is int and 1<=timeout<=60,'bad bounded timeout')
    need(L.sha(source)==source_sha,'source pin differs')
    q=request_contract(request_bytes,request_sha);need(q['text'].encode()==source and q['source_sha256']==source_sha,'request/text source mismatch')
    need(type(fixture_refs) is list and len(fixture_refs)==2 and {r.get('provider') for r in fixture_refs}==PROVIDERS,'exactly Claude and Codex mock readers required')
    need(len({R.X.name_of(r.get('reader','')) for r in fixture_refs})==2,'independent names required')
    root=Path(output_root).resolve();need(root.is_dir() and L.ID.fullmatch(job),'invalid output root/job')
    final=root/job;lock=root/('.'+job+'.provider.lock');need(not final.exists() and not final.is_symlink(),'provider job exists')
    try:lock.mkdir(mode=0o700)
    except FileExistsError:raise ProviderError('provider job locked')
    try:
        with tempfile.TemporaryDirectory(prefix='.'+job+'.provider-',dir=root) as d:
            stage=Path(d);cfgs=stage/'config';cfgs.mkdir(mode=0o700)
            exe=Path(sys.executable).resolve();script=Path(__file__).resolve()
            code_sha=L.sha(script.read_bytes());exe_sha=L.sha(exe.read_bytes())
            # Additional code dependencies used by the mock wrapper are bound
            # into the config. No worker can replace these pins unnoticed.
            deps=[ROOT/'plan'/f for f in ('readings.py','reader_launch.py','schema.py','story.py','actions.json','camera.json','lexicon.json')]
            code_pins={str(p.resolve()):L.sha(p.read_bytes()) for p in deps}
            rows=[];records=[]
            for r in fixture_refs:
                need(type(r) is dict and set(r)=={'provider','reader','path','sha256'},'invalid fixture reference')
                verified_bytes(r['path'],r['sha256'])
                c=dict(format='reader-provider-wrapper-1',mode='mock',provider=r['provider'],reader=r['reader'],request_sha256=request_sha,fixture=r['path'],fixture_sha256=r['sha256'],budget=budget)
                cp=cfgs/(r['provider']+'.json');cp.write_bytes(L.canon(c))
                pins={str(exe):exe_sha,str(script):code_sha,str(cp):L.sha(cp.read_bytes()),r['path']:r['sha256'],**code_pins}
                rows.append(dict(name=r['reader'],argv=[str(exe),'-I','-B',str(script),'--mock-wrapper',str(cp)],files=pins,timeout_seconds=timeout,attempts=1))
                records.append(dict(provider=r['provider'],reader=r['reader'],subscription=SUBSCRIPTIONS[r['provider']],fixture_sha256=r['sha256'],config_sha256=L.sha(cp.read_bytes()),
                                    command_sha256=L.sha(L.canon(rows[-1])),executable=str(exe),executable_sha256=exe_sha,executable_version=sys.version.split()[0],
                                    mock_only=True,actual_provider_invoked=False))
            c=L.canon(dict(format='reader-command-pair-1',version=1,mode='mock',readers=rows))
            kwargs={'chapter_request_bytes':request_bytes,'chapter_request_sha256':request_sha} if 'chapter_context' in q else {}
            # Plain typed launcher canonicalizes exact semantic request.
            need('chapter_context' in q or request_bytes==L.canon(q),'plain typed request must use canonical launcher bytes')
            status,path=L.launch(source,source_sha,c,L.sha(c),stage,'pair',**kwargs)
            attempt=[]
            for a in status['attempts']:
                row={k:v for k,v in a.items()}
                if a.get('exit_code') in EXIT_REASON:row['handoff']=EXIT_REASON[a['exit_code']]
                elif a.get('reason')=='reader timed out':row['handoff']='provider_timeout'
                elif a['status']=='BLOCKED':row['handoff']='provider_or_response_blocked'
                attempt.append(row)
            receipt=dict(format='reader-provider-receipt-1',provider_version=VERSION,production_blocking=True,mode='mock',budget=budget,
                         provider_charges='NOT_INVOKED',additional_spend_microusd=0,budget_authority='mock zero spend policy; no owner spend authorization',source_sha256=source_sha,request_sha256=request_sha,
                         request_seal=q['request_sha256'],chapter_context_sha256=(q.get('chapter_context') or {}).get('context_sha256'),
                         launch_status=status['status'],launch_status_sha256=L.sha((path/'status.json').read_bytes()),providers=records,attempts=attempt,
                         code_sha256=code_sha,dependency_pins=code_pins,live_reason='trusted subscription/preflight/studio/owner authorization unavailable')
            # Do not expose wrapper config/fixture paths as a partial output.
            L._write(path/'provider-receipt.json',L.canon(receipt));L._sync_dir(path)
            need(not final.exists() and not final.is_symlink(),'provider job publication collision')
            path.rename(final);L._sync_dir(root)
            return receipt,final
    finally:lock.rmdir()

def prepare_live(request_bytes,request_sha,budget,installed):
    """No provider invocation. The exact command recipe can be reviewed;
    current runtime will not execute it even if a caller supplies a self-asserted
    approval. A future trusted authorization boundary is required."""
    q=request_contract(request_bytes,request_sha);budget_contract(budget)
    need(set(installed)==PROVIDERS,'exact provider inventory required')
    names={'claude-code':'Claude Code','codex':'Codex'}
    recipes=[]
    for provider in sorted(PROVIDERS):
        recipes.append(dict(command_recipe(provider,installed[provider]),reader=names[provider],response_schema=structured_schema(q,names[provider],live=True)))
    return dict(format='reader-provider-live-proposal-1',status='BLOCKED',production_blocking=True,live_enabled=False,provider_charges='NOT_INVOKED',
                additional_spend_microusd=0,budget=budget,request_sha256=request_sha,request_seal=q['request_sha256'],source_sha256=q['source_sha256'],
                chapter_context_sha256=(q.get('chapter_context') or {}).get('context_sha256'),recipes=recipes,
                unresolved=['verified subscription-only authentication in isolated CLI home','verified no paid overage or API key fallback','owner approval of exact source, providers and zero additional spend','completed studio and signed production gate','controlled live envelope compatibility test'])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mock-wrapper');p.add_argument('--inspect',action='store_true')
    a=p.parse_args()
    try:
        if a.inspect:sys.stdout.buffer.write(L.canon(inspect_installed()));return 0
        if a.mock_wrapper:sys.stdout.buffer.write(wrapper(a.mock_wrapper));return 0
        return BUDGET
    except Blocked as e:return e.code
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError):return BAD
if __name__=='__main__':raise SystemExit(main())
