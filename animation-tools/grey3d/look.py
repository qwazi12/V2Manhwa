import cv2,glob,json,sys,numpy as np
B=json.load(open('bake.json')); I=[]
for p in sorted(glob.glob(sys.argv[1]+'/*.jpg')):
    q=B['frames'][int(p[-8:-4])]; m=cv2.resize(cv2.imread(p),(384,216),interpolation=3); cv2.putText(m,f"{q['n']} {q['t']:.2f}",(5,15),0,.45,(0,0,160),1,16); I.append(m)
while len(I)%6: I.append(I[0]*0)
cv2.imwrite(sys.argv[2],np.vstack([np.hstack(I[k:k+6]) for k in range(0,len(I),6)]))
