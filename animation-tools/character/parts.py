"""THE PARTS OF AN ASSEMBLED HUMANOID: which drawn parts must be there, which joints each one spans, and which part joins which at what joint.
This is the vocabulary of `name` in parts-1. Costume parts (collar, coat tail, ...) are not listed here: the character's sheet names them.

A drawing whose costume merges two body parts still delivers them as two masks: the gate judges joints between parts."""
from collections import namedtuple

Part = namedtuple('Part', 'joints landmarks bones')         # end joints; landmarks the evidence must give; 3D lines that stand for the part's depth
CENTRE = {
    'head': Part(('head', 'head_top'), ('head', 'head_top'), (('head', 'head_top'),)),
    'neck': Part(('neck', 'head'), ('neck', 'head'), (('neck', 'head'),)),
    'torso': Part(('spine1', 'neck'), ('spine1', 'neck'), (('spine1', 'neck'), ('Lshoulder', 'Rshoulder'))),
    'pelvis': Part(('pelvis', 'spine1'), ('pelvis',), (('pelvis', 'spine1'), ('Lhip', 'Rhip'))),
}
FINGERS = ('thumb', 'index', 'middle', 'ring', 'little')
SIDED = {
    'upperarm': Part(('shoulder', 'elbow'), ('shoulder', 'elbow'), (('shoulder', 'elbow'),)),
    'forearm': Part(('elbow', 'wrist'), ('elbow', 'wrist'), (('elbow', 'wrist'),)),
    'hand': Part(('wrist', 'hand'), ('wrist', 'index1', 'little1') + tuple(f + '4' for f in FINGERS), (('wrist', 'hand'), ('hand', 'middle4'))),
    'thigh': Part(('hip', 'knee'), ('hip', 'knee'), (('hip', 'knee'),)),
    'shin': Part(('knee', 'ankle'), ('knee', 'ankle'), (('knee', 'ankle'),)),
    'foot': Part(('ankle', 'toe'), ('ankle', 'heel', 'toe'), (('heel', 'toe'), ('ankle', 'ball'))),
}
LIMBS = ('upperarm', 'forearm', 'thigh', 'shin')            # parts that are one straight bone: their drawn length can be compared with it
WIDE = LIMBS + ('neck', 'head')                             # parts whose drawn width the sheet's `widths` can be compared with
SEAMS = (('head', 'neck', 'head'), ('neck', 'torso', 'neck'), ('torso', 'pelvis', 'spine1'))
SIDED_SEAMS = (('upperarm', 'torso', 'shoulder'), ('forearm', 'upperarm', 'elbow'), ('hand', 'forearm', 'wrist'),
               ('thigh', 'pelvis', 'hip'), ('shin', 'thigh', 'knee'), ('foot', 'shin', 'ankle'))

BODY = {('C', n): p for n, p in CENTRE.items()}
for _s in 'LR':
    BODY.update({(_s, n): Part(tuple(_s + j for j in p.joints), tuple(_s + j for j in p.landmarks), tuple((_s + a, _s + b) for a, b in p.bones)) for n, p in SIDED.items()})


def seams(costume=()):
    """[((side, name), (side, name), joint)]: every pair of parts that must join, the costume's own included"""
    S = [(('C', a), ('C', b), j) for a, b, j in SEAMS]
    for s in 'LR': S += [((s, a), ('C' if b in CENTRE else s, b), s + j) for a, b, j in SIDED_SEAMS]
    for c in costume: S += [((c['side'], c['name']), (c['side'] if n in SIDED else 'C', n), c['anchor']) for n in c['joins']]
    return S
