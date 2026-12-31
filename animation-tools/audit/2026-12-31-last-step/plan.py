"""SHOT PLAN, RECONSTRUCTED AFTER THE FACT (audit only). The sample had no plan: these are its shot times and camera table (stage3d.py SHOTS) in the
studio's format. Size, angle and move are what the camera table does. beat, feel, why, compose, light and STATES were never written, so they are left out
and the gates say so. meet= holds are the ones the sample intended (events in move.py)."""
P = dict
SHOTS = [
 P(id='A', t=(0., 2.), panel='new', size='full', angle='eye', move='tracking', focus='P', extra=['H']),
 P(id='B', t=(2., 2.62), panel='new', size='insert', angle='eye', move='truck', focus='P', part='Lankle'),
 P(id='C', t=(2.62, 3.08), panel='new', size='medium', angle='eye', move='truck', focus='H'),
 P(id='N', t=(3.08, 3.5), panel='new', size='close-up', angle='eye', move='static', focus='H'),
 P(id='T', t=(3.5, 4.), panel='new', size='full', angle='eye', move='dolly in', focus='P', extra=['H']),
 P(id='D', t=(4., 5.6), panel='new', size='full', angle='eye', move='dolly in', focus='P', extra=['H'], meet=[('H', 'Rhand'), ('P', 'Rwrist')]),
 P(id='E', t=(5.6, 7.), panel='new', size='insert', angle='eye', move='static', focus=None, extra=[], contact=[('H', 'Rhand'), ('P', 'Rwrist')], meet=[('P', 'Lhand'), ('H', 'Rwrist')]),
 P(id='F', t=(7., 8.6), panel='new', size='full', angle='eye', move='truck', focus='P', extra=['H'], contact=[('H', 'Rhand'), ('P', 'Rwrist'), ('P', 'Lhand'), ('H', 'Rwrist')], release=[('P', 'Lhand', 'she is on the deck')]),
 P(id='G', t=(8.6, 10.), panel='new', size='medium', angle='eye', move='dolly in', focus='P', extra=['H'], release=[('H', 'Rhand', 'let go'), ('P', 'Lhand', 'let go')])]
