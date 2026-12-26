"""Clean reference crops from the original pages (lettering avoided where possible)."""
import cv2,glob,os
P=os.environ['MANHWA_PROJECT']+'/pages/%s.webp'   # folder of the chapter's project (crops/, pages/)
C=dict(hero_profile=('006',0,330,900,1330),hero_eye=('006',60,8950,720,10250),hero_shout=('004',0,740,900,2460),hero_full=('008',400,640,900,2080),hold=('005',0,420,900,1900),catch=('008',0,640,900,2080),hero_calm=('008',330,13780,900,14810),
 yh_far=('006',160,11050,900,12400),yh_front=('006',0,13240,900,14850),yh_back=('007',0,100,900,1400),beam=('006',0,2630,900,4050),boom=('006',0,5250,900,6500),boom2=('006',0,4700,900,8010),storm=('004',0,3190,900,4780),wave=('004',0,14500,900,16000),palace=('002',0,6100,900,7900))
for k,(p,x0,y0,x1,y1) in C.items():
    m=cv2.imread(P%p)[y0:y1,x0:x1]; s=min(1,1400/max(m.shape[:2])); cv2.imwrite(f'refs/{k}.png',cv2.resize(m,None,fx=s,fy=s,interpolation=3))
