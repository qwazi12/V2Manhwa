"""Plants one fault at a time in a good world. Every one must be caught, by the right check. Also proves the physics."""
import copy,json,subprocess,sys; from pathlib import Path
from qa import check; from engine import *
H=Path(__file__).parent; subprocess.run([sys.executable,str(H/'world_storm_street.py')],check=True); G=json.loads((H/'storm-street.json').read_text()); b,W=check(G); assert not b,b
def e(d,i): return next(x for x in d['entities'] if x['id']==i)
def t(name,kind,f):
    d=copy.deepcopy(G); f(d); b,_=check(d); assert any(x['check']==kind for x in b),(name,b); print('caught:',name)
t('giant in a normal street','scale',lambda d:e(d,'runner').update(size=[.5,3,.4])); t('door too low for them','scale',lambda d:next(p for p in d['places'] if p['id']=='shop door').update(h=1.5))
t('walks through a wall','collision',lambda d:e(d,'runner')['path'].__setitem__(-1,[8.4,5,9,'goes inside'])); t('crate floats','support',lambda d:e(d,'crate').update(pos=[5.2,2,4.6],loose=False)); t('sign held by nothing real','support',lambda d:e(d,'shop sign').update(held_by='ghost'))
t('teleports','speed',lambda d:e(d,'runner')['path'].__setitem__(1,[.3,1.5,2.2,'runs'])); t('moves for no reason','cause',lambda d:e(d,'neighbour')['path'].__setitem__(2,[4.5,-3.4,5.4])); t('event without a cause','cause',lambda d:d['events'][0].update(cause=' .'))
t('sign mends itself after the cut','continuity',lambda d:d['shots'][2]['shows'][0]['state'].update(condition='whole')); t('something drawn that does not exist','continuity',lambda d:d['shots'][0]['shows'].append(dict(id='dog'))); t('hair against the wind','forces',lambda d:d['shots'][0]['shows'][0].update(streams='left'))
t('lit from the wrong side','light',lambda d:d['shots'][0]['shows'].append(dict(id='runner',t=2.6,lit_from='right'))); t('nobody reacts to the crash','reaction',lambda d:(e(d,'neighbour').update(path=[[0,-2.5,5.2]]),d['events'][1]['effects'].pop()))
t('camera inside the shop','camera',lambda d:d['shots'][2].update(eye=[2,1.5,8])); t('camera crosses the line','screen direction',lambda d:d['shots'][1].update(eye=[2.2,1.3,12.5])); t('magic with no law','world law',lambda d:d['forces'].append(dict(id='curse',kind='pull',pos=[0,0,0],strength=2,cause='a curse',supernatural=True)))
t('gap in time','timeline',lambda d:d['shots'][2].update(t0=5.9)); t('fact left out','missing fact',lambda d:d['places'][0].pop('source')); t('drawn too big','scale',lambda d:d['shots'][0]['shows'].append(dict(id='runner',t=1.5,height_px=600)))
t('a run at strolling speed','speed',lambda d:e(d,'runner')['path'].__setitem__(1,[2.8,-7,2.2,'runs home'])); t('stands in a shot by accident','continuity',lambda d:d['shots'][0].update(cast=[]))
q=lambda i,t:W.at(i,t)
drop=World(dict(laws=dict(gravity=9.81),places=[],entities=[dict(id='a',kind='object',size=[.1,.1,.1],material='metal',pos=[0,4.95,0],loose=True)],forces=[],lights=[],events=[],shots=[dict(id='s',t0=0,t1=3,eye=[0,1,-5],look=[0,1,0],fov=50)])); th=drop.hits[0]['t']; assert abs(th-(2*4.9/9.81)**.5)<.03,th; print(f'physics: 4.9 m drop lands at {th:.2f} s, theory 1.00 s'); assert drop.at('a',3)['rest'],'does not come to rest'
assert q('shop sign',8)['p'][1]<.6 and q('shop sign',8)['state']['condition']=='bent' and q('shop sign',8)['wet']>=0; assert np.allclose(q('shop sign',7)['p'],q('shop sign',8.4)['p'],atol=.02); print('memory: the sign stays where it fell, bent, across the cut')
assert q('leaf 1',8)['p'][0]-q('leaf 1',0)['p'][0]>1,'leaves ignore the wind'; assert abs(q('crate',8)['p'][0]-5.2)<.3,'heavy crate blown away'; print('one wind: leaves blow away, the crate stays'); assert any(s['ground']=='splash' for s in W.steps('runner')); assert q('runner',8)['wet']>.3; print('rain: runner is soaked, feet splash')
z=W.strand(lambda u:V(0,2,0),.5,3.5); assert z[-1][0]>.05; print('hair follows the same wind'); print('ALL PASS')
