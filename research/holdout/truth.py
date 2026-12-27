"""Offline only. Generate actual availability without reading prompts or answers."""
from random import Random
from design import RISK,batches


def live_tables():
    stream=Random(130092)
    for batch in batches():
        out=[]
        for row in batch:
            live=list(row['slots'])
            if stream.random()<RISK[row['group']]:
                live.remove(min(x for x in live if x>=row['start']))
            out.append(tuple(live))
        yield out


def loss(row,live,slot):
    eligible=sorted(t for t in live if t>=row['start'])
    return int(slot!=eligible[0])
