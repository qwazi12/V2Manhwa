"""Unsigned, in-memory story readings for single-scene tests."""
from motion import worker as W
from plan import readings as RD, story

T='2027-01-01T06:00:00Z'
def one_source(name,place,prop,other=None,*,uncued=False,no_location=False):
    text=(f'{name} waits.' if no_location else f'In a {place}, {name} waits.')+f' {name} looks at a {prop}.'
    if other:text+=f' {other} nods.' if uncued else f' In the {place}, {other} waits. {other} nods.'
    def rows(p):
        a=[]
        def put(i,k,u,q,**kw):a.append(dict(id=p+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
        def ent(i,u,q,k,n):put(i,'entity',u,q,what=k,name=n)
        def ref(j,u,q,i):put(j,'reference',u,q,means=[p+i],among=[p+i])
        def ev(i,u,q,v,actor,places=(),target=None):put(i,'event',u,q,verb=v,actor=p+actor,places=[[w,p+x] for w,x in places],**({'target':p+target} if target else {}))
        if not no_location:ent('room',1,'a '+place,'place',place)
        ent('person',1,name,'person',name);ev('wait',1,'waits','wait','person',[] if no_location else [['in','room']])
        ref('again',2,name,'person');ent('prop',2,'a '+prop,'thing',prop);ev('look',2,'looks','look','person',[['at','prop']],'prop')
        if other:
            ent('other',3,other,'person',other)
            if uncued:ev('nod',3,'nods','nod','other')
            else:
                ref('room3',3,'the '+place,'room');ev('wait2',3,'waits','wait','other',[['in','room']])
                ref('other4',4,other,'other');ev('nod',4,'nods','nod','other')
        return a
    reg=RD.new_register(text);files=[]
    for p in 'ab':
        raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+p,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rows(p)))
        RD.register(reg,raw,text,T);files.append(raw)
    C=RD.compare(text,files,reg);return text,story.text_source(text,'typed story'),C['reading'],C,files,reg
