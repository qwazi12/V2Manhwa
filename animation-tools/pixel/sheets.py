"""Review sheets for a pixel run (pixsheet-1).   python3 pixel/sheets.py OUT_DIR PROJECT.json [--panels DIR] [--grey DIR]

  contact-sheet.jpg     every Nth frame in order, numbered, with shot and the frame each lead is posed from
  compare.jpg           for the project's chosen frames: source panel | Blender blocking | pixel frame
  compare.mp4           Blender blocking beside the pixel clip, same frames, same speed
Panels and blocking are optional inputs supplied at run time; a missing one is drawn as a labelled empty cell, never silently dropped.
"""
import json, sys, os, subprocess
import numpy as np, cv2

def arg(A, k, d=None): return A[A.index(k) + 1] if k in A else d
def label(im, txt, y=14, col=(255, 255, 255)):
    cv2.putText(im, txt, (5, y), cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, txt, (5, y), cv2.FONT_HERSHEY_SIMPLEX, .42, col, 1, cv2.LINE_AA); return im
def fit(im, w, h, bg=24):
    c = np.full((h, w, 3), bg, np.uint8)
    if im is None: return label(c, 'not supplied', h // 2, (120, 160, 255))
    s = min(w / im.shape[1], h / im.shape[0]); r = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_AREA)
    y, x = (h - r.shape[0]) // 2, (w - r.shape[1]) // 2; c[y:y + r.shape[0], x:x + r.shape[1]] = r; return c

def main():
    A = sys.argv[1:]; OUT = A[0]; proj = json.load(open(A[1])); panels = arg(A, '--panels'); grey = arg(A, '--grey'); PX = OUT + '/px'
    rec = json.load(open(PX + '/frames.json')); FR = rec['frames']; fs = [r['f'] for r in FR]; W, H = rec['width'], rec['height']
    # contact sheet
    step = max(1, len(fs) // 40); pick = FR[::step]; cols = 6; tiles = []
    for r in pick:
        im = cv2.resize(cv2.imread('%s/small/%04d.png' % (PX, r['f'])), (W * 2, H * 2), interpolation=cv2.INTER_NEAREST)
        label(im, 'f%d  %s  t=%.2fs' % (r['f'], r['shot'], r['t'])); label(im, 'posed from ' + ' '.join('%s:%d' % (a[:4], r['pose_from'][a]) for a in proj['leads'] if a in r['pose_from']), H * 2 - 6, (200, 230, 255)); tiles.append(im)
    while len(tiles) % cols: tiles.append(np.full_like(tiles[0], 24))
    cv2.imwrite(OUT + '/contact-sheet.jpg', np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 93])
    # comparison rows
    gf = lambda f: cv2.imread('%s/%04d.jpg' % (grey, f)) if grey else None
    rows = []; cw, ch = 768, 432
    for c in proj.get('compare', []):
        pn = cv2.imread(os.path.join(panels, c['panel'] + '.png')) if panels and c.get('panel') else None
        a = fit(pn, 300, ch); label(a, ('source ' + c['panel']) if c.get('panel') else 'no source panel for this moment (new staging)')
        b = fit(gf(c['f']), cw, ch); label(b, 'Blender blocking f%d' % c['f'])
        p = cv2.resize(cv2.imread('%s/small/%04d.png' % (PX, c['f'])), (cw, ch), interpolation=cv2.INTER_NEAREST); label(p, 'pixel output f%d' % c['f'])
        rows.append(np.hstack([a, b, p]))
    if rows: cv2.imwrite(OUT + '/compare.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 93])
    # side-by-side video
    if grey and all(os.path.exists('%s/%04d.jpg' % (grey, f)) for f in fs):
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-start_number', str(fs[0]), '-i', grey + '/%04d.jpg', '-framerate', '24', '-start_number', str(fs[0]), '-i', PX + '/big/%04d.png', '-frames:v', str(len(fs)),
                            '-filter_complex', '[0:v]scale=960:540[a];[1:v]scale=960:540:flags=neighbor[b];[a][b]hstack', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', OUT + '/blocking-and-pixel-compare.mp4'], capture_output=True, text=True)
        if r.returncode: sys.exit(r.stderr[-1500:])
    print('SHEETS done')

if __name__ == '__main__': main()
