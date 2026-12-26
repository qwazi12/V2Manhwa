"""Tabulates the owner-approved eight-pose run (pixel-studio pillar-09-run/cycle.py, used unmodified) for the film's figures.
python3 run_table.py PATH_TO_pillar-09-run -> run_table.json. Units: body height. x forward from the hips, y up from the ground, z to the figure's right."""
import sys,json; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1])
import cycle as K, numpy as np
OUT=__file__.replace('run_table.py','run_table.json'); H=K.MAN['H']; R=K.SIDES['R']; dy=K.MAN['ankle']/H-.04; N=16; T=dict(stride=8*K.WHO['Man']['v']/H,per_cycle=N,cycles=10,seeds={})
f=lambda v,d=0:[round(float(v[0]/H),5),round(float(v[1]/H-d),5),round(float(v[2]*R/H),5)]
for s in range(8):
    c=K.Cycle(K.MAN,1.0,s+1); L=[]
    for i in range(N*T['cycles']+1):
        q,_=c.at(8*i/N); L.append(dict(hip=f(q['hip'],dy),neck=f(q['neck'],dy),RF=f(q['legs']['R']['ankle'],dy),LF=f(q['legs']['L']['ankle'],dy),RH=f(q['arms']['R']['wr'],dy),LH=f(q['arms']['L']['wr'],dy),tw=[round(float(q['chest'][0]),2)],ang=[round(float(q['legs'][x]['ang']),2) for x in 'LR']))
    T['seeds'][s]=L
json.dump(T,open(OUT,'w')); print('stride',round(T['stride'],3),'body heights; phases',len(L))
