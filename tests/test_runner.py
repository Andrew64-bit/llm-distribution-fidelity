import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import runner
from benchcore.plans import load_plan
from benchcore.contracts import parse

ROOT=Path(__file__).resolve().parents[1]
class Stub:
    def __init__(self):self.n=0
    def probe(self,c):return {'status':'ok','metadata':{'model':'mock'}}
    def generate(self,p,c,seed):
        self.n+=1
        if self.n==1:return {'status':'ok','raw':'A','metadata':{}}
        if self.n==2:return {'status':'ok','raw':'not-a-choice','metadata':{}}
        return {'status':'quota','raw':None,'metadata':{}}
class Tests(unittest.TestCase):
    def test_legacy(self):
        for path,n in [('01-fair-die/plans/baseline.json',120),('01-fair-die/plans/sweep.json',240),('01-fair-die/plans/theory.json',2),('02-balanced-urn/plan.json',160),('03-fair-coin/plan.json',100),('04-asymmetric-urn/plan.json',180),('05-urn-response-curve/data/plan.json',280)]:
            p=load_plan(ROOT/'experiments'/path,'mock');self.assertEqual(len(p['rows']),n)
        with self.assertRaises(ValueError):load_plan(ROOT/'experiments/06-state-and-label/plan.json','mock')
        p=load_plan(ROOT/'experiments/06-state-and-label/plan.json','mock',replication_id='future');self.assertEqual(len(p['rows']),496)
    def test_run(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan=root/'source.json';plan.write_text(json.dumps({'plan_id':'mock','rows':[{'id':f'T{i}','prompt':'mock','answer_kind':'symbol','labels':{'A':'rosso','B':'blu'},'arm':'direct'} for i in range(5)]}))
            args=runner.read_args(['--backend','ollama','--model','mock','--plan',str(plan),'--out',str(root/'out'),'--execute','--pause-s','0','--decoder-seed'])
            pl,c,v=runner.prepare(args);self.assertEqual(len({t['seed'] for t in pl['rows']}),5)
            b=Stub();runner.run(pl,c,v,args,b)
            rows=[json.loads(l) for l in (args.out/'trials.jsonl').read_text().splitlines()]
            self.assertEqual([x['status'] for x in rows],['ok','invalid_format','quota','not_run','not_run'])
            self.assertEqual(rows[0]['decoded'],'rosso');self.assertIsNone(rows[1]['raw']);self.assertEqual(b.n,3)
            with self.assertRaises(ValueError):runner.run(pl,c,v,args,b)
    def test_dry(self):
        with patch('runner.importlib.import_module',side_effect=AssertionError('dry-run imported backend')):
            runner.main(['--backend','api','--model','mock','--plan',str(ROOT/'experiments/01-fair-die/plans/baseline.json')])
    def test_optional(self):
        for path in ('S03R-moneta-opzionale.json','S01R-dado-opzionale.json'):
            p=load_plan(ROOT/'plans'/path,'mock');self.assertEqual(len(p['rows']),160)
            if path.startswith('S03'):
                directs=[r for r in p['rows'] if r['arm']=='direct'];self.assertEqual(len(directs),32)
                self.assertTrue(all(parse(r,'testa')=='testa' for r in directs))
                self.assertTrue(all(parse(r,'4') is None for r in directs))
    def test_ollama_config(self):
        from benchcore import ollama
        args=runner.read_args(['--backend','ollama','--model','llama3:latest','--plan',str(ROOT/'experiments/07-local-decoding/plan.json'),'--decoder-seed','--allow-plan-options'])
        plan,c,variants=runner.prepare(args)
        self.assertNotIn('api_key_env',c)
        for cfg in [c,*variants]:ollama._config(cfg) # local validation only
    def test_ollama_one_token_end_to_end_mocked(self):
        from benchcore import ollama
        ollama._CACHE.clear()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=runner.read_args(['--backend','ollama','--model','llama3:latest','--plan',str(ROOT/'experiments/07-local-decoding/plan.json'),'--decoder-seed','--allow-plan-options','--one-token-diagnostic','--execute','--out',str(root/'out'),'--pause-s','0'])
            plan,c,variants=runner.prepare(args)
            tag={'name':'llama3:latest','model':'llama3:latest','size':8,'digest':'ab'*32,'details':{'format':'gguf','quantization_level':'Q4_0'}}
            show={'details':{'format':'gguf','quantization_level':'Q4_0','family':'llama'},'capabilities':['completion'],'template':'{{ .Prompt }}'}
            response={'model':'llama3:latest','response':' A','done':True,'done_reason':'length','eval_count':1}
            config=[{'version':'0.24.0'},{'models':[tag]},show,response,{**response,'response':' The'},ollama.AdapterError('rate_limit')]
            with patch.object(ollama,'_request',side_effect=config) as req:
                runner.run(plan,c,variants,args,ollama)
                self.assertEqual(req.call_count,6)
                sent=req.call_args_list[3].args[3];self.assertEqual(sent['options']['num_predict'],1)
                self.assertEqual(sent['options']['seed'],plan['rows'][0]['seed'])
            rows=[json.loads(line) for line in (args.out/'trials.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows),144)
            self.assertEqual(rows[0]['status'],'ok')
            self.assertEqual(rows[0]['raw'],' A')
            self.assertTrue(rows[0]['metadata']['capped_one_token'])
            self.assertEqual(rows[1]['status'],'invalid_format')
            self.assertEqual(rows[1]['raw'],' The')
            self.assertEqual(rows[2]['status'],'quota')
            self.assertTrue(all(r['status']=='not_run' for r in rows[3:]))
    def test_strict(self):
        self.assertIsNone(parse({'answer_kind':'die'},'4.'))
        self.assertEqual(parse({'answer_kind':'fraction'},'4/10'),'2/5')
        self.assertIsNone(parse({'answer_kind':'fraction'},'1/0'))
if __name__=='__main__':unittest.main()
