#!/usr/bin/env python3
"""Offline tests; stdlib only. Run: python -B experiments/07-local-decoding/test_analysis.py."""
import math
import unittest
import xml.etree.ElementTree as ET
from analyze import analyze, md, plot, scores


def trial(i,t=0,**kw):
    return dict(id=i,prompt="esempio sintetico",answer_kind="symbol",arm="direct",k=5,
                cell_id="test-cell",seed=100+i,labels={"A":"rosso","B":"blu"},
                config_overrides={"temperature":t,"top_p":1,"num_predict":1},**kw)


def log(t,letter=None,status="ok",meta=None):
    return dict(id=t["id"],arm=t["arm"],status=status, raw=letter, decoded=t["labels"].get(letter),
                metadata=meta or {},backend="ollama",model="fake",seed=t["seed"],
                condition={k:v for k,v in t.items() if k not in {"id","prompt"}})


def score(terms,exhaustive=False):
    return dict(scope="first_response_token",semantics="pre_sampler_softmax",normalized=True,
                exact_prefix_verified=True,label_token_sets_complete=True,
                exhaustive_vocabulary=exhaustive,
                label_token_ids={"A":[1,3],"B":[2]},
                tokens=[{"token_id":i,"logprob":math.log(p)} for i,p in terms])


class S07(unittest.TestCase):
    def test_cells(self):
        a,b,c,d,e=trial(1),trial(2),trial(3,1),trial(4,1),trial(5,1)
        p={"rows":[a,b,c,d,e]}
        result=analyze(p,[log(a,"B"),log(b,None,"not_run"),log(c,"A"),log(d,None,"invalid_format")])
        low,high=result["cells"]
        self.assertEqual((low["A"],low["B"],low["attempted"],low["logged_rows"]),(0,1,1,2))
        self.assertEqual(low["planned_bounds_rosso"],[0,.5])
        self.assertEqual(high["status_counts"],{"ok":1,"invalid_format":1,"not_logged":1})
        self.assertEqual([high["planned"],high["attempted"],high["valid"]],[3,2,1])
        self.assertEqual(result["contrasts"][0]["delta_valid_rosso"],1)
        self.assertFalse(result["contrasts"][0]["effective_non_temperature_options_echo_matched"])
        self.assertIn("—",md(analyze(p,[])))
        ET.fromstring(plot(result))
    def test_covariate_conflicts_and_swap(self):
        a,b=trial(1),trial(2,1)
        a["labels"]={"B":"rosso","A":"blu"}
        b["labels"]=a["labels"]
        result=analyze({"rows":[a,b]},[log(a,"B"),log(b,"A")])
        self.assertEqual([c["rosso"] for c in result["cells"]],[1,0])
        b["config_overrides"]["top_p"]=.9
        result=analyze({"rows":[a,b]},[log(a,"B"),log(b,"A")])
        self.assertEqual(result["contrasts"],[])
        self.assertTrue(result["omitted_contrasts"])
        b["config_overrides"]["top_p"]=1
        a1,b1=log(a,"B",meta={"runtime_version":"0.1"}),log(b,"A",meta={"runtime_version":"0.2"})
        self.assertEqual(analyze({"rows":[a,b]},[a1,b1])["contrasts"],[])
    def test_duplicates_conflicting_schema(self):
        a=trial(1)
        with self.assertRaises(ValueError):analyze({"rows":[a]},[log(a,"A"),log(a,"A")])
        error=log(a,"A");error["decoded"]="blu"
        with self.assertRaises(ValueError):analyze({"rows":[a]},[error])
    def test_replay_is_not_sample(self):
        a=trial(1);b=dict(a,id=2,arm="seed_replay",replay_of=1)
        result=analyze({"rows":[a,b]},[log(a,"A"),log(b,"A")])
        self.assertEqual(result["cells"][0]["valid"],1)
        self.assertEqual(result["seed_replay"]["same_accepted_symbol"],1)
        b["seed"]=789
        with self.assertRaises(ValueError):analyze({"rows":[a,b]},[log(a,"A"),log(b,"A")])
    def test_token_scopes_and_bounds(self):
        r=scores(score([(1,.2),(2,.4),(3,.1),(7,.3)],True))
        self.assertTrue(r["exact"])
        self.assertAlmostEqual(r["allowed_mass"],.7)
        self.assertAlmostEqual(r["conditional_a"],3/7)
        p=scores(score([(1,.2),(2,.4),(7,.2)]))
        self.assertFalse(p["exact"])
        self.assertAlmostEqual(p["allowed_mass_lower"],.6)
        self.assertAlmostEqual(p["allowed_mass_upper"],.8)
        self.assertAlmostEqual(p["conditional_a_lower"],.25)
        self.assertAlmostEqual(p["conditional_a_upper"],.5)
        self.assertFalse(scores(score([(1,.2),(2,.4)],True))["exact"])
        raw={"logprobs":[{"position":0,"top_logprobs":[{"token":"A","logprob":-.12}]}]}
        a=trial(1); result=analyze({"rows":[a]},[log(a,"A",meta=raw)])
        token=result["token_diagnostics"][0]
        self.assertEqual(token["coverage"],"top-k-truncated")
        self.assertNotIn("allowed_mass",token)
        self.assertNotIn("allowed_mass_lower",token)
    def test_echo_conflict(self):
        a,b=trial(1),trial(2,1)
        x=log(a,"A",meta={"request_options":{"temperature":0,"num_predict":1}})
        y=log(b,"A",meta={"request_options":{"temperature":1,"num_predict":2}})
        self.assertEqual(analyze({"rows":[a,b]},[x,y])["contrasts"],[])


if __name__=="__main__":
    unittest.main()

