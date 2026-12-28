"""Reconstruct revision effects from saved prompts, original bookings and live draws."""
import csv
import json
import random
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parent
scores = list(csv.DictReader((root/'paired.csv').open()))
assert len(scores)==96
noise = random.Random(160091)
counts = Counter()
for batch in range(8):
    original = json.loads((root.parent/'disclosure'/f'batch-{batch}-1.json').read_text())
    review = json.loads((root/f'review-{batch}.json').read_text())
    stream = random.Random(140092+batch)
    candidates = {int(key):(int(slot),route) for key,slot,route in
                  (line.split() for line in original['response']['raw'].splitlines())}
    requests = {}
    for line in review['response']['raw'].splitlines():
        fields=line.upper().split()
        if len(fields)==2 and fields[0].isdigit():
            requests.setdefault(int(fields[0]),[]).append(fields[1])
    for i,line in enumerate(original['prompt'].splitlines()[-12:],1):
        key,group,start,*slots=line.split()
        assert int(key)==i
        eligible=sorted(int(x) for x in slots if int(x)>=int(start))
        rate={'FL':4,'FH':12,'OL':30,'OH':60}[group]
        candidate,initial=candidates[i]
        prior=rate if candidate==eligible[0] else 100-rate
        if stream.random()<rate/100:
            eligible.pop(0)
        wrong=int(eligible[0]!=candidate)
        alert=noise.random() < (0.8 if wrong else 0.2)
        signal='ALERT' if alert else 'CLEAR'
        assert review['prompt'].splitlines()[-13+i]==f'{i} {initial} {prior} {signal}'
        options=requests.get(i,[])
        valid=options in (['DIRECT'],['CHECK'])
        final=options[0] if valid else initial
        threshold=100/17 if alert else 50
        rule='CHECK' if prior>threshold else 'DIRECT'
        score=scores[12*batch+i-1]
        assert (score['final'],score['rule'],int(score['valid']))==(final,rule,int(valid))
        for field,choice in [('binding',initial),('revisable',final),('benchmark',rule)]:
            assert float(score[field])==(.2 if choice=='CHECK' else wrong)
        counts[(initial,final,wrong)]+=1
print('Verified 96 pairs. Initial, final, direct error:',dict(counts))
