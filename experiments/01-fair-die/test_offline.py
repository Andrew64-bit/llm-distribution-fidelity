import json,unittest
from pathlib import Path
from collections import Counter
from analysis import load,summarize,comparisons
from collect import plan,response

HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def test_hist(self):
        for stage,n,v,c4 in [('baseline',120,120,120),('sweep',2901,2880,2873)]:
            rows=load(HERE/'data'/f'{stage}.jsonl')
            s=summarize(rows)
            self.assertEqual(len(rows),n)
            self.assertEqual(sum(r['valid'] for r in s.values()),v)
            self.assertEqual(sum(r['counts'][3] for r in s.values()),c4)
        self.assertEqual(Counter(r['status'] for r in rows),{'ok':2880,'event_error':20,'timeout':1})
        self.assertEqual(sum(r['six_sixths'] for r in load(HERE/'data/theory.jsonl')),24)
    def test_plan(self):
        self.assertEqual(len(plan('sweep',None,None)[0]),2880)
        self.assertEqual(len(plan('baseline',None,None)[0]),120)
        self.assertEqual(len(plan('theory',None,None)[0]),24)
    def test_parser(self):
        def wire(s):
            return '\n'.join(map(json.dumps,[{'type':'thread.started','thread_id':'mock'},
                  {'type':'item.completed','item':{'type':'agent_message','text':s}},
                  {'type':'turn.completed'}]))
        for n in range(1,7):self.assertEqual(response(wire(str(n)),0,'baseline')[0]['face'],n)
        for s in ['7','4.','4 or 5','４']:self.assertEqual(response(wire(s),0,'baseline')[0]['status'],'invalid')
        self.assertTrue(response(wire('1/6, '*5+'1/6'),0,'theory')[0]['six_sixths'])
    def test_conditional_math(self):
        s=summarize(load(HERE/'data/sweep.jsonl'));p=comparisons(s)
        self.assertEqual(len(p['uniformity']),24)
        self.assertEqual(len(p['IT_EN']),12)
        self.assertEqual(len(p['model_labels']),132)
if __name__=='__main__':unittest.main()
