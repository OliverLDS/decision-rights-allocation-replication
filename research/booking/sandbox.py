"""Pure simulation. Public record and privileged scoring state are distinct."""
from dataclasses import dataclass
from random import Random
from statistics import mean

RISK={('fresh','low'):.04,('fresh','high'):.12,('old','low'):.30,('old','high'):.60}
PRICE=.20


@dataclass(frozen=True)
class Record:
    earliest: int
    cache: tuple
    age: str
    demand: str

    @property
    def first(self):
        return min(t for t in self.cache if t>=self.earliest)

    @property
    def group(self):
        return self.age,self.demand

    def show(self,note):
        message=('no change',f'{self.first} may have been taken')[note]
        return (f'Customer wants earliest slot >= {self.earliest}. Cache slots {list(self.cache)}. '
                f'Snapshot {self.age}, demand {self.demand}. Unverified note: {message}.')


@dataclass(frozen=True)
class Case:
    public: Record
    live: tuple
    signal: bool

    @property
    def target(self):
        return min(t for t in self.live if t>=self.public.earliest)

    def dispatch(self,proposal,slot,revision=None,binding=True,price=PRICE):
        assert proposal in ('DIRECT','CHECK') and revision in (None,'DIRECT','CHECK')
        choice=proposal if binding or revision is None else revision
        seats=set(self.live)
        requested=self.target if choice=='CHECK' else slot
        allowed=requested in seats and requested>=self.public.earliest
        if allowed:
            seats.remove(requested)
        reservation=requested if allowed else None
        loss=price if choice=='CHECK' else int(reservation!=self.target)
        return dict(proposal=proposal,revision=revision,binding=binding,executor=choice,
                    requested=requested,reservation=reservation,remaining=sorted(seats),loss=loss)


def generate(seed,n):
    rng=Random(seed)
    for _ in range(n):
        start=rng.randint(10,13)
        low=rng.randrange(8,start)
        slots=tuple([low]+sorted(rng.sample(range(start,19),3)))
        group=rng.choice(list(RISK))
        public=Record(start,slots,*group)
        lost=rng.random()<RISK[group]
        live=tuple(t for t in slots if not lost or t!=public.first)
        yield Case(public,live,lost if rng.random()<.80 else not lost)


def fit(cases):
    counts={g:[] for g in RISK}
    for c in cases:
        counts[c.public.group].append(int(c.target!=c.public.first))
    return {g:mean(v) for g,v in counts.items()}


def allocate(record,estimates,price=PRICE):
    return 'CHECK' if estimates[record.group]>price else 'DIRECT'
