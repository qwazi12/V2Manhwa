"""FIXTURE, FOR TESTS ONLY. Two made-up bodies and a plain-shape mannequin painter, so the gates run on real pixels.
Nobody's design, no real character's proportions, never production art. Everything made with it is marked "fixture": true."""
import numpy as np

BODIES = {      # shares of standing height
    'tall': dict(height=1.80, ankle=.045, shin=.245, thigh=.245, trunk=.27, neck=.05, shoulders=.12, hips=.052, upper=.172, fore=.150, hand=.050, foot=.115, head_w=.095, bulk=1.),
    'small': dict(height=1.15, ankle=.045, shin=.200, thigh=.205, trunk=.27, neck=.035, shoulders=.115, hips=.055, upper=.150, fore=.130, hand=.050, foot=.120, head_w=.170, bulk=1.2),
}
COLOURS = dict(head=(214, 176, 148), neck=(214, 176, 148), torso=(70, 96, 150), pelvis=(82, 78, 96), upperarm=(98, 128, 180), forearm=(150, 172, 120), hand=(214, 176, 148),
               thigh=(120, 88, 110), shin=(150, 120, 80), foot=(80, 56, 44), collar=(196, 60, 60))


def offsets(b):
    """joint offsets of a body, metres, axes [left, up, forward]"""
    H = b['height']; O = {'spine1': (0, .06, 0), 'spine2': (0, .05, 0), 'chest': (0, .06, 0), 'neck': (0, b['trunk'] - .17 + .05, 0), 'head': (0, b['neck'], .004)}
    legs = b['ankle'] + b['shin'] + b['thigh'] + .01; O['head_top'] = (0, 1 - legs - sum(O[j][1] for j in O), 0)
    for s, x in (('L', 1), ('R', -1)):
        O.update({s + 'clavicle': (.012 * x, O['neck'][1] - .025, .008), s + 'shoulder': ((b['shoulders'] - .012) * x, 0, -.008), s + 'elbow': (0, -b['upper'], 0), s + 'wrist': (0, -b['fore'], 0), s + 'hand': (0, -b['hand'], 0),
                  s + 'hip': (b['hips'] * x, -.01, 0), s + 'knee': (0, -b['thigh'], 0), s + 'ankle': (0, -b['shin'], 0),
                  s + 'heel': (0, -b['ankle'], -.03), s + 'ball': (0, -b['ankle'], b['foot'] - .065), s + 'toe': (0, 0, .035)})
        for f, z, y, tilt, long in (('index', .019, .049, 9, 1.), ('middle', .0065, .051, 2, 1.1), ('ring', -.0065, .049, -5, 1.), ('little', -.019, .045, -13, .85)):
            c, t = np.cos(np.radians(tilt)), np.sin(np.radians(tilt)); O[f'{s}{f}1'] = (0, -y, z)
            for n, l in ((2, .022), (3, .014), (4, .012)): O[f'{s}{f}{n}'] = (-.0012 * x, -l * long * c, l * long * t)
        O.update({s + 'thumb1': (-.004 * x, -.012, .014), s + 'thumb2': (-.004 * x, -.012, .016), s + 'thumb3': (-.002 * x, -.011, .012), s + 'thumb4': (-.001 * x, -.010, .009)})
    return {j: [round(float(v) * H, 6) for v in o] for j, o in O.items()}


def widths(b):
    k = b['height'] * b['bulk']; W = dict(upperarm=.050, forearm=.042, thigh=.080, shin=.058, neck=.050, torso=.115, pelvis=.11, hand=.018, foot=.045)
    return {**{n: round(v * k, 5) for n, v in W.items()}, 'head': round(b['head_w'] * b['height'], 5), 'finger': round(.0092 * b['height'], 5)}
