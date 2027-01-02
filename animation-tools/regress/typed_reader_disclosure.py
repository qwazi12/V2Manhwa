"""Inert negative cases. No enrolled identities, signed fixtures or raw reads."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from studio import typed_reader_disclosure as D


class Tests(unittest.TestCase):
    def test_additional_code_must_be_from_the_exact_normalizer(self):
        extensions = [dict(path='/inert/'+x+'.json',sha256=D.PC.sha(x.encode()))
                      for x in ('review','attest')]
        ids = ['src:review.json','src:attest.json']
        declared = {i:(Path(p['path']),'data',p['sha256']) for i,p in zip(ids,extensions)}
        i = 'src:studio/source_normalization.py'
        entry = D.RUN.R/'studio/source_normalization.py'
        for selected,record in (([],(entry,'code',None)),([i],(entry,'data',None)),
                                ([i],(entry.with_name('other.py'),'code',None)),
                                ([i],(Path('/inert/source_normalization.py'),'code',None))):
            with self.assertRaises(ValueError):
                D._extension_paths({},dict(declared,**{i:record}),
                                   {D.V.RS.READ:selected},ids,extensions)
        with self.assertRaises(ValueError):
            D._extension_paths({'old':(entry,'code',None)},declared,
                               {D.V.RS.READ:[]},ids,extensions)

    def test_no_substitute_marker_or_changed_original_graph(self):
        home = Path('/inert')
        initial = dict(name='inert',stages=[{}]*4)
        prefix = dict(initial,stages=[dict(id=str(n)) for n in range(15)])
        pin = D.PC.sha(D.V.RS.PF.canon(prefix))
        marker = dict(path=str(home/('project.next-'+pin+'.json')),sha256=pin)
        full = dict(initial,stages=prefix['stages']+[dict(id='later')],reader_prefix=marker)
        with patch.object(Path,'read_bytes',side_effect=AssertionError('early entry read')):
            for change in (dict(reader_prefix=dict(marker,path='/inert/other.json')),
                           dict(reader_prefix=dict(marker,requires_fresh_exact_scope=True)),
                           dict(stages=full['stages'][::-1]),dict(name='different')):
                with self.assertRaises(ValueError):
                    D._marker(dict(full,**change),initial,home)

    def test_later_publication_requires_complete_earned_reader_history(self):
        roots = {'input'}
        base = roots|{D.R.SN.SOURCE,D.ORDER,D.PAIR,*D.PRODUCTS,D.R.SN.READING}
        stage = dict(run=['worker'],makes=[dict(id='left'),dict(id='right')])
        project = dict(stages=[{}]*15+[stage])
        for found in (base|{'left'},base|{'unknown'},base-{'input'},
                      base-{D.R.SN.READING},base-{D.PAIR}):
            with self.assertRaises(ValueError):
                D._later(found,roots,project)
        with self.assertRaises(ValueError):
            D._later(base,roots|{D.R.SN.READING},project)

    def test_expansion_cannot_replace_a_disclosure_or_reading(self):
        roots = {'input','review','bundle'}
        sid = D.R.SN.READING
        base = roots|{D.R.SN.SOURCE,D.ORDER,D.PAIR,*D.PRODUCTS}
        for missing in (D.PAIR,*D.PRODUCTS):
            with self.assertRaises(ValueError):
                D._progress_after(base-{missing},roots,2,True)
        for extra,before,found in ((1,True,base|{sid}),(2,False,base),
                                   (2,True,base|{'extra'}),(3,True,base)):
            with self.assertRaises(ValueError):
                D._progress_after(found,roots,extra,before)
        with self.assertRaises(ValueError):
            D._progress_after(base,roots|{D.PAIR},2,True)

    def test_original_entry_rejects_an_extension_before_file_access(self):
        home = Path('/inert')
        for length in (13,15):
            with self.assertRaises(ValueError):
                D._pins(dict(stages=[{}]*length),{},{},home,home/'out')
        for length in (12,14,16):
            with self.assertRaises(ValueError):
                D._extensions(dict(stages=[{}]*length),home,home/'out')

    def test_aliased_or_non_native_extension_stops_before_resolution(self):
        home = Path('/inert')
        def root(role,file):
            path = str(home/file)
            return dict(id='src-'+role,department='intake',kind='data',files=[path],
                        assets={path:{'is':'exact caller-pinned '+role,'sha256':D.PC.sha(path.encode())}})
        review = root('reading-review','review.json')
        attest = root('reader-attestations','accountability.json')
        deps = ['src-story','source-normalization','src-reader-first','src-reader-second',
                review['id'],attest['id'],D.ORDER,*D.CR.BIND_KINDS]
        worker = dict(id='reading-normalization',needs=deps,
                      run=['{py}',D.RUN.NORMALIZATION_WORKER,'normalize-reading'])
        malformed = [[attest],[root('reading-review','out/overlap.json')],
                     [dict(review,department='other')],
                     [review,root('reader-attestations','REVIEW.json'),worker]]
        for change in (dict(needs=deps[:-1]),dict(guard_inputs=['extra']),dict(diagnostic=True),
                       dict(needs=deps[::-1]),dict(run=['{py}','arbitrary','normalize-reading'])):
            malformed.append([review,attest,dict(worker,**change)])
        with patch.object(Path,'resolve',side_effect=AssertionError('premature path resolution')):
            for tail in malformed:
                with self.assertRaises(ValueError):
                    D._extensions(dict(stages=[{}]*12+tail),home,home/'out')

    def test_gap_and_premature_completion(self):
        roots = {'a','b'}
        base = roots|{D.R.SN.SOURCE,D.ORDER,D.PAIR}
        for subset in ([D.PRODUCTS[1]],[D.PRODUCTS[0],D.PRODUCTS[2]],['other']):
            with self.assertRaises(ValueError):
                D._progress(base|set(subset),roots,True)
        for n in range(3):
            with self.assertRaises(ValueError):
                D._progress(base|set(D.PRODUCTS[:n]),roots,False)
        with self.assertRaises(ValueError):
            D._progress((base|set(D.PRODUCTS))-{D.PAIR},roots,False)

    def test_aliased_candidate_refused_lexically(self):
        home = Path('/inert')
        def root(role,files):
            return dict(id='src-'+role,kind='data',files=files,
                        assets={f:dict(sha256=D.PC.sha(f.encode())) for f in files})
        first,second = D.V.RS.PAIR
        stages = [{}]*6+[root(D.P.REVEALS,['/inert/a.json','/inert/b.json']),
                         root(first,['/inert/A.json']),root(second,['/inert/d.json'])]+[{}]*3
        with patch.object(Path,'resolve',side_effect=AssertionError('early path resolution')):
            with self.assertRaises(ValueError):
                D._pins(dict(stages=stages),dict(stages=stages[:4]),
                        dict(stages=stages[:6]),home,home/'out')

    def test_wrong_signed_filename_or_response_order(self):
        pins = [D.V._Pin('/inert/'+x+'.json',D.PC.sha(x.encode())) for x in 'abcd']
        roots = {p.path:dict(id=p.path,path=p.path,kind='data',sha256=p.sha256) for p in pins}
        commits = [dict(response_sha256=p.sha256) for p in pins[2:]]
        with patch.object(Path,'read_bytes',side_effect=AssertionError('early response read')):
            with self.assertRaises(ValueError):
                D._subjects(roots,pins[:2],pins[2:][::-1],commits)
            roots[pins[0].path]['sha256'] = pins[2].sha256
            with self.assertRaises(ValueError):
                D._subjects(roots,pins[:2],pins[2:],commits)

    def test_foreign_registered_order_cannot_open_response(self):
        class Inert:
            d = dict(artifacts={D.ORDER:dict(id=D.ORDER,path='../raw.json')})
        with patch.object(Path,'read_bytes',side_effect=AssertionError('early response read')):
            with self.assertRaises(ValueError):
                D._published(Inert(),D.ORDER,D.P.RO.PATH,{})

    def test_unsigned_inventory_stops_before_hashing(self):
        class Inert:
            trust = D.SG.PINNED.resolve()
            d = dict(releases=[],source=dict(scope={},authorised=False))
            def source_scope(self):
                raise AssertionError('premature source hashing')
        with self.assertRaises(ValueError):
            D._owner(Inert(),{},True)

    def test_partial_or_rolled_back_journal(self):
        pair = dict(scope={},work_order={},accepted_at='2027-01-01T00:00:00Z')
        docs = [dict(job_id=i,signed=dict(event=i)) for i in ('one','two')]
        for events,accepted in (({},True),({'one':'pending'},False),
                                ({'rcr:foreign':'wrong'},False)):
            with self.assertRaises(ValueError):
                D._slots(events,pair,docs,docs,accepted)


if __name__=='__main__':
    unittest.main()
