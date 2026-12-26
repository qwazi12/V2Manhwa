import json,hashlib,os
from pathlib import Path
P=os.environ['MANHWA_PROJECT']+'/crops/'   # folder of the chapter's project (crops/, pages/)
A='ai-art/03-storyboard/'; F=[]; Q=[(0,0,.4988,.498),(.5012,0,1,.498),(0,.5025,.4988,1),(.5012,.5025,1,1)]
def m(k,box,sec,shot,what,moves): F.append(dict(id=k,shot=shot,kind='manhwa',image=f'{P}page{k[:3]}_panel_{k[4:]}.png',box=box,seconds=sec,what=what,moves=moves))
redo={9:0,10:1,15:2,20:3}
def n(i,sec,shot,what,moves,note=''):
    g,b=(f'{A}redo/grid-7.png',Q[redo[i]]) if i in redo and Path(__file__).parent.parent.joinpath(A,'redo/grid-7.png').exists() else (f'{A}grid-{(i-1)//4+1}.png',Q[(i-1)%4])
    H=Path(__file__).resolve().parent; r=H.parent/f'ai-art/04-redraws/new-{i:02d}.png'; j=H/f'ch34/redraw-gate/new_{i:02d}.json'; done=False
    if r.exists() and j.exists():                      # a redraw goes on the sheet only when this exact file passed
        d=json.loads(j.read_text()); done=d['verdict']=='PASS' and d['sha256']==hashlib.sha256(r.read_bytes()).hexdigest()
    if done: g,b,note=f'ai-art/04-redraws/new-{i:02d}.png',(0,0,1,1),''
    F.append(dict(id=f'new {i:02d}',shot=shot,kind='new',image=g,box=None if done else list(b),seconds=sec,what=what,moves=moves,note=note,redrawn=done or (i in redo and 'redo/' in g)))
s='1 Fall back'
n(1,.8,s,'Red light hits the hero\'s face.','eyes widen, hair pulled right')
m('004_001',[0,.25,1,.62],1.0,s,'He lunges and shouts for everyone to fall back.','mouth, arm, whole body forward')
n(2,.8,s,'He sweeps his group back.','arm sweep, heads turn')
m('004_002',[0,.25,1,.8],1.2,s,'The ancestor sits still inside a flat spinning disc.','rings turn, stones circle; he does not move')
s='2 Drawn in'
n(3,1.2,s,'The disc spreads. The group runs left.','six runs, each different; disc grows')
m('004_003',[0,.27,1,.7],1.2,s,'The Emperor begs his ancestor to spare him.','scream, clawing hand, crown beads')
n(5,.8,s,'He is dragged across the stone.','fingers scrape, body slides right')
n(6,.7,s,'Two retainers lift off the ground.','feet leave stone, robes stream')
m('004_004',[.3,.22,1,.7],.7,s,'Retainers are swept up.','arms flung, bodies turn over')
m('004_005',[0,.38,1,.95],.5,s,'More are taken.','tumbling')
m('004_006',[0,0,1,.7],.6,s,'One screams.','mouth, reaching hand')
s='3 Run'
m('004_007',[0,.35,1,1],.7,s,'The red tears across the paving.','wave front, stones lift')
n(7,1.0,s,'The wave comes after the group.','run cycles, stones fly')
n(4,1.2,s,'Running hard. The hero is last.','feet hit stone, cloth pulled back','the two leading runners step alike; give each their own timing')
n(8,.7,s,'He looks back.','head turn, eyes')
n(9,.8,s,'They leap backward, facing it.','push off, knees tuck, arms out')
n(10,.9,s,'They land and skid.','hands and heels scrape, dust')
s='4 Hold on'
m('005_001',[0,.22,1,.8],1.6,s,'Hero and five disciples brace against the pull.','slipping, hair and cloth pulled to the red')
n(11,.8,s,'The ponytail disciple slips.','feet slide right, arm out')
n(12,1.0,s,'The hero braces the disciple\'s back.','step in, arm takes the weight')
n(13,.8,s,'The edge creeps closer.','disc edge, stones lift')
n(14,.7,s,'His foot slides back.','foot slides, stone cracks','scrape marks look like claws; make them uneven')
m('006_001',[0,.17,1,.72],1.4,s,'"If this keeps up, everyone will be drawn in!"','jaw, eye, neck strain, sweat')
s='5 The strike'
n(15,.6,s,'Cold blue light touches his face.','light sweeps over him, eye moves')
n(16,.7,s,'A point of light gathers in the clouds.','light grows, clouds part')
m('006_002',[0,.18,1,.82],.5,s,'The beam hits the ground.','beam lands, stones burst')
m('006_003',[0,.4,1,1],.4,s,'It explodes in the red.','burst grows')
n(17,.9,s,'The blast throws them left. He shields the disciple.','bodies thrown, robes snap')
m('006_004',[0,.03,1,.6],.8,s,'The red falls in front of the gate.','red drops, blood hangs then falls')
n(18,1.2,s,'The disc dies. Dust turns blue.','red thins, stones drop')
s='6 Who is it?'
n(19,1.4,s,'The group lies in blue haze. The hero gets up.','coughs, push up on one knee')
n(20,1.2,s,'He hears someone.','head turns, shoulders set')
m('006_005',[0,.16,.84,.86],1.0,s,'"Who is it?"','eye turns right, lips part')
m('006_006',[.16,.25,1,.95],1.8,s,'A hunched figure staggers out of the haze.','two uneven steps')
n(21,.8,s,'He knows him.','eyes widen, mouth opens')
s='7 Younghoon'
m('006_007',[0,.2,1,.7],1.8,s,'Younghoon: "I was sure I killed him."','cough, sway, speech')
m('007_001',[0,.12,1,.88],.9,s,'His head snaps back. Blood.','head back, balance goes')
n(22,.8,s,'His knees give.','knees fold, body tips')
n(23,.8,s,'The hero runs to him.','sprint, arm reaches')
n(24,1.0,s,'He gets under him and takes the weight.','weight drops, knees take it')
m('008_001',[0,.29,1,.8],2.0,s,'"His wounds are severe."','breath, hand tightens, blood drips')
json.dump(dict(title='Chapter 34: from "Fall back!" to the catch',root=str(Path(__file__).parent.parent),gates=['chapter-analyser/ch34/story-gate','chapter-analyser/ch34/redraw-gate'],frames=F),open('ch34/board.json','w'),indent=1,ensure_ascii=False)
