"""WHAT THIS DEPARTMENT DOES NOT MODEL. The skeleton, the parts and the gates here are a simplified body. This file says where they stop, so a shot that needs
more is held for a person instead of passing on a check nobody made.

    NOT_MODELLED                     one row for each thing: species, name, state (absent | approximate), needed_when, what
    MODELLED                         what a shot may ask for that the gates do judge
    check_needs(who, species, needs) CHR-01: needs is the list of names a shot depends on, from the plan. Everything not in MODELLED is NEEDS REVIEW.

absent: there is no joint, part or rule for it. approximate: something stands in for it, simpler than the real thing.
The names of facial features are those of studio/obligations.py. The list was written by hand from reading the code here: a thing that is in neither list is unknown,
and unknown is NEEDS REVIEW too."""
from common import Tally, register, stamp

VERSION = 'chr-1'
SPECIES = ('human',)
MODELLED = {'human': ('upperarm', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'torso', 'pelvis', 'neck', 'head', 'finger', 'thumb', 'spine-bend', 'elbow-bend', 'knee-bend', 'hip-bend', 'ankle-bend', 'wrist-bend')}
_CLOSE = 'the face is large enough to read, or the character speaks, looks at something or reacts'
_ROWS = (
    # name, state, needed when, what is and is not there
    ('eye', 'absent', _CLOSE, 'no eye, lid or gaze. The head only has a direction'),
    ('brow', 'absent', _CLOSE, 'no brow'),
    ('mouth', 'absent', _CLOSE, 'no lips, teeth or tongue, and no mouth shapes'),
    ('jaw', 'absent', 'speech, a shout, a bite, a blow to the face', 'no jaw joint: the head is one rigid piece'),
    ('nose', 'absent', _CLOSE, 'not checked in any view'),
    ('ear', 'absent', _CLOSE, 'not checked in any view'),
    ('hair', 'absent', 'hair is seen, moves or covers something', 'no part, no length and no movement: it only counts as drawn ink'),
    ('face', 'absent', _CLOSE, 'which way the face looks, and its expression, are not judged in an assembled picture; the sheet only shows that expression drawings exist'),
    ('separate-toes', 'absent', 'a bare foot, toes gripping or spreading', 'one block of toes turns at the ball of the foot'),
    ('foot-arch', 'absent', 'a bare foot rolling or gripping', 'the foot is rigid from heel to ball'),
    ('shoulder-blade', 'absent', 'a bare or tight back, an arm raised past the shoulder, hanging or pushing', 'no blade. The collarbone turns, but no limit is known for it'),
    ('shoulder', 'approximate', 'an arm raised past the shoulder, or a shoulder seen close', 'one ball joint and one collarbone joint. Their shared movement is not coupled, and the outline there is only checked for touching'),
    ('forearm-twist', 'approximate', 'a bare forearm turning, a twist of the wrist seen close', 'turning is put wholly at the elbow. The two bones crossing, and skin or sleeve twisting along the arm, are not there'),
    ('thumb-base', 'approximate', 'a precise grip, a pinch, a thumb seen close', 'two axes that no source confirms for this body'),
    ('palm-cupping', 'absent', 'a hand closing round something, or cupped', 'the palm is one rigid plate'),
    ('spine-detail', 'approximate', 'a bare back, a strong arch or twist', 'three joints stand for the whole trunk'),
    ('neck-detail', 'approximate', 'a throat or nape seen close', 'one joint and one rounded bar'),
    ('muscle', 'absent', 'bare or tightly dressed limbs under load', 'no bulge, no fold and no change of volume: a limb keeps its width'),
    ('breathing', 'absent', 'a held shot, exhaustion, a hit to the body', 'the chest has a fixed size'),
    ('cloth', 'absent', 'loose clothing, a coat, a skirt, a cape', 'costume parts have an attachment joint but no shape, size or movement'),
    ('wound', 'absent', 'injury, blood, bandage', 'no part and no rule'),
)
NOT_MODELLED = [dict(species='human', name=n, state=s, needed_when=w, what=t) for n, s, w, t in _ROWS] + \
    [dict(species='any other', name='whole-body', state='absent', needed_when='a character that is not human is in the shot', what='animals, creatures, machines and bodies with other limbs have no skeleton, no parts list and no limits here')]
WANT = {'CHR-01': 'everything about the body that the shot depends on is modelled and judged here'}


def missing_for(species, name):
    """the row that says why `name` is not covered, or None when it is modelled"""
    if species not in SPECIES: return NOT_MODELLED[-1]
    if name in MODELLED[species]: return None
    return next((r for r in NOT_MODELLED if r['species'] == species and r['name'] == name), None) or dict(species=species, name=name, state='unknown', needed_when='', what='neither listed as modelled nor as missing')


def check_needs(who, species, needs, shot='all', sha256='', source='plan'):
    """needs: names the shot depends on. None, or an empty list, is not an answer: some part of a body is always needed when it is in a shot."""
    if isinstance(needs, str) or not isinstance(needs, (list, tuple)) or not needs: needs = []
    names = list(dict.fromkeys(str(n) for n in needs)); s = Tally('CHR-01', who, WANT['CHR-01'], names or ['needs'], 'need')
    if not names: s.ask('needs', 'the plan does not say which parts of the body this shot depends on')
    for n in names:
        r = missing_for(species, n)
        if r is None: s.ok(n)
        else: s.ask(n, f"{r['state']} for {species}: {r['what']}")
    return stamp(s.close(f'{len(names)} needs, all modelled'), 'shot needs', sha256, 'character/notmodelled.py', VERSION, source, shot=shot)


REGISTRY = [register('CHR-01', WANT['CHR-01'], 'every character in every shot', ['plan: what the shot needs of the body'], 'need', 'none', 'exact, against a list written by hand', ['f2_character:needs all modelled'],
                     ['f2_character:needs something not modelled', 'f2_character:needs of an unknown kind or species'])]
