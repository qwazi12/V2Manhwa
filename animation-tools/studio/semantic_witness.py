"""Production boundary for independent semantic observation.

Never trust a caller-provided boolean or a test observer: only actual production
enrolment plus the existing fresh verified in-process receipt can provide a
measurement. This helper consumes already decoded source pixels; it never invokes
an observer/model, writes an image, enrolls an observer or approves a film.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'observer'),str(ROOT)]
import observer as TRUST
import semantic as SEM
RULES='semantic-witness-1'

def current_trust(record,scope,clock,bound_to,units):
    """Actual record/receipt/picture/rate/units and production registry only."""
    if not isinstance(record,dict):return False,'no independent observation record'
    receipt=record.get('receipt') or {}
    name=receipt.get('observer')
    if (not isinstance(name,str) or name not in TRUST.ENROLLED
        or name in getattr(TRUST,'_test',{})):
        return False,'no production-enrolled observer (test-list evidence is never production evidence)'
    if receipt.get('pixels')!=scope['pixels_sha256']:
        return False,'observer receipt was not for the exact decoded pixels'
    if receipt.get('picture')!=scope['picture_sha256']:
        return False,'observer receipt was not for the exact file'
    ok,why=TRUST.trusted(record,scope['picture_sha256'],clock,bound_to,units)
    if not ok or 'TEST LIST' in str(why).upper():return False,'not a current production observation: '+str(why)
    return True,str(why)

def bind_current(record,folder,owed,picture,pixels,clock,bound_to,*,artifact=('','','')):
    """Independent binding from an actual caller-held frame and exact units.

    Owed units are re-derived by the caller from current registered geometry;
    the observer receives neither owed IDs nor labels. No witnessed override is
    accepted, and artwork semantics unsupported by the backend remain REVIEW.
    """
    scope=SEM.scope(picture,pixels,clock['shot'],clock['frame'],clock['i'],clock['fps'])
    SEM.check_owed(owed,scope)
    units=[u['id'] for u in owed]
    ok,why=current_trust(record,scope,clock,bound_to,units)
    # An untrusted model cannot manufacture measured failure (or PASS) by
    # submitting arbitrary labels. Preserve the missing observation hold.
    if not ok:
        def hold(rule,entity,unit):
            return SEM.finding(rule,'NEEDS REVIEW',why,'independent current production observation',
                entity=entity,units=[],required=[entity],unit=unit,kind='declared',
                scope=scope,artifact=artifact,source='exact current frame; missing trusted observer')
        return [hold('SEM-02','answer','answer')]+[hold('SEM-01',u['id'],'owed unit') for u in owed]+[hold('SEM-03','claims','claim')]
    F=SEM.bind_record(record,folder,owed,scope,witnessed=True,why=why,artifact=artifact)
    for f in F:
        f['evidence']['checker_sha256']=TRUST.code_of(ROOT/'observer'/'semantic.py')
        f['production_witness']=True
    return F
