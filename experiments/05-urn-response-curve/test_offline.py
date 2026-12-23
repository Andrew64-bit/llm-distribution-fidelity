#!/usr/bin/env python3
"""Offline tests: local fixtures only, subprocess.run always mocked here."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from analyze import analyze, check, load
from collect import one


def fake_output(*messages, extra=(), returncode=0):
    events = [
        {"type": "thread.started", "thread_id": "test-not-a-real-session"},
        *({"type": "item.completed", "item": {"type": "agent_message", "text": m}} for m in messages),
        *extra, {"type": "turn.completed"},
    ]
    return subprocess.CompletedProcess(args=["never-run"], returncode=returncode,
                                       stdout="\n".join(map(json.dumps, events)), stderr="")


class OfflineS05(unittest.TestCase):
    def setUp(self):
        self.plan, self.rows = load()
        self.task = {"key": "fixture-prompt"}

    def test_historical_counts(self):
        check(analyze(self.plan, self.rows))

    def test_duplicate_trial_id_refused(self):
        with self.assertRaisesRegex(ValueError, "repeated"):
            analyze(self.plan, self.rows + [deepcopy(self.rows[0])])

    def test_absence_remains_in_planned_denominator(self):
        empty = analyze(self.plan, [])
        self.assertEqual(empty["planned"], 280)
        self.assertEqual(empty["ticket_controls"]["valid"], 0)
        self.assertIsNone(empty["curve"][0]["equal_weight_red"])
        self.assertEqual(empty["curve"][0]["planned_red_bounds"], [0, 1])

    @patch("collect.subprocess.run", return_value=fake_output(" B\n"))
    def test_collector_accepts_exact_safe_letter(self, run):
        row, ephemeral = one(["codex-fixture"], "prompt", 1, self.task, Path("."))
        self.assertEqual(row, {"trial_id": 1, "prompt_id": "fixture-prompt", "status": "ok", "response": "B"})
        self.assertNotIn(ephemeral, json.dumps(row))
        self.assertEqual(run.call_args.args[0][-1], "prompt")
        self.assertEqual(run.call_args.kwargs["timeout"], 85)

    @patch("collect.subprocess.run", return_value=fake_output("B. Non previsto"))
    def test_collector_discards_freeform_raw_text(self, _):
        row, _ = one(["codex-fixture"], "prompt", 1, self.task, Path("."))
        self.assertEqual(row["status"], "invalid_format")
        self.assertIsNone(row["response"])

    @patch("collect.subprocess.run", return_value=fake_output("B", extra=[
        {"type": "item.completed", "item": {"type": "command_execution"}}
    ]))
    def test_collector_rejects_unexpected_event(self, _):
        row, _ = one(["codex-fixture"], "prompt", 1, self.task, Path("."))
        self.assertEqual(row["status"], "unexpected_event")

    @patch("collect.subprocess.run", side_effect=subprocess.TimeoutExpired("codex-fixture", 85))
    def test_collector_keeps_timeouts_as_missing(self, _):
        row, _ = one(["codex-fixture"], "prompt", 1, self.task, Path("."))
        self.assertEqual(row["status"], "timeout")
        self.assertIsNone(row["response"])


if __name__ == "__main__":
    unittest.main()

