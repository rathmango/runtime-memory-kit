from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from runtime_memory_kit.knowledge_lint import _resolve_current_canon_links
from runtime_memory_kit.knowledge_notes import resolve_local_note_reference


class KnowledgeReferenceParsingTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self._tmpdir.name)
        self.note_path = self.root / "product" / "README.md"
        self.note_path.parent.mkdir(parents=True, exist_ok=True)
        self.note_path.write_text("# Product Hub\n", encoding="utf-8")
        self.flow_overview = self.root / "product" / "flow_overview.md"
        self.flow_overview.write_text("# Flow Overview\n", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_resolve_local_note_reference_ignores_route_style_code_spans(self) -> None:
        for raw_reference in ("/", ".", "..", "./", "/checkout", "/packages/start", "https://example.com"):
            with self.subTest(raw_reference=raw_reference):
                self.assertIsNone(resolve_local_note_reference(self.note_path, raw_reference, self.root))

    def test_resolve_local_note_reference_keeps_valid_shared_wiki_note_paths(self) -> None:
        resolved = resolve_local_note_reference(self.note_path, "product/flow_overview.md", self.root)
        self.assertEqual(resolved, "product/flow_overview.md")

    def test_current_canon_link_resolution_skips_route_tokens_but_keeps_valid_notes(self) -> None:
        section = "\n".join(
            [
                "- `/packages`",
                "- `product/flow_overview.md`",
            ]
        )
        resolved = _resolve_current_canon_links(
            section,
            note_path=self.note_path,
            knowledge_root=self.root,
            repo_root=self.root,
        )
        self.assertEqual(resolved, ["product/flow_overview.md"])


if __name__ == "__main__":
    unittest.main()
