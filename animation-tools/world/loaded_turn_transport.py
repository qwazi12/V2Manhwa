"""Embed exact authored angular sublegs between native pickup and placement."""
import numpy as np
from world import rigid_angular as A,prop_transport as P
FORMAT='supported-angular-transport-1'
def trajectory(clock,source,destination,height,ph,mass,path,cal,geometry):
    P.need(set(ph)=={'take_load','raise','carry','lower','unload'},'complete angular pickup/route/place phases required')
    a,b,e,c,d=[P.interval(ph[k],clock.terminal_i,k) for k in ('take_load','raise','carry','lower','unload')]
    P.need(b[1]==e[0] and e[1]==c[0],'angular route not exactly between source lift and placement')
    R=A.trajectory(path,cal,geometry);P.need(path['source_binding']['native_origin_i']==e[0] and R['clock'].hz==clock.hz and R['clock'].samples_n==e[1]-e[0]+1 and cal['mass_kg']==mass,'angular clock or calibrated mass differs')
    v0=P.vector(source);v1=P.vector(destination);peak=max(v0[1],v1[1])+height
    P.need(np.max(np.abs(R['origin'][0]-[v0[0],peak,v0[2]]))<1e-8 and np.max(np.abs(R['origin'][-1]-[v1[0],peak,v1[2]]))<1e-8 and np.max(np.abs(R['R'][0]-np.eye(3)))<1e-8,'angular route endpoints not physically continuous with supported prop')
    base=P.trajectory(clock,source,destination,height,{k:v for k,v in ph.items() if k!='carry'},mass)
    n=clock.samples_n;ro=np.broadcast_to(np.eye(3),(n,3,3)).copy();tau=np.zeros((n,3));com=np.asarray(cal['com_local_m']);q=slice(e[0],e[1]+1)
    for k,key in [('pos','origin'),('acc','acc'),('vel','vel')]:base[k][q]=R[key]
    ro[q]=R['R'];ro[e[1]:]=R['R'][-1];tau[q]=R['torque']
    # Placement is purely vertical from the exact angular endpoint, not
    # an additional hidden horizontal relocation during lowering.
    t=np.arange(c[1]-c[0]+1)/(c[1]-c[0]);T=(c[1]-c[0])/float(clock.hz);z=R['origin'][-1];D=v1-z;sl=slice(c[0],c[1]+1)
    base['pos'][sl]=z+np.outer(t**3*(10-15*t+6*t*t),D);base['vel'][sl]=np.outer(30*t*t*(1-t)**2,D)/T;base['acc'][sl]=np.outer(60*t*(1-t)*(1-2*t),D)/T**2
    base['hand'][b[0]:c[1]+1]=mass*(base['acc'][b[0]:c[1]+1]+[0,P.G,0]);P.need(np.min(base['hand'][:,1])>=0,'angular transport asks unsupported downward force')
    P.need(np.max(np.abs(base['hand']+base['base'][:,None]*[0,1,0]-mass*(base['acc']+[0,P.G,0])))<1e-8,'angular force transfer does not balance')
    base.update(R=ro,torque=tau,com=base['pos']+np.einsum('nij,j->ni',ro,com));return base
