"""need_pass(image, frame, log): every later step calls this. Raises unless this exact file passed the image gate."""
import json
from pathlib import Path
from hashlib import sha256
def need_pass(image,frame,log):
    f=Path(log)/'approved'/f"{frame.replace(' ','_')}.json"
    if not f.exists(): raise SystemExit(f'LOCKED: {frame} has not passed the anatomy gate')
    if json.loads(f.read_text())['sha256']!=sha256(Path(image).read_bytes()).hexdigest(): raise SystemExit(f'LOCKED: {frame} was changed after it passed; check it again')
