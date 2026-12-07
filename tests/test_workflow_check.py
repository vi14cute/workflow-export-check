import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from workflow_check import scan

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "examples" / "baseline.json"
EDIT = ROOT / "examples" / "edited.json"
BROKEN = ROOT / "examples" / "broken.json"

def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "workflow_check.py"), *map(str, args)],
                          capture_output=True, text=True)

class WorkflowTests(unittest.TestCase):
    def test_pass(self):
        r = cli(BASE, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout),
                         {"status":"pass", "nodes":2, "connections":1, "findings":[]})

    def test_broken_wire(self):
        r = cli(BROKEN, "--json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["findings"][0]["code"], "E_TARGET")

    def test_comparison(self):
        r = cli(EDIT, "--baseline", BASE, "--json")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["status"], "warn")
        self.assertEqual({f["code"] for f in json.loads(r.stdout)["findings"]},
                         {"W_NODE_DISABLED", "W_EDGE_REMOVED"})

    def test_strict(self):
        self.assertEqual(cli(EDIT, "--baseline", BASE, "--strict").returncode, 1)

    def test_invalid_baseline_not_compared(self):
        r = cli(BASE, "--baseline", BROKEN, "--json")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(json.loads(r.stdout)["findings"][0]["scope"], "baseline")

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "input.json"
            p.write_text("{not json", encoding="utf-8")
            r = cli(p, "--json")
            self.assertEqual(r.returncode, 2)
            self.assertEqual(json.loads(r.stdout)["status"], "input_error")

    def test_error_does_not_echo_file_path(self):
        r = cli("/nonexistent/unique-private-path.json")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("unique-private-path", r.stderr)

    def test_accept_bom(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bom.json"
            p.write_text(BASE.read_text(encoding="utf-8"), encoding="utf-8-sig")
            self.assertEqual(cli(p).returncode, 0)

    def test_duplicate_node_and_id(self):
        doc = json.loads(BASE.read_text())
        doc["nodes"].append(deepcopy(doc["nodes"][0]))
        self.assertEqual({f["code"] for f in scan(doc)[2]}, {"E_DUP_NAME", "E_DUP_ID"})

    def test_unknown_source(self):
        doc = json.loads(BASE.read_text())
        doc["connections"]["Missing"] = {}
        self.assertIn("E_SOURCE", {f["code"] for f in scan(doc)[2]})

    def test_non_main_wires_and_empty_slots(self):
        doc = json.loads(BASE.read_text())
        doc["connections"]["Schedule"]["ai_tool"] = [None, [{"node":"Prepare digest", "type":"ai_tool", "index":0}]]
        _, edges, findings = scan(doc)
        self.assertFalse(findings)
        self.assertIn(("Schedule", "ai_tool", 1, "Prepare digest", "ai_tool", 0), edges)

    def test_reject_boolean_target_index(self):
        doc = json.loads(BASE.read_text())
        doc["connections"]["Schedule"]["main"][0][0]["index"] = True
        self.assertIn("E_TARGET_FORMAT", {f["code"] for f in scan(doc)[2]})

    def test_top_level_null_baseline_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "null.json"
            p.write_text("null", encoding="utf-8")
            r = cli(BASE, "--baseline", p, "--json")
            self.assertEqual(r.returncode, 1)
            self.assertEqual(json.loads(r.stdout)["findings"][0]["code"], "E_SCHEMA")

