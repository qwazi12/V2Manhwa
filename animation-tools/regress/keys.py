"""TEST KEYS ONLY. Makes Ed25519 keys and a trust registry in a temporary folder when a test runs; they go when that folder goes.
Never a real person's key, never the pinned registry (studio/trust), never inside a project folder.
make(folder, {name: role or None}) -> (registry folder, {name: Signer})"""
import subprocess,json,sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'studio')); import signer as SG
def make(folder,people):
    folder=Path(folder); (folder/'keys').mkdir(parents=True); (folder/'trust').mkdir(); S={}; lines=[]; roles={}
    for name,role in people.items():
        k=folder/'keys'/name; r=subprocess.run([SG.BIN,'-q','-t','ed25519','-N','','-C','throwaway test key','-f',str(k)],capture_output=True)
        if r.returncode: raise SystemExit('could not make a test key: '+r.stderr.decode(errors='replace')[:200])
        kind,pub=Path(str(k)+'.pub').read_text().split()[:2]; lines.append(f'{name} namespaces="{SG.NS}" {kind} {pub}'); S[name]=SG.Signer(k,name)
        if role: roles[name]=role
    (folder/'trust/allowed_signers').write_text('\n'.join(lines)+'\n'); (folder/'trust/roles.json').write_text(json.dumps(roles)); (folder/'trust/revoked').write_text('')
    return folder/'trust',S
