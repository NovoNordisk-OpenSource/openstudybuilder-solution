import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

# The importer modules read these at import time; no request is made in these tests
os.environ.setdefault("API_BASE_URL", "http://localhost")
os.environ.setdefault("MDR_MIGRATION_SPONSOR_CODELIST_DEFINITIONS", "")
os.environ.setdefault("MDR_MIGRATION_CODELIST_PARAMETER_SET", "")

from ..run_import_standardcodelistterms1 import (  # noqa: E402  # isort: skip
    StandardCodelistTerms1,
)

HEADER = "library,catalogue,legacy_codelist_id,legacy_codelist_name,new_codelist_name,template_parameter,submission_value,codes_submission_value,preferred_term,definition,extensible,ordinal,synonyms,href"
# The names codelist comes first, before the codes codelist it is paired with.
DEFINITIONS = [
    "Sponsor,SDTM CT,,,Test Name,N,XXTEST,XXTESTCD,Test Name,Test names,Y,N,,",
    "Sponsor,SDTM CT,,,Test Code,N,XXTESTCD,,Test Code,Test codes,Y,N,,",
    "Sponsor,OSB CT,,,Other,N,OTHER,,Other,Other,Y,N,,",
]


class FakeApi:
    """A codelist exists only once the import has created it."""

    def __init__(self):
        self.uids = {}
        self.patch_to_api_async = AsyncMock(return_value=(200, {}))

    def get_codelist_uid(self, submission_value):
        return self.uids.get(submission_value)


class CodelistPairingTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = FakeApi()
        with patch.object(StandardCodelistTerms1, "_start_auth_refresh"):
            self.importer = StandardCodelistTerms1(api=self.api)
        self.posted_bodies = []
        self.importer.post_codelist_approve_name_or_attribute = AsyncMock(
            side_effect=self.create_codelist
        )

    async def create_codelist(self, data, session):
        self.posted_bodies.append(data["body"])
        submission_value = data["body"]["submission_value"]
        self.api.uids[submission_value] = f"CTCodelist_{submission_value}"

    async def import_definitions(self, lines):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "definitions.csv"
            path.write_text("\n".join([HEADER, *lines]) + "\n", encoding="utf-8")
            await self.importer.handle_codelist_definitions(str(path), MagicMock())

    def pairing_calls(self):
        return [call.args[:2] for call in self.api.patch_to_api_async.await_args_list]

    async def test_names_codelist_is_paired_after_codes_codelist_is_created(self):
        await self.import_definitions(DEFINITIONS)
        self.assertEqual(
            self.pairing_calls(),
            [
                (
                    "/ct/codelists/CTCodelist_XXTEST/paired",
                    {"paired_codes_codelist_uid": "CTCodelist_XXTESTCD"},
                )
            ],
        )
        self.assertTrue(
            all("paired_codes_codelist_uid" not in body for body in self.posted_bodies)
        )

    async def test_existing_codelists_are_paired(self):
        self.api.uids = {"XXTEST": "CTCodelist_1", "XXTESTCD": "CTCodelist_2"}
        self.importer.post_codelist_approve_name_or_attribute = AsyncMock()
        await self.import_definitions(DEFINITIONS[:2])
        self.assertEqual(
            self.pairing_calls(),
            [
                (
                    "/ct/codelists/CTCodelist_1/paired",
                    {"paired_codes_codelist_uid": "CTCodelist_2"},
                )
            ],
        )

    async def test_names_codelist_without_its_codes_codelist_is_still_created(self):
        await self.import_definitions(DEFINITIONS[:1])
        self.assertEqual(
            [body["submission_value"] for body in self.posted_bodies], ["XXTEST"]
        )
        self.assertEqual(self.pairing_calls(), [])


if __name__ == "__main__":
    unittest.main()
