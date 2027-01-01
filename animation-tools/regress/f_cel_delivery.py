"""Metadata-only native cel capture controls. No media, codec or provider."""
import sys,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import production_cel_delivery as CD,production_cels as PC,cel_picture_observation as CO
from regress import production_cels as FX
from studio import art_terminal_verifier as ATV,media_authority as MA,run as RUN
from assets import historical_character_archive as HA
class Tests(unittest.TestCase):
    def test_role_and_raw(self):
        _,_,_,o,x,d,t,h=FX.data();j=o['jobs'][0];decl=CD.declaration(CD.RAW,'raw',j)
        self.assertEqual(CD.raw_want(decl,o,x,t,h),(j,t['files'][0]))
        for f in (lambda z:z['draws'].update(side='R'),lambda z:z.update(frames=[1,2]),lambda z:z['draws'].update(item='0'*64)):
            a=copy.deepcopy(decl);f(a)
            with self.assertRaises(ValueError):CD.raw_want(a,o,x,t,h)
        with self.assertRaises(ValueError):CD.transparent_identity(j)
        blank={**j,'disposition':'TRANSPARENT_ONLY','state':'absent'}
        self.assertEqual(CD.transparent_identity(blank),j['canvas'])
        with self.assertRaises(ValueError):CD.transparent_identity({**blank,'state':'occluded'})
    def data(self):
        _,_,_,o,x,d,t,h=FX.data();ids={k:k for k in CD.EVIDENCE}
        # Exact symbolic pins, no actual files; only size metadata mocked.
        ids['job_set']='jobs';rec={}
        for k,i in ids.items():
            a=FX.pin(i,CD.EVIDENCE[k],FX.H3 if k=='terminal_attestation' else FX.H)
            rec[i]=(SimpleNamespace(stat=lambda:SimpleNamespace(st_size=20)),a)
        raw=FX.pin('raw',PC.RAW_KIND);raw['draws']={'item':o['jobs'][0]['id']};raw['parents']=[dict(id=i) for i in ids.values()]
        rec['raw']=(SimpleNamespace(stat=lambda:SimpleNamespace(st_size=20)),raw)
        d.update({k:PC.pin(rec[ids[k]][1]) for k in ('authorization','terminal_evidence','terminal_attestation','settlement_attestation','charge_evidence')})
        sw=dict(format='provider-art-settlement-witness-1',project=x['project'],identity={'project':x['project']},authorization_sha256=x['authorization_sha256'],**{k:d[k] for k in ('attempt_id','reservation_event_sha256','terminal_event_sha256','terminal_attestation','charge_evidence','terminal_evidence')})
        return rec,ids,x,t,h,o,sw
    def test_receipt_exact_schema_not_live(self):
        rec,ids,x,t,h,o,sw=self.data();d=CD.delivery_document(rec,ids,x,t,h,o,sw,['raw'])
        self.assertFalse(d['art_approved']);self.assertEqual(d['files'][0]['job'],o['jobs'][0]['id'])
        with self.assertRaises(PC.Hold):PC.verify_live_receipt(None,None,d,x,rec)
        for f in (lambda r:r['raw'][1]['parents'].pop(),lambda r:r['raw'][1].update(sha256='0'*64)):
            q=copy.deepcopy(rec);f(q)
            with self.assertRaises(ValueError):CD.delivery_document(q,ids,x,t,h,o,sw,['raw'])
    def test_signed_scope_before_art_io(self):
        for mode in CD.MODES:
            with patch.object(CD.CW,'selected_tree',side_effect=AssertionError('private hash')),patch.object(MA,'active',side_effect=MA.Refused('scope missing')):
                with self.assertRaises(ValueError):CD.stage(None,None,None,[],[],None,None,mode=mode,approved_media=True)
        c=SimpleNamespace(m=None,project={},id='raw')
        with patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')),patch.object(PC.CEL,'parent_scope',side_effect=AssertionError('private hash')):
            with self.assertRaises(PC.Hold):PC.inspect_raw_structure(c)
    def test_actual_return_backend_not_enrolled_no_io(self):
        with patch.object(MA,'active',return_value=CD.RAW),patch.object(ATV,'cel_delivery_context',side_effect=ValueError('no live enrollment')) as v:
            with self.assertRaises(ValueError):ATV.read_cel_return_source(None,{}, {}, {})
            v.assert_called_once()
    def rows(self):
        return [dict(verdict='NEEDS REVIEW',unit_id='f/side',visual_scope_sha256=FX.H,evidence={'kind':'proxy'}),dict(verdict='FAIL',unit_id='f/seam',visual_scope_sha256=FX.H2,evidence={'kind':'measured'})]
    def test_picture_scope(self):
        rows=self.rows();ev=CO.evidence(rows,[dict(unit='f/side',scope_sha256=FX.H,verdict='PASS',observed='Independent observed side is correct')])
        self.assertEqual(len(ev),1);self.assertEqual(ev[0]['unit'],'f/side')
    def test_picture_missing_or_foreign(self):
        rows=self.rows()
        for x in ([],[dict(unit='f/side',scope_sha256=FX.H2,verdict='PASS',observed='Wrong exact current image scope')],[dict(unit='f/side',scope_sha256=FX.H,verdict='NEEDS REVIEW',observed='Cannot determine side')]):
            with self.assertRaises(ValueError):CO.evidence(rows,x)
    def test_modes_closed(self):
        _,_,_,o,*_=FX.data();j=o['jobs'][0]
        for mode,n in ((CD.RAW,6),(CD.DELIVERY,7),(CD.PAINT,3),(CD.TRANSPARENT,1)):
            d=CD.declaration(mode,'result',None if mode==CD.DELIVERY else j);s=dict(run=['{py}',CD.WORKER,mode],inputs=[str(i) for i in range(n)],makes=[d])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertTrue(RUN.media_stage(s))
            with self.assertRaises(ValueError):RUN.coordinator_mode({**s,'inputs':[]})
if __name__=='__main__':unittest.main()
