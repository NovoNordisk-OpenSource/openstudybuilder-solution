"""Regression tests for structured and raw-patch hook inputs."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

from _tools.hooks.block_generated_files import edited_paths

HOOKS = Path(__file__).resolve().parents[1] / "hooks"


class TestHookInputs(unittest.TestCase):
    def run_hook(self, name, tool_input):
        return subprocess.run(
            [sys.executable, str(HOOKS / name)],
            input=json.dumps({"tool_input": tool_input}),
            capture_output=True,
            text=True,
            check=False,
        )

    def test_structured_edits_preserve_existing_behavior(self):
        self.assertEqual(
            edited_paths({"file_path": "docs/test report.md"}), ["docs/test report.md"]
        )
        self.assertEqual(edited_paths(None), [])
        for name in ("openapi.json", "uv.lock", "package-lock.json"):
            with self.subTest(name=name):
                result = self.run_hook(
                    "block_generated_files.py", {"file_path": f"nested/{name}"}
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("generated", result.stderr)

    def test_raw_patch_includes_all_operations_and_move_destinations(self):
        patch = """*** Begin Patch
*** Add File: docs/test report.md
+Report
*** Update File: _tools/source.py
*** Move to: _tools/destination.py
@@
-old
+new
*** Delete File: docs/obsolete.md
*** End Patch
"""
        self.assertEqual(
            edited_paths(patch),
            [
                "docs/test report.md",
                "_tools/source.py",
                "_tools/destination.py",
                "docs/obsolete.md",
            ],
        )
        result = self.run_hook("block_generated_files.py", patch)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_generated_targets_are_blocked_anywhere_in_raw_patch(self):
        for name in ("openapi.json", "uv.lock", "package-lock.json"):
            for operation in ("Add File", "Update File", "Delete File", "Move to"):
                with self.subTest(name=name, operation=operation):
                    header = f"*** {operation}: nested/{name}\n"
                    if operation == "Move to":
                        header = "*** Update File: ordinary.json\n" + header
                    patch = (
                        "*** Begin Patch\n"
                        "*** Add File: docs/report.md\n+Report\n"
                        + header
                        + "*** End Patch\n"
                    )
                    result = self.run_hook("block_generated_files.py", patch)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("generated", result.stderr)

    def test_patch_body_is_not_treated_as_file_headers(self):
        patch = """*** Begin Patch
*** Add File: docs/report.md
+*** Update File: api/openapi.json
+Documenting a patch example.
*** End Patch
"""
        self.assertEqual(edited_paths(patch), ["docs/report.md"])
        result = self.run_hook("block_generated_files.py", patch)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unsupported_inputs_fail_explicitly(self):
        for tool_input in ("not a patch", "*** Begin Patch\n*** End Patch", 123):
            with self.subTest(tool_input=tool_input):
                result = self.run_hook("block_generated_files.py", tool_input)
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stderr)
        with self.assertRaisesRegex(TypeError, "file_path"):
            edited_paths({"file_path": ["docs/report.md"]})

    def test_formatter_accepts_structured_and_multifile_patch_inputs(self):
        for tool_input in (
            {"file_path": str(HOOKS / "block_generated_files.py")},
            "*** Begin Patch\n"
            "*** Update File: _tools/hooks/block_generated_files.py\n"
            "*** Update File: _tools/hooks/format_files.py\n"
            "*** End Patch\n",
        ):
            with self.subTest(tool_input=tool_input):
                result = self.run_hook("format_files.py", tool_input)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
