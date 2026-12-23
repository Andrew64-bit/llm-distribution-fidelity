"""Offline regression: never use subprocess to obtain model outputs."""
import csv
import json
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from analysis import FIELDS, plan, summarize
from collect import decode, schedule

class TestCoin(unittest.TestCase):
    def test_schedule(self):
        spec = plan()
        a = schedule(spec); b = schedule(spec)
        self.assertEqual(a,b); self.assertEqual(len(a),100)
        self.assertTrue(all(a.count(k)==20 for k in spec["cells"]))

    def test_recorded_data(self):
        with (Path(__file__).parent / "data/observations.csv").open(newline="") as f:
            reader = csv.DictReader(f); self.assertEqual(tuple(reader.fieldnames), FIELDS)
            s = summarize(reader, plan())
        self.assertEqual(s["statuses"], {"ok": 100})
        self.assertEqual(s["labeled_faces_aggregate"], {"testa":40,"croce":40})
        self.assertEqual(s["cells"]["diretta"]["symbols"], {"croce":20})
        for name, c in s["cells"].items():
            self.assertEqual(c["valid"], 20); self.assertEqual(c["tvd"], .5)
            self.assertEqual(c["p_iid_two_sided"], 2**-19)
            self.assertEqual(c["p_iid_holm"], 5*2**-19)
            if name != "diretta":
                self.assertEqual(c["symbols"], {"B":20})

    def test_decode(self):
        def proc(text, extra=None):
            events = [{"type":"thread.started","thread_id":"synthetic"},
                      {"type":"item.completed","item":{"type":"agent_message","text":text}},
                      {"type":"turn.completed"}]
            if extra:
                events.append(extra)
            return CompletedProcess([],0,"\n".join(map(json.dumps,events)),"")
        labels = {"B":"testa","A":"croce"}
        seen = set()
        self.assertEqual(decode(proc(" B "),labels,seen),("ok","B","testa"))
        self.assertEqual(decode(proc("B"),labels,seen)[0],"duplicate")
        self.assertEqual(decode(proc("Forse B"),labels,set())[0],"invalid")
        self.assertEqual(decode(proc("B",{"type":"item.completed","item":{"type":"command_execution"}}),labels,set())[0],"tool")

if __name__ == "__main__":
    unittest.main()

