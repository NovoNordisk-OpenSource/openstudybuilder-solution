import unittest

from clinical_mdr_api.domains.concepts.activities.activity_item import (
    ActivityItemVO,
    CTTermItem,
    derive_sdtmig_version_ranges,
    sdtmig_version_sort_key,
)


def _term(uid: str, from_version: str | None = None) -> CTTermItem:
    return CTTermItem(
        uid=uid,
        name=uid,
        codelist_uid="codelist",
        from_sdtmig_version=from_version,
    )


class TestSdtmigVersionRanges(unittest.TestCase):
    def test__sort_key__orders_numerically(self):
        versions = ["3.10", "3.4", "3.2", None, "4.0"]
        self.assertEqual(
            sorted(versions, key=sdtmig_version_sort_key),
            [None, "3.2", "3.4", "3.10", "4.0"],
        )

    def test__no_versions__all_terms_stay_open(self):
        terms = derive_sdtmig_version_ranges([_term("A"), _term("B")])
        self.assertEqual([t.to_sdtmig_version for t in terms], [None, None])
        self.assertEqual([t.from_sdtmig_version for t in terms], [None, None])

    def test__baseline_and_versioned_term__baseline_closed_at_from(self):
        terms = derive_sdtmig_version_ranges([_term("LB"), _term("LBX", "3.4")])
        self.assertEqual(terms[0].to_sdtmig_version, "3.4")
        self.assertIsNone(terms[0].from_sdtmig_version)
        self.assertIsNone(terms[1].to_sdtmig_version)
        self.assertEqual(terms[1].from_sdtmig_version, "3.4")

    def test__chain_of_versions__each_closed_at_next_from(self):
        terms = derive_sdtmig_version_ranges(
            [_term("C", "3.10"), _term("A"), _term("B", "3.4")]
        )
        self.assertEqual(
            [(t.uid, t.from_sdtmig_version, t.to_sdtmig_version) for t in terms],
            [("C", "3.10", None), ("A", None, "3.4"), ("B", "3.4", "3.10")],
        )

    def test__input_terms_not_mutated(self):
        original = _term("LB")
        derive_sdtmig_version_ranges([original, _term("LBX", "3.4")])
        self.assertIsNone(original.to_sdtmig_version)

    def test__activity_item_vo__derives_ranges_from_repository_values(self):
        item = ActivityItemVO.from_repository_values(
            is_adam_param_specific=False,
            activity_item_class_uid="domain-class",
            activity_item_class_name="domain",
            ct_codelist=None,
            ct_terms=[_term("LB"), _term("LBX", "3.4")],
            unit_definitions=[],
        )
        self.assertEqual(
            [t.to_sdtmig_version for t in item.ct_terms],
            ["3.4", None],
        )
