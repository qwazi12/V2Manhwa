"""repair.py [NAME...]: check -> repair only what is listed -> check again, two rounds at most. A new version is kept only when the gate finds less wrong with it. Every version stays in versions/."""
import sys,json,cv2,shutil,time; from concurrent.futures import ThreadPoolExecutor
import sheets as S, sheet_gate as Q; from jobs import JOBS; from common import sha
O=S.O; V=O/'versions-2'; V.mkdir(exist_ok=True)
W={'impossible':12,'wrong':4,'minor':0}; C={'certain':1,'likely':.6,'unsure':.15}
def score(d): return sum(W[x['severity']]*C[x['confidence']] for x in d['defects'])
def cut(n):
    m=cv2.imread(str(O/'sheets'/f'{n}.png'))
    for i in range(6): r,q=divmod(i,3); cv2.imwrite(str(O/'cells'/f'{n}-{i+1}.png'),m[r*600:(r+1)*600,q*720:(q+1)*720])
def loop(n):
    p=O/'sheets'/f'{n}.png'; g=O/'gate'/f'{n}.json'
    for _ in range(200):
        if p.exists(): break
        time.sleep(10)
    if not g.exists() or json.loads(g.read_text())['sha256']!=sha(p): Q.gate(n)
    best=json.loads(g.read_text()); shutil.copy(p,V/f'{n}-0.png'); L=[(score(best),0,best)]
    for k in(1,2,3):
        if best['verdict']=='PASS': break
        T=[f"Drawing {d['cell']}, {d['who']}, {d['body_part']}: {d['defect']} Correction: {d['correction']}" for d in best['defects'] if d['severity']!='minor']
        try:
            S.draw(n,'repair exactly these faults, following the pose guide for limb paths, and keep every face, costume, line, size and position:\n- '+'\n- '.join(T)+'\n'); Q.gate(n); d=json.loads(g.read_text()); shutil.copy(p,V/f'{n}-{k}.png'); L.append((score(d),k,d))
        except Exception as x: print(n,'repair failed',str(x)[:120],flush=True); break
        s,b,best=min(L,key=lambda x:(x[0],x[1])); shutil.copy(V/f'{n}-{b}.png',p); cut(n); g.write_text(json.dumps(best,indent=1,ensure_ascii=False))
    s,b,best=min(L,key=lambda x:(x[0],x[1])); shutil.copy(V/f'{n}-{b}.png',p); cut(n); g.write_text(json.dumps(best,indent=1,ensure_ascii=False)); print(f"== {n}: kept version {b}, {best['verdict']}, scores {[round(x[0],1) for x in L]}",flush=True)
if __name__=='__main__': list(ThreadPoolExecutor(6).map(loop,sys.argv[1:] or list(JOBS)))
