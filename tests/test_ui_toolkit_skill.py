from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "assets" / "project-skills" / "unity-ui-toolkit-design"
AUDIT = SKILL / "scripts" / "audit_ui.py"
NEW_SCREEN = SKILL / "scripts" / "new_screen.py"
INSTALL = REPO / "scripts" / "install_agent_skills.py"
INSTALL_GLOBAL = REPO / "scripts" / "install_global_ui_skill.py"
ARCHETYPES = ("L01", "L02", "L03", "L04", "L06", "L07", "L09")


class UiToolkitSkillTests(unittest.TestCase):
    def run_python(
        self, script: Path, *arguments: str, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *arguments],
            check=False,
            capture_output=True,
            text=True,
            env=env,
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


    def test_archetypes_share_one_kit_and_pass_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = Path(directory) / "Assets" / "UI"
            for archetype in ARCHETYPES:
                generated = self.run_python(
                    NEW_SCREEN,
                    "--name", f"Screen{archetype}",
                    "--output", str(ui / archetype),
                    "--archetype", archetype,
                )
                self.assertEqual(generated.returncode, 0, generated.stderr)
                self.assertEqual(
                    [path.name for path in (ui / archetype).iterdir()],
                    [f"Screen{archetype}Screen.uxml"],
                )
                document = ElementTree.parse(ui / archetype / f"Screen{archetype}Screen.uxml")
                styles = [
                    (ui / archetype / node.attrib["src"]).resolve()
                    for node in document.iter("Style")
                ]
                self.assertEqual(len(styles), 5)
                for style in styles:
                    self.assertEqual(style.parent, (ui / "Kit").resolve())
                    self.assertTrue(style.is_file(), style)
            self.assertEqual(len(list(ui.rglob("SafeAreaController.cs"))), 1)

            audited = self.run_python(AUDIT, str(ui), "--strict")
            self.assertEqual(audited.returncode, 0, audited.stdout + audited.stderr)
            self.assertIn("100/100", audited.stdout)

    def test_archetype_columns_are_applied_and_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = Path(directory) / "UI"
            bag = self.run_python(
                NEW_SCREEN, "--name", "Bag", "--output", str(ui / "Bag"),
                "--archetype", "L01", "--columns", "4",
            )
            self.assertEqual(bag.returncode, 0, bag.stderr)
            uxml = (ui / "Bag" / "BagScreen.uxml").read_text(encoding="utf-8")
            self.assertIn('name="main-grid" class="mg-grid mg-grid--cols-4', uxml)

            shop = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--output", str(ui / "Shop"),
                "--archetype", "L03", "--columns", "5",
            )
            self.assertEqual(shop.returncode, 2)
            self.assertFalse((ui / "Shop").exists())

    def test_archetype_force_keeps_project_tone(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = Path(directory) / "UI"
            arguments = (
                "--name", "Shop", "--output", str(ui / "Shop"), "--archetype", "L03",
            )
            self.assertEqual(self.run_python(NEW_SCREEN, *arguments).returncode, 0)
            tone = ui / "Kit" / "MobileGameTokens.uss"
            tone.write_text("project tone", encoding="utf-8")

            refused = self.run_python(NEW_SCREEN, *arguments)
            forced = self.run_python(NEW_SCREEN, *arguments, "--force")
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(forced.returncode, 0, forced.stderr)
            self.assertEqual(tone.read_text(encoding="utf-8"), "project tone")

    def test_archetype_skips_controller_the_project_already_has(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = Path(directory) / "Assets" / "UI"
            base = self.run_python(NEW_SCREEN, "--name", "Home", "--output", str(ui / "Home"))
            shop = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--output", str(ui / "Shop"), "--archetype", "L03"
            )
            self.assertEqual(base.returncode, 0, base.stderr)
            self.assertEqual(shop.returncode, 0, shop.stderr)
            self.assertEqual(
                [path.parent.name for path in ui.rglob("SafeAreaController.cs")], ["Home"]
            )

    def test_base_mode_skips_controller_the_kit_already_has(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = Path(directory) / "Assets" / "UI"
            shop = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--output", str(ui / "Shop"), "--archetype", "L03"
            )
            base = self.run_python(NEW_SCREEN, "--name", "Home", "--output", str(ui / "Home"))
            again = self.run_python(
                NEW_SCREEN, "--name", "Home", "--output", str(ui / "Home"), "--force"
            )
            self.assertEqual(shop.returncode, 0, shop.stderr)
            self.assertEqual(base.returncode, 0, base.stderr)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertEqual(
                [path.parent.name for path in ui.rglob("SafeAreaController.cs")], ["Kit"]
            )

    def test_unrelated_script_with_the_same_file_name_is_not_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            assets = Path(directory) / "Assets"
            other = assets / "Vendor" / "SafeAreaController.cs"
            other.parent.mkdir(parents=True)
            other.write_text(
                "namespace Vendor { public class SafeAreaController {} }", encoding="utf-8"
            )
            shop = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--output", str(assets / "UI" / "Shop"),
                "--archetype", "L03",
            )
            self.assertEqual(shop.returncode, 0, shop.stderr)
            self.assertTrue((assets / "UI" / "Kit" / "SafeAreaController.cs").is_file())

    def test_controller_detection_reads_the_declaration(self):
        cases = (
            ("namespace  Game.UI\n{\n    public sealed class SafeAreaController {}\n}", False),
            ("namespace Game.UI;\npublic class SafeAreaController {}", False),
            ("namespace Game.UI.Tools { public class SafeAreaController {} }", True),
        )
        for text, installs in cases:
            with self.subTest(text=text), tempfile.TemporaryDirectory() as directory:
                assets = Path(directory) / "Assets"
                existing = assets / "Scripts" / "SafeAreaController.cs"
                existing.parent.mkdir(parents=True)
                existing.write_text(text, encoding="utf-8")
                shop = self.run_python(
                    NEW_SCREEN, "--name", "Shop", "--output", str(assets / "UI" / "Shop"),
                    "--archetype", "L03",
                )
                self.assertEqual(shop.returncode, 0, shop.stderr)
                self.assertEqual(
                    (assets / "UI" / "Kit" / "SafeAreaController.cs").is_file(), installs
                )

    def test_parallel_generators_keep_one_controller_and_complete_kit(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = Path(directory) / "Assets" / "UI"
            commands = [
                [sys.executable, str(NEW_SCREEN), "--name", f"Base{index}",
                 "--output", str(ui / f"Base{index}")]
                for index in range(4)
            ] + [
                [sys.executable, str(NEW_SCREEN), "--name", f"Shop{index}",
                 "--output", str(ui / f"Shop{index}"), "--archetype", "L03"]
                for index in range(4)
            ]
            processes = [
                subprocess.Popen(
                    command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
                )
                for command in commands
            ]
            for process in processes:
                _, stderr = process.communicate()
                self.assertEqual(process.returncode, 0, stderr)

            self.assertEqual(len(list(ui.rglob("SafeAreaController.cs"))), 1)
            source = SKILL / "assets" / "archetypes" / "MobileGameLayouts.uss"
            self.assertEqual(
                (ui / "Kit" / "MobileGameLayouts.uss").read_bytes(), source.read_bytes()
            )
            audited = self.run_python(AUDIT, str(ui), "--strict")
            self.assertEqual(audited.returncode, 0, audited.stdout + audited.stderr)

    def test_archetype_rejects_unsafe_targets_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            kit = root / "Kit"
            collision = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--archetype", "L03",
                "--output", str(kit / "MobileGameTokens.uss"), "--kit-dir", str(kit),
            )
            self.assertEqual(collision.returncode, 1)
            self.assertFalse(kit.exists())

            (root / "Shop").mkdir()
            (root / "Shop" / "ShopScreen.uxml").symlink_to(root / "outside.uxml")
            linked = self.run_python(
                NEW_SCREEN, "--name", "Shop", "--archetype", "L03",
                "--output", str(root / "Shop"), "--force",
            )
            self.assertEqual(linked.returncode, 1)
            self.assertFalse((root / "outside.uxml").exists())
            self.assertFalse(kit.exists())

    def test_archetype_escapes_kit_path_in_uxml(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            generated = self.run_python(
                NEW_SCREEN, "--name", "Quest", "--archetype", "L09",
                "--output", str(root / "Quest"), "--kit-dir", str(root / "R&D Kit"),
            )
            self.assertEqual(generated.returncode, 0, generated.stderr)
            document = ElementTree.parse(root / "Quest" / "QuestScreen.uxml")
            sources = [node.get("src") for node in document.iter("Style")]
            self.assertIn("../R&D Kit/MobileGameTokens.uss", sources)

    def test_global_installer_removes_obsolete_mcp_workflow(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            stale = (
                home / ".claude" / "skills" / "unity-ui-toolkit-design"
                / "references" / "unity-mcp-workflow.md"
            )
            stale.parent.mkdir(parents=True)
            stale.write_text("stale", encoding="utf-8")

            result = self.run_python(INSTALL_GLOBAL, env={**os.environ, "HOME": str(home)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(stale.exists())
            for agent in (".claude", ".codex"):
                installed = home / agent / "skills" / "unity-ui-toolkit-design"
                self.assertTrue((installed / "references" / "unity-cli-workflow.md").is_file())
                self.assertTrue((installed / "assets" / "archetypes" / "L03.uxml").is_file())

    def test_global_installer_leaves_symlinked_installs_alone(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / "home"
            checkout = Path(directory) / "checkout" / "references"
            checkout.mkdir(parents=True)
            kept = checkout / "unity-mcp-workflow.md"
            kept.write_text("other checkout", encoding="utf-8")
            installed = home / ".claude" / "skills" / "unity-ui-toolkit-design"
            installed.mkdir(parents=True)
            (installed / "references").symlink_to(checkout, target_is_directory=True)

            result = self.run_python(INSTALL_GLOBAL, env={**os.environ, "HOME": str(home)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("SKIP", result.stdout)
            self.assertEqual(kept.read_text(encoding="utf-8"), "other checkout")
            self.assertEqual([path.name for path in checkout.iterdir()], [kept.name])
            self.assertFalse((installed / "SKILL.md").exists())
            self.assertTrue(
                (home / ".codex" / "skills" / "unity-ui-toolkit-design" / "SKILL.md").is_file()
            )

    def test_global_installer_does_not_write_through_a_linked_file(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory) / "home"
            outside = Path(directory) / "outside.md"
            outside.write_text("other checkout", encoding="utf-8")
            references = home / ".codex" / "skills" / "unity-ui-toolkit-design" / "references"
            references.mkdir(parents=True)
            (references / "archetypes.md").symlink_to(outside)

            result = self.run_python(INSTALL_GLOBAL, env={**os.environ, "HOME": str(home)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("SKIP", result.stdout)
            self.assertEqual(outside.read_text(encoding="utf-8"), "other checkout")
            self.assertFalse((references.parent / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()
