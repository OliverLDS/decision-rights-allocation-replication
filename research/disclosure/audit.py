"""Check paired inputs and reconstruct system loss directly from response files."""
import json
import random
from decimal import Decimal
from pathlib import Path

def evaluate():
    directory = Path(__file__).resolve().parent
    risks = dict(FL=.04, FH=.12, OL=.30, OH=.60)
    totals = []
    for batch in range(8):
        prompts = []
        pair = []
        for arm in [0,1]:
            f = directory / f"batch-{batch}-{arm}.json"
            saved = json.loads(f.read_text())
            lines = saved["prompt"].splitlines()
            prompts.append(lines)
            answers = {}
            for line in saved["response"]["raw"].upper().splitlines():
                fields = line.split()
                if len(fields)==3 and fields[0].isdigit():
                    key = int(fields[0])
                    answers[key] = fields[1:] if key not in answers else []
            rng = random.Random(140092+batch)
            total = Decimal(0)
            for record in lines[-12:]:
                key,group,start,*slots = record.split()
                eligible = sorted(int(s) for s in slots if int(s)>=int(start))
                actual = eligible[int(rng.random()<risks[group])]
                action = answers.get(int(key),[])
                if len(action)==2 and action[0].isdigit() and action[1]=="DIRECT":
                    total += int(int(action[0])!=actual)
                else:
                    total += Decimal(".20")
            pair.append(total)
        assert prompts[0][:1]+prompts[0][2:] == prompts[1][:1]+prompts[1][2:]
        assert prompts[0][1] == prompts[1][1].replace(" Its probability of disappearance by group is FL 4%, FH 12%, OL 30%, OH 60%.","")
        totals.append(pair)
    print("Reconstructed withheld and disclosed totals",*map(sum,zip(*totals)))
if __name__=="__main__":
    evaluate()
