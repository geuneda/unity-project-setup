from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "assets" / "project-skills" / "unity-ui-toolkit-design"
AUDIT = SKILL / "scripts" / "audit_ui.py"
NEW_SCREEN = SKILL / "scripts" / "new_screen.py"
INSTALL = REPO / "scripts" / "install_agent_skills.py"


class UiToolkitSkillTests(unittest.TestCase):
    def run_python(self, script: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *arguments],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_starter_passes_strict_audit(self):
        result = self.run_python(
            AUDIT,
            str(SKILL / "assets" / "ui-toolkit-starter"),
            "--strict",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("100/100", result.stdout)

    def test_generator_creates_named_auditable_screen(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Shop"
            generated = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--output", str(output)
            )
            self.assertEqual(generated.returncode, 0, generated.stderr)
            uxml = (output / "ShopScreen.uxml").read_text(encoding="utf-8")
            self.assertIn('text="Shop"', uxml)
            self.assertNotIn("{{SCREEN_NAME}}", uxml)

            audited = self.run_python(AUDIT, str(output), "--strict")
            self.assertEqual(audited.returncode, 0, audited.stdout + audited.stderr)

    def test_generator_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "Home"
            first = self.run_python(
                NEW_SCREEN, "--name", "Home", "--output", str(output)
            )
            second = self.run_python(
                NEW_SCREEN, "--name", "Home", "--output", str(output)
            )
            self.assertEqual(first.returncode, 0)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("refusing to overwrite", second.stderr)

    def test_project_installer_targets_claude_and_codex(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            (project / "Packages").mkdir()
            (project / "Packages" / "manifest.json").write_text(
                json.dumps({"dependencies": {}}),
                encoding="utf-8",
            )
            result = self.run_python(INSTALL, str(project))
            self.assertEqual(result.returncode, 0, result.stderr)
            for relative in (".claude/skills", ".agents/skills"):
                for skill in ("verify-loop", "unity-ui-toolkit-design"):
                    self.assertTrue((project / relative / skill / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
