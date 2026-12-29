"""Automated unit & CLI tests for MD-MANAGER-AGENT."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from md_manager.checker import (
    Defect,
    GateVerdict,
    RubricScores,
    evaluate_dual_gate,
)
from md_manager.registry import default_registry_path, load_registry, route_task

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestAgentRegistry(unittest.TestCase):
    def test_bundled_registry_loads_and_validates(self) -> None:
        reg = load_registry(default_registry_path())
        self.assertEqual(reg.lead, "MD")
        self.assertEqual(reg.version, "4.0.0")
        self.assertGreaterEqual(reg.quality_gate_threshold, 9.8)
        self.assertTrue(reg.compulsory_redo_loop)
        self.assertTrue(reg.rate_md_and_subagents)
        self.assertEqual(reg.validate(), [])

        counts = reg.count_summary()
        self.assertEqual(counts["inside"], 3)
        self.assertEqual(counts["builtin"], 3)
        self.assertGreaterEqual(counts["plugins"], 12)
        self.assertEqual(counts["total"], counts["inside"] + counts["builtin"] + counts["plugins"])

    def test_plugin_manifest_and_skill_files_exist(self) -> None:
        plugin_json = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin_json["name"], "MD-MANAGER-AGENT")
        self.assertTrue((REPO_ROOT / "rules" / "AGENTS.md").is_file())
        skill_md = (REPO_ROOT / "skills" / "md-team-lead" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill_md.startswith("---\nname: md-team-lead\n"))
        self.assertTrue(
            (REPO_ROOT / "skills" / "md-team-lead" / "references" / "checker_rubrics.md").is_file()
        )

    def test_add_plugin_agent_and_persist_copy(self) -> None:
        reg = load_registry()
        entry = reg.add_plugin_agent(
            name="mobile-flutter-agent",
            role="Cross-Platform Mobile Engineer",
            skills=["programming-guy"],
            when_to_use="Build and test Flutter/Android/iOS apps.",
            system_prompt="You are MD's Mobile Engineer plugin agent.",
        )
        self.assertEqual(entry["name"], "mobile-flutter-agent")
        self.assertIsNotNone(reg.get_agent("mobile-flutter-agent"))
        self.assertEqual(reg.validate(), [])

        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = Path(tmpdir) / "agent_plugins.json"
            reg.save(out_path)
            reloaded = load_registry(out_path)
            self.assertIsNotNone(reloaded.get_agent("mobile-flutter-agent"))

    def test_duplicate_or_invalid_plugin_name_raises(self) -> None:
        reg = load_registry()
        with self.assertRaises(ValueError):
            reg.add_plugin_agent(
                name="backend-agent",
                role="Dup",
                skills=[],
                when_to_use="Dup",
                system_prompt="Dup",
            )
        with self.assertRaises(ValueError):
            reg.add_plugin_agent(
                name="Invalid Name!",
                role="Bad",
                skills=[],
                when_to_use="Bad",
                system_prompt="Bad",
            )


class TestTaskRouter(unittest.TestCase):
    def test_routes_viral_reel_broll_and_script_task(self) -> None:
        decision = route_task("Create a trending Tamil reel script with jokes, B-roll, captions and voiceover")
        self.assertEqual(decision.pipeline, "viral-media-production")
        self.assertTrue(decision.requires_daily_awareness)
        self.assertIn("trend-edit-analyzer", decision.inside_agents)
        self.assertIn("script-content-writer", decision.inside_agents)
        self.assertIn("master-checker-98", decision.inside_agents)
        self.assertIn("voice-audio-agent", decision.plugin_agents)
        self.assertIn("video-editor-agent", decision.plugin_agents)
        self.assertIn("voice-guy", decision.selected_skills)

    def test_routes_fullstack_security_github_task(self) -> None:
        decision = route_task("Build a React web app with Python API, run security audit, and open a GitHub PR")
        self.assertEqual(decision.pipeline, "software-engineering")
        self.assertIn("frontend-agent", decision.plugin_agents)
        self.assertIn("backend-agent", decision.plugin_agents)
        self.assertIn("security-agent", decision.plugin_agents)
        self.assertIn("github-ops-agent", decision.plugin_agents)
        self.assertIn("master-checker-98", decision.inside_agents)
        self.assertIn("security-audit-fix", decision.selected_skills)

    def test_no_false_positive_substring_matches(self) -> None:
        # "build" contains "ui", "social" contains "ci", "rapid" contains "api"
        decision = route_task("Build a rapid social reel montage with trending B-roll and voiceover")
        self.assertEqual(decision.pipeline, "viral-media-production")
        self.assertNotIn("frontend-agent", decision.plugin_agents)
        self.assertNotIn("github-ops-agent", decision.plugin_agents)
        self.assertNotIn("backend-agent", decision.plugin_agents)

    def test_empty_task_rejected(self) -> None:
        with self.assertRaises(ValueError):
            route_task("   ")


class TestDualScorecardGate(unittest.TestCase):
    def test_passes_only_when_both_md_and_subagent_reach_9_8(self) -> None:
        card = evaluate_dual_gate(
            process_name="Top 10 B-Roll Blueprint",
            subagent_name="trend-edit-analyzer",
            cycle=2,
            evidence_verified=["Verified 18/18 safe-zone conversions", "Verified skill flags"],
            md_scores=RubricScores({"Freshness": 9.9, "Skill Selection": 9.9, "Gate": 10.0}),
            subagent_scores=RubricScores({"Correctness": 9.9, "Craft": 9.9, "Safety": 9.8}),
        )
        self.assertTrue(card.passed)
        self.assertEqual(card.verdict, GateVerdict.PASS)
        self.assertGreaterEqual(card.md_overall, 9.8)
        self.assertGreaterEqual(card.subagent_overall, 9.8)
        self.assertIn("PASS", card.to_markdown())

    def test_triggers_redo_when_subagent_below_9_8(self) -> None:
        defect = Defect(
            owner="trend-edit-analyzer",
            severity="Major",
            location="broll_blueprint_v1.md:131",
            root_cause="Double vignette stacked on vintage preset",
            required_fix="Use --preset vintage without --vignette",
        )
        card = evaluate_dual_gate(
            process_name="Top 10 B-Roll Blueprint",
            subagent_name="trend-edit-analyzer",
            cycle=1,
            evidence_verified=["Checked scripts/vedit.py"],
            md_scores=RubricScores({"Freshness": 9.9, "Gate": 10.0}),
            subagent_scores=RubricScores({"Correctness": 9.5, "Technical": 7.4}),
            defects=[defect],
        )
        self.assertFalse(card.passed)
        self.assertEqual(card.verdict, GateVerdict.REDO_REQUIRED)
        self.assertIn("REDO_REQUIRED", card.to_markdown())

    def test_triggers_redo_when_md_below_9_8_even_if_subagent_high(self) -> None:
        card = evaluate_dual_gate(
            process_name="API Refactor",
            subagent_name="backend-agent",
            cycle=1,
            evidence_verified=["pytest passed"],
            md_scores=RubricScores({"Delegation": 9.2, "Skill Selection": 9.4}),
            subagent_scores=RubricScores({"Correctness": 9.9, "Tests": 9.9}),
        )
        self.assertEqual(card.verdict, GateVerdict.REDO_REQUIRED)

    def test_critical_defect_blocks_pass_even_with_high_numeric_scores(self) -> None:
        critical = Defect(
            owner="security-agent",
            severity="Critical",
            location="src/client.ts:12",
            root_cause="Secret key exposed in frontend bundle",
            required_fix="Move secret to server environment variable",
        )
        card = evaluate_dual_gate(
            process_name="Pre-launch Security Audit",
            subagent_name="security-agent",
            cycle=1,
            evidence_verified=["rg secret scan"],
            md_scores=RubricScores({"Oversight": 9.9}),
            subagent_scores=RubricScores({"Audit": 9.9}),
            defects=[critical],
        )
        self.assertEqual(card.verdict, GateVerdict.REDO_REQUIRED)

    def test_circuit_breaker_at_max_cycles(self) -> None:
        card = evaluate_dual_gate(
            process_name="External API Sync",
            subagent_name="backend-agent",
            cycle=5,
            evidence_verified=["Curl returned 401 unauthorized"],
            md_scores=RubricScores({"Oversight": 9.8}),
            subagent_scores=RubricScores({"Integration": 8.5}),
            max_cycles=5,
        )
        self.assertEqual(card.verdict, GateVerdict.BLOCKED_BELOW_9_8)

    def test_invalid_scores_weights_or_missing_evidence_raise(self) -> None:
        with self.assertRaises(ValueError):
            RubricScores({"Bad": 10.5})
        with self.assertRaises(ValueError):
            RubricScores({"NaN": float("nan")})
        with self.assertRaises(ValueError):
            RubricScores({"A": 9.9}, weights={"A": float("nan")})
        with self.assertRaises(ValueError):
            RubricScores({"A": 9.9}, weights={"A": float("inf")})
        with self.assertRaises(ValueError):
            RubricScores({"A": 9.9}, weights={"A": True})  # type: ignore[dict-item]
        with self.assertRaises(ValueError):
            evaluate_dual_gate(
                process_name="   ",
                subagent_name="backend-agent",
                cycle=1,
                evidence_verified=["test"],
                md_scores=RubricScores({"Overall": 10.0}),
                subagent_scores=RubricScores({"Overall": 10.0}),
            )
        with self.assertRaises(ValueError):
            evaluate_dual_gate(
                process_name="Valid",
                subagent_name="   ",
                cycle=1,
                evidence_verified=["test"],
                md_scores=RubricScores({"Overall": 10.0}),
                subagent_scores=RubricScores({"Overall": 10.0}),
            )
        with self.assertRaises(ValueError):
            evaluate_dual_gate(
                process_name="Valid",
                subagent_name="backend-agent",
                cycle=1,
                max_cycles=0,
                evidence_verified=["test"],
                md_scores=RubricScores({"Overall": 10.0}),
                subagent_scores=RubricScores({"Overall": 10.0}),
            )
        with self.assertRaises(ValueError):
            evaluate_dual_gate(
                process_name="No Evidence",
                subagent_name="backend-agent",
                cycle=1,
                evidence_verified=[],
                md_scores=RubricScores({"Overall": 10.0}),
                subagent_scores=RubricScores({"Overall": 10.0}),
            )

    def test_bundled_wheel_registry_matches_skill_reference(self) -> None:
        skill_reg = json.loads(
            (REPO_ROOT / "skills" / "md-team-lead" / "references" / "agent_plugins.json").read_text(
                encoding="utf-8"
            )
        )
        wheel_reg = json.loads(
            (REPO_ROOT / "md_manager" / "data" / "agent_plugins.json").read_text(encoding="utf-8")
        )
        self.assertEqual(skill_reg, wheel_reg)


class TestCLI(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "md_manager", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_cli_validate_and_list_agents(self) -> None:
        res_val = self._run_cli("validate")
        self.assertEqual(res_val.returncode, 0, res_val.stderr)
        self.assertIn("VALID registry", res_val.stdout)

        # Verify --registry works after the subcommand as well as before it
        reg_rel = "skills/md-team-lead/references/agent_plugins.json"
        res_val_after = self._run_cli("validate", "--registry", reg_rel)
        self.assertEqual(res_val_after.returncode, 0, res_val_after.stderr)
        self.assertIn("VALID registry", res_val_after.stdout)

        res_list = self._run_cli("list-agents", "--registry", reg_rel, "--json")
        self.assertEqual(res_list.returncode, 0, res_list.stderr)
        payload = json.loads(res_list.stdout)
        self.assertEqual(payload["counts"]["inside"], 3)
        self.assertGreaterEqual(payload["counts"]["plugins"], 12)

    def test_cli_route_evaluate_defects_and_exit_codes(self) -> None:
        res_route = self._run_cli("route", "Build trending reels B-roll + voiceover", "--json")
        self.assertEqual(res_route.returncode, 0, res_route.stderr)
        data = json.loads(res_route.stdout)
        self.assertEqual(data["pipeline"], "viral-media-production")

        res_pass = self._run_cli(
            "evaluate",
            "--process",
            "CLI Smoke",
            "--subagent",
            "qa-tester-agent",
            "--evidence",
            "unittest passed",
            "--md-score",
            "Oversight=9.9",
            "--subagent-score",
            "Tests=9.9",
        )
        self.assertEqual(res_pass.returncode, 0, res_pass.stderr)
        self.assertIn("PASS", res_pass.stdout)

        res_redo = self._run_cli(
            "evaluate",
            "--process",
            "CLI Smoke",
            "--subagent",
            "qa-tester-agent",
            "--evidence",
            "1 test failed",
            "--md-score",
            "Oversight=9.9",
            "--subagent-score",
            "Tests=8.5",
        )
        self.assertEqual(res_redo.returncode, 1)
        self.assertIn("REDO_REQUIRED", res_redo.stdout)

        # Critical --defect blocks PASS even when scores are 9.9
        res_crit = self._run_cli(
            "evaluate",
            "--process",
            "Security Gate",
            "--subagent",
            "security-agent",
            "--evidence",
            "secret scan",
            "--md-score",
            "Oversight=9.9",
            "--subagent-score",
            "Audit=9.9",
            "--defect",
            "security-agent|Critical|src/app.ts:4|Leaked API key|Move key to server env",
        )
        self.assertEqual(res_crit.returncode, 1)
        self.assertIn("REDO_REQUIRED", res_crit.stdout)
        self.assertIn("Leaked API key", res_crit.stdout)

        # Blocked exit code is 2; runtime error exit code is 3 (distinct)
        res_blocked = self._run_cli(
            "evaluate",
            "--process",
            "External Gate",
            "--subagent",
            "backend-agent",
            "--evidence",
            "401 upstream",
            "--md-score",
            "Oversight=9.8",
            "--subagent-score",
            "Integration=8.0",
            "--blocked",
        )
        self.assertEqual(res_blocked.returncode, 2)
        self.assertIn("BLOCKED_BELOW_9.8", res_blocked.stdout)

        res_err = self._run_cli("validate", "--registry", "nonexistent_registry.json")
        self.assertEqual(res_err.returncode, 3)
        self.assertIn("Error:", res_err.stderr)


if __name__ == "__main__":
    unittest.main()
