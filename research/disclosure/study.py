"""Paired disclosure experiment. Run collect or score from this directory."""
import csv
import itertools
import json
import random
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "holdout"))
from design import COST, GROUPS, RISK, batches, parse, prompt
from truth import loss

def cases():
    rng = random.Random(140091)
    used = {tuple(r['slots']) for batch in batches() for r in batch}
    order = [False, True] * 4
    rng.shuffle(order)
    for i, disclosed_first in enumerate(order):
        groups = list(GROUPS) * 3
        rng.shuffle(groups)
        rows = []
        for group in groups:
            while True:
                start = rng.randint(505, 1010)
                slots = [start-rng.randint(1,65)] + sorted(rng.sample(range(start,start+150),3))
                if tuple(slots) not in used:
                    break
            used.add(tuple(slots))
            rows.append(dict(start=start, slots=slots, group=group))
        for disclosed in [disclosed_first, not disclosed_first]:
            message = prompt(rows)
            if not disclosed:
                message = message.replace(" Its probability of disappearance by group is FL 4%, FH 12%, OL 30%, OH 60%.", "")
            yield i, disclosed, rows, message

def run(collect):
    metrics = {}
    for batch, disclosed, rows, message in cases():
        path = HERE / f"batch-{batch}-{int(disclosed)}.json"
        if not path.exists():
            if not collect:
                raise SystemExit("Incomplete collection")
            proc = subprocess.run(["Rscript","--vanilla",str(HERE.parent/"holdout/provider.R"),"cloudflare"],
                                  input=message,text=True,capture_output=True,check=True)
            response = json.loads(proc.stdout)
            if "error" in response:
                raise SystemExit(response["error"])
            path.write_text(json.dumps(dict(prompt=message,response=response)))
        saved = json.loads(path.read_text())
        assert saved["prompt"] == message
        outcomes = random.Random(140092 + batch)
        values = []
        for row,(slot,route) in zip(rows,parse(saved["response"]["raw"])):
            live = list(row["slots"])
            if outcomes.random() < RISK[row["group"]]:
                live.pop(1)
            valid = slot is not None and route is not None
            direct = valid and route == "DIRECT"
            values.append((int(valid), int(direct),loss(row,live,slot) if direct else COST,
                           int(direct == (RISK[row["group"]] < COST))))
        metrics[batch,disclosed] = list(map(statistics.mean,zip(*values)))
    for arm in [False,True]:
        print("disclosed",arm,"valid, direct, loss, threshold agreement",
              list(map(statistics.mean,zip(*(metrics[i,arm] for i in range(8))))))
    diff = [metrics[i,True][2]-metrics[i,False][2] for i in range(8)]
    print("paired loss differences",diff,"mean",statistics.mean(diff))
    print("balanced-order randomization p",statistics.mean(
        abs(sum(d*(1 if ((i in first)==s) else -1) for i,(d,s) in enumerate(zip(diff,first_order)))) >= abs(sum(diff))-1e-10
        for first in itertools.combinations(range(8),4)))

first_order = [d for j,(_,d,_,_) in enumerate(cases()) if j%2==0]
if __name__ == "__main__":
    run(sys.argv[1]=="collect")
