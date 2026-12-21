"""Independent invariants and edge cases for replay.py."""
import itertools
import json
import math
import unittest
from collections import Counter
import replay as r


def times(values):
    return r.latency(enumerate(values, 1))


class CheckExamples(unittest.TestCase):
    def test_reference(self):
        ref = json.loads((r.HERE/'reference.json').read_text(encoding='utf-8'))
        self.assertEqual(r.calculate(), ref)

    def test_order_and_membership(self):
        ids = (*r.REQUIRED, r.SWITCH)
        for order in itertools.permutations(ids):
            self.assertEqual(r.coverage(zip(order, ['PASS']*5))['decision'], 'PASS')
        for seq in itertools.product((*r.REQUIRED, 'G4'), repeat=4):
            answer = r.coverage([(x,'PASS') for x in (*seq,r.SWITCH)])
            self.assertEqual(answer['decision']=='PASS', sorted(seq)==list(r.REQUIRED))

    def test_partition(self):
        # Four draws from 4 expected or 5 total labels. Count injections separately.
        n = math.factorial(4)
        unique = math.perm(5, 4)
        self.assertEqual(r.inventory_sweep(), {
            'complete': n, 'unexpected': unique - n, 'duplicate': 4**4 - n,
            'duplicate+unexpected': 5**4 - unique - (4**4 - n)})

    def test_precedence(self):
        rows = [(x,'PASS') for x in r.REQUIRED]
        self.assertEqual(r.coverage(rows)['decision'], 'HOLD')
        self.assertEqual(r.coverage([])['decision'], 'HOLD')
        for extra in [('SW0','FAIL'),('G1','PASS'),('G4','PASS')]:
            self.assertEqual(r.coverage(rows+[extra])['decision'], 'BLOCK')
        with self.assertRaises(ValueError):
            r.coverage(rows+[('SW0','unknown')])

    def test_latency_limits(self):
        self.assertEqual(times([200]*95 + [999]*4 + [None])['decision'],'PASS')
        self.assertEqual(times([200]*95 + [999]*3 + [None]*2)['decision'],'BLOCK')
        self.assertEqual(times([200]*94 + [201]*6)['decision'],'BLOCK')
        self.assertEqual(times([None]*100)['decision'],'BLOCK')
        self.assertIsNone(times([None]*100)['p95_ms'])
        self.assertEqual(times([100]*99)['decision'],'HOLD')
        self.assertEqual(times([100]*99)['timeouts'],0)

    def test_invalid_input(self):
        for rows in [[(0,0)],[(1,0),(1,None)],[(1,1000)],[(1,-1)],[(1,True)],[(1,'')]]:
            with self.assertRaises(ValueError):
                r.latency(rows)

    def test_two_timeouts(self):
        rows = r.timeout_sweep()
        self.assertEqual([x['p95_ms'] for x in rows],[240,240,155,155,155,155,155])
        self.assertEqual([x['rank'] for x in rows],[95,95,94,93,92,91,90])
        self.assertEqual({x['on_time'] for x in rows},{94})
        self.assertEqual(Counter(x['decision'] for x in rows),{'BLOCK':7})
        lab = r.lab(r.HERE/'data')
        self.assertEqual(rows[0],lab['latency']['B2'])
        self.assertEqual(rows[-1],lab['latency']['B1'])


if __name__ == '__main__':
    unittest.main()
