import copy
import json
import tempfile
import unittest
from pathlib import Path
from weiter import DEFAULT,read,select

class Continuation(unittest.TestCase):
    def setUp(self):
        self.base=json.loads(DEFAULT.read_text(encoding="utf-8"))
        # Preserve the real dependency graph, but run mutation tests on a fixed
        # hypothetical checkpoint instead of assuming production is still at M2.
        for t in self.base["tasks"]:
            for key in ("evidence_commit","evidence_path","scope","blocker"):
                t.pop(key,None)
            t["state"]="todo"
        self.base["work_state"]="continue"
        for t in self.base["tasks"][:2]:
            t.update(state="pass",evidence_commit="a"*40,evidence_path="evidence.md")
        self.base["tasks"][71].update(state="hold",blocker="uncalibrated camera",
                                     evidence_commit="b"*40,evidence_path="evidence.md")
    def test_live_ledger_is_parseable(self):
        doc,by,digest=read(DEFAULT)
        self.assertEqual(len(by),100)
        self.assertEqual(len(digest),64)
        self.assertTrue(all(by[i]["state"]=="todo" for i in select(doc,by)))
    def parse(self,data):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"test.json"
            p.write_text(json.dumps(data),encoding="utf-8")
            return read(p)[:2]
    def test_select_independent(self):
        doc,by=self.parse(self.base)
        r=select(doc,by)
        self.assertEqual(r[0],3)
        self.assertNotIn(72,r)
        self.assertIn(73,r)  # block on physical time must not block source audits
        self.assertIn(61,r)
        self.assertNotIn(98,r)
    def test_progress(self):
        d=copy.deepcopy(self.base); t=d["tasks"][2]
        t.update(state="pass",evidence_commit="f"*40,evidence_path="evidence.md")
        doc,by=self.parse(d)
        self.assertEqual(select(doc,by)[0],4)
    def test_blocker(self):
        d=copy.deepcopy(self.base);t=d["tasks"][2]
        t.update(state="hold",blocker="exact gap",evidence_commit="f"*40,evidence_path="evidence.md")
        doc,by=self.parse(d)
        self.assertIn(21,select(doc,by))
        self.assertNotIn(4,select(doc,by))
        self.assertNotIn(3,select(doc,by))
    def test_bad_evidence(self):
        d=copy.deepcopy(self.base); d["tasks"][0]["evidence_commit"]="bad"
        with self.assertRaises(ValueError):self.parse(d)
    def test_false_pass(self):
        d=copy.deepcopy(self.base);d["tasks"][8].update(state="pass",evidence_commit="f"*40,evidence_path="evidence.md")
        with self.assertRaises(ValueError):self.parse(d)
    def test_false_completion(self):
        d=copy.deepcopy(self.base);d["work_state"]="completed"
        with self.assertRaises(ValueError):self.parse(d)
    def test_close_only_after_every_milestone(self):
        d=copy.deepcopy(self.base)
        for t in d["tasks"][:-1]:
            t.update(state="pass",requires=[],evidence_commit="a"*40,evidence_path="evidence.md")
        d["tasks"][2]["state"]="todo"
        doc,by=self.parse(d)
        self.assertNotIn(100,select(doc,by))
        d["tasks"][2]["state"]="pass"
        doc,by=self.parse(d)
        self.assertEqual(select(doc,by),[100])
    def test_cancelled(self):
        d=copy.deepcopy(self.base);d["work_state"]="cancelled"
        doc,by=self.parse(d);self.assertEqual(select(doc,by),[])
    def test_cycle(self):
        d=copy.deepcopy(self.base);d["tasks"][0]["requires"]=[2]
        with self.assertRaises(ValueError):self.parse(d)

if __name__=="__main__":
    unittest.main(verbosity=2)
