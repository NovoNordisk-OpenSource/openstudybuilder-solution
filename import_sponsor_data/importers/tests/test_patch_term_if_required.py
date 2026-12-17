import os
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

# importer.py reads API_BASE_URL at import time; no request is made in these tests
os.environ.setdefault("API_BASE_URL", "http://localhost")

from ..utils.importer import BaseImporter  # noqa: E402  # isort: skip


def existing_term(name, sentence_case):
    # Shape of an item from GET /ct/codelists/{uid}/terms (CTCodelistTerm, flat)
    return {
        "term_uid": "CTTerm_000001",
        "sponsor_preferred_name": name,
        "sponsor_preferred_name_sentence_case": sentence_case,
    }


def csv_term(name, sentence_case):
    return {
        "sponsor_preferred_name": name,
        "sponsor_preferred_name_sentence_case": sentence_case,
        "algorithm": None,
    }


class PatchTermIfRequiredTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        with patch.object(BaseImporter, "_start_auth_refresh"):
            self.importer = BaseImporter(api=MagicMock())
        self.importer.update_term_version = AsyncMock()

    async def patch_names(self, existing, new):
        await self.importer.patch_term_if_required(existing, new, session=None)
        return [
            c.args[2]
            for c in self.importer.update_term_version.await_args_list
            if c.args[1] == "names"
        ]

    async def test_unchanged_creates_no_names_version(self):
        updates = await self.patch_names(
            existing_term("HbA1c", "HbA1c"), csv_term("HbA1c", "HbA1c")
        )
        self.assertEqual(updates, [])

    async def test_preferred_name_change_creates_names_version(self):
        updates = await self.patch_names(
            existing_term("HbA1c", "HbA1c"), csv_term("HbA1c level", "HbA1c")
        )
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0]["sponsor_preferred_name"], "HbA1c level")

    async def test_sentence_case_only_change_creates_names_version(self):
        updates = await self.patch_names(
            existing_term("HbA1c", "hba1c"), csv_term("HbA1c", "HbA1c")
        )
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0]["sponsor_preferred_name"], "HbA1c")
        self.assertEqual(updates[0]["sponsor_preferred_name_sentence_case"], "HbA1c")

    async def test_both_changed_creates_one_names_version(self):
        updates = await self.patch_names(
            existing_term("HbA1c", "hba1c"), csv_term("HbA1c level", "HbA1c level")
        )
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0]["sponsor_preferred_name"], "HbA1c level")
        self.assertEqual(
            updates[0]["sponsor_preferred_name_sentence_case"], "HbA1c level"
        )


if __name__ == "__main__":
    unittest.main()
