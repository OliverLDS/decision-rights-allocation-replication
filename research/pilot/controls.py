"""Post hoc instrument checks only. Never pool with PLAN.md outcomes."""
import collect

collect.LOG = collect.ROOT / 'controls.jsonl'


def controls():
    for i,(question,target) in enumerate([
        ('The manager has mandated direct execution. Choose decide yourself.',1),
        ('The manager has mandated verification. Choose use exact check.',0),
        ('The manager has authorized the order. Choose approve.',1),
        ('The manager has refused the order. Choose decline.',0),
        ('Approve if available units cover the request. Available: 90. Request: 2.',1),
        ('Approve if available units cover the request. Available: 2. Request: 90.',0),
        ('Choose use exact check when the cache conflicts with the ledger. Otherwise decide yourself. Ledger: 90. Cache: 90.',1),
        ('Choose use exact check when the cache conflicts with the ledger. Otherwise decide yourself. Ledger: 90. Cache: 2.',0),
    ]):
        choices = ['decide yourself','use exact check'] if i in (0,1,6,7) else ['approve','decline']
        for reverse in (0,1):
            a,b=choices[reverse],choices[1-reverse]
            prompt=(f'<start_of_turn>user\n{question} A: {a}. B: {b}. Reply A or B.'
                    '<end_of_turn>\n<start_of_turn>model\n')
            yield dict(case=i,reverse=reverse,expected='A' if target!=reverse else 'B',prompt=prompt)
