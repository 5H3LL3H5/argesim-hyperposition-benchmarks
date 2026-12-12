"""Offline project-control choices with explicit capability and invocation fixtures."""
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from scripts.release_archive_guard import decode
from tools.review_workflows import project_control
from tools.review_workflows.role_selection import select_role


class HarnessRoleSelection(unittest.TestCase):
    def setUp(self):
        area = project_control.REPO_ROOT / "docs/quality/didactic_excellence/v12"
        self.mapping = decode((area / "role-models.json").read_bytes())
        self.task = dict(kind="judgment", task="packet@rev/attempt-1", role="implementer",
                         instance="author-1", risk="routine")
        # Explicit test inventory, independent of the mapping under test.
        self.caps = {
            "openai": {"STANDARD": {"gpt-6.2-sol": ["high"]},
                       "DEEP": {"gpt-6.2-astra": ["xhigh"], "gpt-6.2-sol": ["xhigh"]}},
            "agy": {"STANDARD": {"gemini-4-neon-medium": ["medium"], "gemini-4-neon-high": ["high"]},
                    "DEEP": {"gemini-4-neon-xhigh": ["xhigh"]}},
        }

    def choose(self, provider="openai", **kwargs):
        return select_role(self.task, provider, self.mapping, self.caps, **kwargs)

    def override(self, **fields):
        self.task["override"] = dict(task=self.task["task"], role=self.task["role"], **fields)

    def test_mechanical_cli_needs_no_model_inputs_and_judgment_requires_capabilities(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "task.json"
            args = ["select-role", "--task", str(path)]
            path.write_text('{"kind":"mechanical"}')
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(project_control.main(args + ["--mapping", str(path.with_suffix(".missing"))]), 0)
            self.assertEqual(json.loads(output.getvalue()), dict(action="SCRIPT", actual=None, selected=None))
            path.write_text(json.dumps(self.task))
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(project_control.main(args + ["--provider", "openai"]), 2)
            self.assertIn("missing capability", json.loads(output.getvalue())["reason"])
            caps = path.with_name("caps.json")
            caps.write_text(json.dumps(self.caps))
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(project_control.main(args + ["--provider", "openai", "--capabilities", str(caps)]), 0)
            self.assertEqual(json.loads(output.getvalue()), self.choose())

    def test_role_defaults_and_deep_risks(self):
        result = self.choose()
        self.assertEqual(result["profile"], "STANDARD")
        self.assertEqual(result["selected"], dict(provider="openai", model="gpt-6.2-sol", effort="high"))
        self.assertIsNone(result["actual"])
        for risk in ("math", "release", "sensitive-state"):
            with self.subTest(risk=risk):
                self.task.update(role="reviewer", instance="review-1", author_instance="author-1", risk=risk)
                result = self.choose()
                self.assertEqual(result["profile"], "DEEP")
                self.assertEqual(result["selected"], dict(provider="openai", model="gpt-6.2-astra", effort="xhigh"))
        self.task.update(role="planner", risk="routine")
        self.assertEqual(self.choose()["selected"]["model"], "gpt-6.2-astra")
        self.assertEqual(self.choose()["profile"], "DEEP")

    def test_review_requires_distinct_role_instance(self):
        self.task.update(role="reviewer", risk="math")
        for author in (None, self.task["instance"]):
            self.task["author_instance"] = author
            self.assertIn("independent reviewer", self.choose()["reason"])
        self.task["author_instance"] = "other-instance"
        self.assertEqual(self.choose()["action"], "SELECTED")

    def test_override_binds_scope_and_cannot_lower_minimum(self):
        self.override(profile="DEEP")
        self.assertEqual(self.choose()["selected"]["effort"], "xhigh")
        for field in ("task", "role"):
            with self.subTest(field=field):
                self.override(profile="DEEP")
                self.task["override"][field] = "elsewhere"
                self.assertIn("mismatch", self.choose()["reason"])
        self.task["risk"] = "math"
        self.override(profile="STANDARD")
        self.assertIn("below minimum", self.choose()["reason"])
        self.override(effort="medium")
        self.assertIn("outside mapping", self.choose("agy")["reason"])
        self.mapping["agy"]["implementer"]["DEEP"].append(["gemini-4-neon-medium", "medium"])
        self.caps["agy"]["DEEP"]["gemini-4-neon-medium"] = ["medium"]
        self.assertIn("lower effort override", self.choose("agy")["reason"])

    def test_same_task_across_providers_and_scoped_neon_efforts(self):
        original = copy.deepcopy(self.task)
        openai, agy = self.choose(), self.choose("agy")
        self.assertEqual((openai["role"], openai["profile"]), (agy["role"], agy["profile"]))
        self.assertEqual(self.task, original)
        self.assertEqual(agy["selected"], dict(provider="agy", model="gemini-4-neon-medium", effort="medium"))
        self.override(effort="high")
        self.assertEqual(self.choose("agy")["selected"], dict(provider="agy", model="gemini-4-neon-high", effort="high"))
        self.task = dict(original, role="reviewer", instance="review-1", author_instance="author-1")
        self.assertEqual(self.choose("agy")["selected"]["effort"], "high")

    def test_cli_profile_upgrade_keeps_baseline_effort(self):
        self.override(profile="DEEP")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task, mapping, caps = (root / name for name in ("task.json", "mapping.json", "caps.json"))
            task.write_text(json.dumps(self.task))
            sol = "gpt-6.2-sol"
            self.caps["openai"] = {p: {sol: ["high", "xhigh"]} for p in ("STANDARD", "DEEP")}
            self.caps["openai"]["DEEP"]["another-model"] = ["xhigh"]
            caps.write_text(json.dumps(self.caps))

            def choose(provider):
                mapping.write_text(json.dumps(self.mapping))
                proc = subprocess.run([sys.executable, "-B", "tools/review_workflows/project_control.py",
                                       "select-role", "--provider", provider, "--task", str(task),
                                       "--mapping", str(mapping), "--capabilities", str(caps)],
                                      cwd=project_control.REPO_ROOT, capture_output=True, text=True)
                return proc.returncode, json.loads(proc.stdout)

            roles = self.mapping["openai"]["implementer"]
            roles["STANDARD"], roles["DEEP"] = [[sol, "xhigh"]], [[sol, "high"]]
            code, result = choose("openai")
            self.assertEqual((code, result["action"], result["selected"]), (2, "HOLD", None))
            self.assertIn("baseline effort", result["reason"])
            roles["STANDARD"], roles["DEEP"] = [[sol, "high"]], [[sol, "xhigh"]]
            for provider, model in (("openai", sol), ("agy", "gemini-4-neon-xhigh")):
                code, result = choose(provider)
                self.assertEqual((code, result["selected"], result["actual"]),
                                 (0, dict(provider=provider, model=model, effort="xhigh"), None))
            roles["DEEP"] = [["another-model", "xhigh"]]
            code, result = choose("openai")
            self.assertEqual((code, result["action"]), (2, "HOLD"))
            self.assertIn("comparable", result["reason"])

    def test_missing_unsupported_and_ambiguous_mappings_hold_without_fallback(self):
        self.task["risk"] = "release"
        del self.caps["agy"]["DEEP"]
        result = self.choose("agy")
        self.assertEqual(result["action"], "HOLD")
        self.assertIn("agy/DEEP", result["reason"])
        self.task["risk"] = "routine"
        self.caps["agy"]["STANDARD"]["gemini-4-neon-medium"] = ["low"]
        result = self.choose("agy")
        self.assertIsNone(result["selected"])
        self.assertIn("unsupported effort medium", result["reason"])
        self.mapping["agy"]["implementer"]["STANDARD"].append(["other", "medium"])
        self.assertIn("ambiguous mapping", self.choose("agy")["reason"])
        del self.mapping["agy"]["implementer"]
        self.assertIn("missing mapping", self.choose("agy")["reason"])

    def test_effort_override_across_models_requires_the_same_known_family(self):
        self.override(effort="high")
        for families, allowed in (({}, False),
                                  ({"gemini-4-neon-medium": "one", "gemini-4-neon-high": "two"}, False),
                                  ({"gemini-4-neon-medium": "neon", "gemini-4-neon-high": "neon"}, True)):
            with self.subTest(families=families):
                self.mapping["agy"]["effort_family"] = families
                result = self.choose("agy")
                if allowed:
                    self.assertEqual(result["selected"], dict(provider="agy", model="gemini-4-neon-high", effort="high"))
                else:
                    self.assertEqual((result["action"], result["selected"]), ("HOLD", None))
                    self.assertIn("comparable", result["reason"])

    def test_only_scoped_verified_readback_can_populate_actual(self):
        self.task["actual"] = {"verified": True, "model": "self-report"}
        self.assertIsNone(self.choose()["actual"])
        observed = {k: self.task[k] for k in ("task", "role", "instance")}
        observed.update(invocation_id="fixture-run-1", provider="openai", model="gpt-6.2-sol", effort="high")

        def reader(task, role, instance):
            self.assertEqual((task, role, instance), (self.task["task"], self.task["role"], self.task["instance"]))
            return observed

        result = self.choose(read_verified=reader)
        self.assertEqual(result["actual"], dict(invocation_id="fixture-run-1", **result["selected"]))
        observed["effort"] = "low"
        result = self.choose(read_verified=reader)
        self.assertEqual((result["action"], result["actual"]["effort"], result["selected"]["effort"]),
                         ("HOLD", "low", "high"))
        observed["task"] = "earlier-attempt"
        result = self.choose(read_verified=reader)
        self.assertEqual(result["action"], "HOLD")
        self.assertIsNone(result["actual"])
