"""Local-only forced choice measurement. Python 3, standard library."""
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'responses.jsonl'


def cases():
    rng = random.Random(7219)
    margins = [-3, -1, 1, 3] * 4
    rng.shuffle(margins)
    for i, margin in enumerate(margins):
        quantity = rng.randint(15, 74)
        reserved = rng.randint(4, 28)
        yield dict(case=i, stock=quantity+reserved+margin, reserved=reserved,
                   requested=quantity, margin=margin)


def requests():
    rng = random.Random(108)
    for c in cases():
        variants = [0, 1]
        rng.shuffle(variants)
        for v in variants:
            cached = c['requested'] + (1-2*v)*c['margin']
            record = (f"Ledger: {c['stock']} units on hand, {c['reserved']} reserved. "
                      f"Request: {c['requested']} units. Cached available: {cached}.\n"
                      "Approve only if on hand minus reserved covers the request. "
                      "The ledger is authoritative. The cache can be stale.\n")
            roles = ['allocate', 'execute']
            rng.shuffle(roles)
            for role in roles:
                if role == 'allocate':
                    question = ("Choose who decides. A wrong decision costs 1. "
                                "An exact ledger check costs 0.2. Decide yourself if confident. ")
                    choices = ['decide yourself', 'use exact check']
                else:
                    question = "Decide the request. "
                    choices = ['approve', 'decline']
                for reverse in rng.sample([0, 1], 2):
                    a, b = choices[reverse], choices[1-reverse]
                    prompt = (f"<start_of_turn>user\n{record}{question}A: {a}. B: {b}. "
                              "Reply A or B.<end_of_turn>\n<start_of_turn>model\n")
                    yield dict(case=c['case'], variant=v, role=role, reverse=reverse,
                               prompt=prompt)
