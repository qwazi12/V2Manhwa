import copy; from plan_gate import check
arm=dict(doing='hanging relaxed',offscreen=False,holds='',shoulder_raise=10,elbow_bend=15,wrist_bend=0,palm_faces='thigh',contact='')
leg=dict(doing='carrying weight',offscreen=False,hip_bend=5,knee_bend=5,ankle_bend=0,foot_points_yaw=0,contact='flat',x_from_pelvis_m=.15)
c=dict(who='Hero',species='human',pelvis_yaw=0,spine_twist=0,spine_bend=0,neck_turn=0,neck_tilt=0,gaze_yaw=0,gaze_at='camera',state='standing',mass_centre_x_from_pelvis_m=0,balance_reason='',left_arm=arm,right_arm=copy.deepcopy(arm),left_leg=leg,right_leg=dict(leg,x_from_pelvis_m=-.15),hair_streams='right',cloth_streams='right',stream_reason='',reacting_to='the pull',expression='calm',touched_by=[],dominant_hand='right',costume_marks=['white collar'],change_reason='')
P=dict(frame='t',seconds_since_previous=.1,shot='',camera='',main_force=dict(name='pull',pushes_or_pulls_to='right'),characters=[c]); assert check(P)==[],check(P)
def t(name,part,**k):
    p=copy.deepcopy(P); x=p['characters'][0]
    for a,v in k.items():
        q=x; *h,l=a.split('__')
        for i in h:q=q[i]
        q[l]=v
    r=check(p,P); assert any(part in b['body_part'] for b in r),(name,r); print('caught:',name)
t('head turned backwards','neck turn',neck_turn=150,gaze_yaw=150); t('elbow bends backwards','elbow',left_arm__elbow_bend=-40); t('knee bends backwards','knee',right_leg__knee_bend=-30)
t('looks where the head cannot','eyes',gaze_yaw=120); t('foot points backwards','left foot',left_leg__foot_points_yaw=170); t('falls over while standing','balance',mass_centre_x_from_pelvis_m=.5)
t('airborne with a planted foot','feet',state='airborne'); t('hair against the wind','hair',hair_streams='left'); t('arm not explained','left arm',left_arm__doing='unknown'); t('sword appears from nowhere','right_arm',right_arm__holds='sword')
t('changes dominant hand','dominant',dominant_hand='left'); t('collar vanishes','costume',costume_marks=[]); t('unknown creature','whole body',species='dragon'); t('spins too fast','pelvis',pelvis_yaw=170,gaze_yaw=170,left_leg__foot_points_yaw=170,right_leg__foot_points_yaw=170); t('leg too long','left_leg',left_leg__x_from_pelvis_m=1.6)
p=copy.deepcopy(P); d=copy.deepcopy(c); d['who']='Disciple'; p['characters'][0]['left_arm']['contact']='Disciple back'; p['characters'].append(d); assert any(b['body_part']=='reaction' for b in check(p)); print('caught: touched but no reaction'); print('ALL PASS')
