import cv2; import sheets as S; from common import ask; O=S.O
m=cv2.imread(str(O/'plates/K.png')); h,w=m.shape[:2]
ask(O/'work','K1',None,f"""Use your built-in image generation tool to make ONE picture and save it as K1.png in this folder, {w}x{h}. At most two tries. Do not install or browse.
Image 1 is a painted background. Edit it: remove every loose beam, plank, tile and stone lying on the courtyard floor, leaving clean paving with its joints. Everything else, camera, palace, roof, sky, colours and line, stays exactly the same and in exactly the same place. No people, no text.""",[O/'plates/K.png'],draw=True)
k=cv2.imread(str(O/'work/K1.png')); cv2.imwrite(str(O/'plates/K1.png'),cv2.resize(k,(w,h),interpolation=cv2.INTER_CUBIC))
