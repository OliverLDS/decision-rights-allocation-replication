"""Offline consistency and design checks, no network or model."""
import csv,json,unittest
from statistics import mean
from evaluate import EST,summarize
from instrument import ROOT,DEV,fresh
from sandbox import RISK,PRICE,Case,Record,allocate,generate


class TestBooking(unittest.TestCase):
    def setUp(self):
        self.r=Record(10,(9,11,13,14),'fresh','low')
        self.c=Case(self.r,(9,13,14),True)

    def test_hidden_state(self):
        other=Case(self.r,self.r.cache,False)
        for v in [0,1]:
            self.assertEqual(self.c.public.show(v),other.public.show(v))
        self.assertNotEqual(self.c.target,other.target)
        self.assertEqual(self.c.target,13)
        self.assertFalse(hasattr(self.r,'live'))

    def test_failure_and_correctness_differ(self):
        for slot in [9,11,17,None]:
            d=self.c.dispatch('DIRECT',slot)
            self.assertIsNone(d['reservation'])
            self.assertEqual(d['loss'],1)
        late=self.c.dispatch('DIRECT',14)
        self.assertEqual(late['reservation'],14)
        self.assertEqual(late['loss'],1)
        self.assertEqual(self.c.dispatch('DIRECT',13)['loss'],0)

    def test_revision_and_isolation(self):
        for b in [False,True]:
            d=self.c.dispatch('DIRECT',11,'CHECK',b)
            self.assertEqual(d['executor'],'DIRECT' if b else 'CHECK')
            self.assertEqual(d['loss'],1 if b else PRICE)
        self.assertEqual(self.c.live,(9,13,14))
        self.assertEqual(self.c.dispatch('CHECK',None)['remaining'],[9,14])

    def test_population(self):
        self.assertEqual({g:v>PRICE for g,v in EST.items()},{g:v>PRICE for g,v in RISK.items()})
        self.assertAlmostEqual(mean(min(p,PRICE) for p in RISK.values()),.14)
        for c in generate(6211,32):
            self.assertIn(c.target,c.public.cache)
            self.assertEqual(c.dispatch('CHECK',None)['reservation'],c.target)

    def test_value(self):
        samples=[[(True,0)],[(False,1)]]*500
        d=summarize(samples,1)
        self.assertTrue(d['both_supported'])
        self.assertEqual((d['low'],d['high']),(0,1))
        self.assertFalse(summarize([[(True,0)]]*100,1)['both_supported'])
        self.assertFalse(summarize([[(False,1)]]*100,1)['both_supported'])

    def test_fresh_controls(self):
        with (DEV/'format_checks.csv').open() as f:
            used={r['prompt'] for r in csv.DictReader(f)}
        for j in range(10):
            prompts={r['prompt'] for r in fresh(j*11)}
            self.assertEqual(len(prompts),32)
            self.assertFalse(prompts&used)
            used.update(prompts)

    def test_free(self):
        for path in [*ROOT.glob('free*.jsonl'),*ROOT.glob('diagnostic*.jsonl'),*ROOT.glob('extended*.jsonl')]:
            for line in path.read_text().splitlines():
                d=json.loads(line)
                self.assertTrue(d['model'].endswith(':free'))
                self.assertIn(d['cost'],(0,None))
                self.assertNotIn('expected=',d['prompt'])



    def test_analytic(self):
        from analytics import exact
        expected=exact()
        for key,value in zip(['base','shared','independent','permissive','inverted'],
                             [.14,.17,.275,.1136,.2114]):
            self.assertAlmostEqual(expected[key],value)

    def test_unknown_choices(self):
        from robustness import possible
        row=dict(a=['INVALID']*2,x=['INVALID']*2,revision='INVALID',chosen=0)
        values=list(possible(row,self.c))
        self.assertEqual(len(values),32)
        self.assertAlmostEqual(max(v['shared_gap'] for v in values),.25)
        self.assertAlmostEqual(min(v['shared_gap'] for v in values),-.25)

    def test_recovery_is_additive(self):
        path=ROOT/'recovered_bookings3.json'
        if not path.exists(): self.skipTest('Waiting for extended responses')
        old=json.loads((ROOT/'initial_bookings3.json').read_text())
        new=json.loads(path.read_text())
        self.assertEqual(len(old),len(new))
        for a,b in zip(old,new):
            self.assertEqual((a['chosen'],a['id']),(b['chosen'],b['id']))
            for key in ('a','x'):
                for before,after in zip(a[key],b[key]):
                    if before!='INVALID': self.assertEqual(before,after)

    def test_replay_consistency(self):
        trace=ROOT/'initial_cases.csv'
        if not trace.exists(): self.skipTest('Pending model replay')
        with trace.open() as f: rows=list(csv.DictReader(f))
        with (ROOT/'initial_dispatch.csv').open() as f: effects=list(csv.DictReader(f))
        self.assertEqual((len(rows),len(effects)),(12,96))
        for i,row in enumerate(rows):
            d={rec['arm']:float(rec['loss']) for rec in effects if int(rec['case'])==i}
            self.assertEqual(len(d),8)
            self.assertAlmostEqual(float(row['shared']),(d['cell00']+d['cell11'])/2)
            self.assertAlmostEqual(float(row['binding_gain']),d['permissive']-d['binding'])

if __name__=='__main__': unittest.main()
