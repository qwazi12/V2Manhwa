"""Shared declaration checks for typed_cast_projection. Not a suite.

Reuses the prepared, unsigned graph. Never enters the live verification path.
"""
from copy import deepcopy

from studio import provider_attestation as PA, provider_settlement_stage as PBS, typed_actor_view_roles as R


def check(test,project,home,scope,rules,graph):
    """Call only after the existing one-scene projection has checked the cast."""
    TD,TR = R.TD,R.TR
    who, = scope['cast']
    bound = scope['bindings']
    mapped,_ = PBS._groups(rules,bound,graph,scope)
    before = deepcopy(mapped)
    producers,tools = R.shared_producers(project,scope,rules,graph,mapped)
    test.assertEqual(len(producers),11)
    test.assertTrue(producers.keys()<=set(scope['auxiliary']))
    test.assertEqual(set(tools),{'design-tool-'+k for k in PA.KINDS})
    for key,item in tools.items():
        test.assertEqual(item['evidence'],bound['scene-'+key])
        test.assertEqual([item['request']],mapped[TD.ROLE])
    for key in (*producers.values(),*('scene-'+k for k in tools)):
        with test.subTest(reused=key),test.assertRaises(ValueError):
            R.shared_producers(project,scope,rules,graph,{**mapped,key:mapped[TD.ROLE]})
    test.assertIsNone(R.declarations(project,home,scope,rules,graph,mapped))
    test.assertEqual(mapped,before)

    # The component request is a real, separately guarded producer of
    # the same kind for this actor. It cannot supply the cast request.
    substitute = bound['component-provider-request@'+who]
    test.assertNotEqual(mapped[TD.ROLE],substitute)
    test.assertEqual(graph[1][substitute[0]][0]['kind'],TD.PRQ.KIND)
    record,billing,_,_ = PBS.roles(TD.ROLE)
    for fault,exchange in (
        ('foreign producer',{TD.ROLE:substitute}),
        ('swapped billing roles',{record:mapped[billing],billing:mapped[record]}),
    ):
        with test.subTest(declaration=fault),test.assertRaises(ValueError):
            R.declarations(project,home,scope,rules,graph,{**mapped,**exchange})

    sources,raw = mapped[TR.SOURCE],mapped[TR.RAW]
    test.assertGreater(len(sources),1)
    test.assertEqual(len(raw),len(sources))
    for fault in ('foreign actor','wrong selected return'):
        doc = deepcopy(project)
        by = {st['id']:st for st in doc['stages']}
        if fault=='foreign actor':
            # Keep both descriptions equal so that equality alone cannot pass.
            other = TD.OA.entity(scope['source_sha256'],who+'-other')
            for i in (sources[0],raw[0]):
                draws = by[i]['makes'][0]['draws']
                test.assertNotEqual(draws['actor'],other)
                draws['actor'] = other
        else:
            # Both sources are declared. Only one belongs to this exact job.
            for field in ('needs','inputs'):
                row = by[raw[1]][field]
                test.assertEqual(row[-1],sources[1])
                row[-1] = sources[0]
        changed = TR._graph(doc,home)
        altered,_ = PBS._groups(rules,bound,changed,scope)
        with test.subTest(declaration=fault),test.assertRaises(ValueError):
            R.declarations(doc,home,scope,rules,changed,altered)
    test.assertEqual(mapped,before)
