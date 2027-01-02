"""Numeric declarations only. No files, observer, receipts, grants or pixels."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import articulation_acquisition as A
from character import assembly as AS
from regress.source_fixture_helpers import pin
from studio import department_graph as DG, lineage


def row(job,mode,i,parents,unit=None):
    params=dict(job=job,output_id=i)
    if unit is not None:
        params['unit']=unit
    worker,dept,makes=DG.declaration(mode,i,params)
    ids=[p['id'] for p in parents]
    st=dict(id=i,department=dept,needs=ids[:],inputs=ids,guard_inputs=[],
            run=['{py}',worker,mode],makes=makes,retries=0)
    a=dict(pin(i,mode,A.W.sha(i.encode())),draft=False,
           parents=[{k:p[k] for k in ('id','version','fp','sha256')} for p in parents])
    a['path']=f".store/{i}/{lineage.key_of(st,a)}-0123456789ab-1/{makes[0]['path']}"
    return st,a


def fixture():
    job='7'*64
    observer=pin('observer',A.AO.JOB)
    acquisition=pin('acquisition',A.ACQUIRE,'2'*64)
    refs={}
    rows=[]
    for n,u in enumerate(('actor.L.hand','actor.R.hand')):
        st,a=row(job,A.AO.VISIBLE,f'mask-{n}',[observer,acquisition],u)
        refs[u]=dict(path=A.mask_path(job,u),sha256=a['sha256'])
        rows.append((st,a))
    return job,refs,observer,acquisition,rows


class Tests(unittest.TestCase):
    def test_registered_resolution_preserves_logical_names(self):
        data=fixture()
        before=deepcopy(data)
        paths=A._visible_map(*data)
        self.assertEqual(data,before)
        self.assertEqual(paths,{u:dict(path=a['path'],sha256=a['sha256'])
                                for u,(_,a) in zip(data[1],data[-1])})
        self.assertEqual(A._visible_map(*data[:-1],data[-1][::-1]),paths)
        parts=[dict(id=u,visible=v,amodal=None,landmarks={}) for u,v in data[1].items()]
        parts.append(dict(id='actor.C.head',visible=None,amodal=None,landmarks={}))
        ev=dict(observed=dict(parts=parts,source='observer'))
        original=deepcopy(ev)
        self.assertEqual(AS.visible_store_map(ev,paths),paths)
        for mutate in (lambda p:p.pop('actor.L.hand'),
                       lambda p:p.update(extra=p['actor.R.hand']),
                       lambda p:p['actor.L.hand'].update(p['actor.R.hand']),
                       lambda p:p['actor.L.hand'].update(sha256='0'*64),
                       lambda p:p['actor.L.hand'].update(path=data[1]['actor.L.hand']['path']),
                       lambda p:p['actor.L.hand'].update(extra=1)):
            bad=deepcopy(paths)
            mutate(bad)
            with self.assertRaises(ValueError):
                AS.visible_store_map(ev,bad)
        self.assertEqual(ev,original)

    def test_wrong_producer_or_parent(self):
        for mutate in (lambda s,a:s.update(diagnostic=True),
                       lambda s,a:s.update(run=['{py}','foreign.py',A.AO.VISIBLE]),
                       lambda s,a:s['inputs'].reverse(),
                       lambda s,a:s.update(guard_inputs=['other']),
                       lambda s,a:s['makes'][0].update(id='different'),
                       lambda s,a:s['makes'][0].update(path=A.mask_path('5'*64,'actor.L.hand')),
                       lambda s,a:a.update(draft=True),
                       lambda s,a:a.update(kind=A.AO.AMODAL),
                       lambda s,a:a['parents'].reverse(),
                       lambda s,a:a['parents'][0].update(id='other-observer'),
                       lambda s,a:a['parents'][1].update(id='other-acquisition'),
                       lambda s,a:a['parents'][1].update(version=True),
                       lambda s,a:a['parents'][1].update(fp='0'*64),
                       lambda s,a:a['parents'][1].update(sha256='0'*64)):
            data=fixture()
            mutate(*data[-1][0])
            with self.assertRaises(ValueError):
                A._visible_map(*data)

    def test_logical_and_registered_roster_attacks(self):
        for mutate in (lambda refs,rows:rows.pop(),
                       lambda refs,rows:rows.__setitem__(1,rows[0]),
                       lambda refs,rows:refs.update(extra=next(iter(refs.values()))),
                       lambda refs,rows:refs['actor.L.hand'].update(refs['actor.R.hand']),
                       lambda refs,rows:refs['actor.L.hand'].update(path=rows[0][1]['path']),
                       lambda refs,rows:rows[0][1].update(sha256='1'*64),
                       lambda refs,rows:rows[0][1].update(path=rows[1][1]['path'])):
            data=fixture()
            mutate(data[1],data[-1])
            with self.assertRaises(ValueError):
                A._visible_map(*data)
        job,refs,observer,acquisition,rows=fixture()
        with self.assertRaises(ValueError):
            A._visible_map('3'*64,refs,observer,acquisition,rows)

    def test_no_basename_or_path_alias(self):
        for change in (lambda path:path.name,lambda path:'/tmp/'+path.name,
                       lambda path:'other/'+str(path),
                       lambda path:str(path).replace('.store/','.store/../.store/'),
                       lambda path:str(path).replace('mask-0','other-stage'),
                       lambda path:str(path).replace(path.parts[2],'other-run'),
                       lambda path:str(path).replace(path.parts[2][:16],'f'*16)):
            data=fixture()
            a=data[-1][0][1]
            a['path']=change(Path(a['path']))
            with self.assertRaises(ValueError):
                A._visible_map(*data)

    def test_response_selects_current_mask_set_and_picture(self):
        job,refs,observer,acquisition,rows=fixture()
        picture=pin('picture',A.AO.AP.PICTURE,'8'*64)
        for mode,i,parents in ((A.ACQUIRE,'acquisition',[observer,picture]),
                              (A.AO.RETURN_SOURCE,'response',[observer,acquisition,
                                                             *(A.PC.pin(a) for st,a in rows)])):
            st,a=row(job,mode,i,parents)
            out=A.declaration(mode,i,job)
            A._identity(st,a,out,parents)
            for changed in (parents[:-1],parents[::-1],parents[:-1]+[dict(parents[-1],version=2)]):
                with self.assertRaises(ValueError):
                    A._identity(st,a,out,changed)


if __name__=='__main__':
    unittest.main()
