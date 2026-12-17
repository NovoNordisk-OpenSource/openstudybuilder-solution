import unittest
from unittest import mock

from clinical_mdr_api.domains.study_selections.study_selection_stratification_factor import (
    StudySelectionStratificationFactorAR,
    StudySelectionStratificationFactorVO,
    StudyStratificationLevelReferenceVO,
)
from clinical_mdr_api.domains.study_selections.study_selection_stratification_level import (
    StudySelectionStratificationLevelAR,
    StudySelectionStratificationLevelVO,
)
from clinical_mdr_api.services.user_info import UserInfoService
from common.exceptions import NotFoundException, ValidationException


def setUpModule():
    patcher = mock.patch.object(
        UserInfoService, "get_author_username_from_id", return_value="author"
    )
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def _factor(uid: str, name: str = "n", short_name: str = "s", **kwargs):
    return StudySelectionStratificationFactorVO.from_input_values(
        author_id="author",
        name=name,
        short_name=short_name,
        study_selection_uid=uid,
        study_uid="Study_000001",
        **kwargs,
    )


def _level(uid: str, name: str = "n", short_name: str = "s", **kwargs):
    kwargs.setdefault("stratification_factor_uid", "F1")
    return StudySelectionStratificationLevelVO.from_input_values(
        author_id="author",
        name=name,
        short_name=short_name,
        study_selection_uid=uid,
        study_uid="Study_000001",
        **kwargs,
    )


class TestStudyStratificationFactor(unittest.TestCase):
    def test__add_and_get__ok(self):
        ar = StudySelectionStratificationFactorAR.from_repository_values(
            "Study_000001", []
        )
        ar.add_stratification_factor_selection(
            _factor("F1"), stratification_factor_exists_callback_by=lambda *_: False
        )
        selection, order = ar.get_specific_stratification_factor_selection("F1")
        self.assertEqual(selection.study_selection_uid, "F1")
        self.assertEqual(order, 1)

    def test__add_not_unique_name__raises(self):
        ar = StudySelectionStratificationFactorAR.from_repository_values(
            "Study_000001", []
        )
        with self.assertRaises(ValidationException):
            ar.add_stratification_factor_selection(
                _factor("F1"),
                stratification_factor_exists_callback_by=lambda *_: True,
            )

    def test__add_empty_name__raises(self):
        ar = StudySelectionStratificationFactorAR.from_repository_values(
            "Study_000001", []
        )
        for name, short_name in [("", "s"), ("n", "")]:
            with self.assertRaises(ValidationException):
                ar.add_stratification_factor_selection(
                    _factor("F1", name=name, short_name=short_name),
                    stratification_factor_exists_callback_by=lambda *_: False,
                )

    def test__get_unknown__raises(self):
        ar = StudySelectionStratificationFactorAR.from_repository_values(
            "Study_000001", []
        )
        with self.assertRaises(NotFoundException):
            ar.get_specific_stratification_factor_selection("nope")

    def test__reorder_and_remove__ok(self):
        ar = StudySelectionStratificationFactorAR.from_repository_values(
            "Study_000001", [_factor("F1"), _factor("F2"), _factor("F3")]
        )
        ar.set_new_order_for_selection("F3", 1)
        self.assertEqual(
            [x.study_selection_uid for x in ar.study_stratification_factors_selection],
            ["F3", "F1", "F2"],
        )
        ar.remove_stratification_factor_selection("F1")
        self.assertEqual(len(ar.study_stratification_factors_selection), 2)

    def test__levels_are_read_only_references__not_part_of_equality(self):
        level = StudyStratificationLevelReferenceVO(
            stratification_level_uid="L1", name="n", short_name="s"
        )
        self.assertEqual(_factor("F1"), _factor("F1", stratification_levels=[level]))
        self.assertEqual(
            _factor("F1", stratification_levels=[level]).stratification_levels, (level,)
        )


class TestStudyStratificationLevel(unittest.TestCase):
    def test__add_empty_name__raises(self):
        ar = StudySelectionStratificationLevelAR.from_repository_values(
            "Study_000001", []
        )
        for name, short_name in [("", "s"), ("n", "")]:
            with self.assertRaises(ValidationException):
                ar.add_stratification_level_selection(
                    _level("L1", name=name, short_name=short_name),
                    stratification_level_exists_callback_by=lambda *_: False,
                )

    def test__unknown_factor__raises(self):
        ar = StudySelectionStratificationLevelAR.from_repository_values(
            "Study_000001", []
        )
        with self.assertRaises(ValidationException):
            ar.add_stratification_level_selection(
                _level("L1", stratification_factor_uid="F1"),
                stratification_factor_exists_callback=lambda *_: False,
            )

    def test__data_response_value_without_factor__raises(self):
        ar = StudySelectionStratificationLevelAR.from_repository_values(
            "Study_000001", []
        )
        with self.assertRaises(ValidationException):
            ar.add_stratification_level_selection(
                _level("L1", data_response_value_uid="CTTermRoot_000001")
            )

    def test__data_response_value_not_allowed__raises(self):
        ar = StudySelectionStratificationLevelAR.from_repository_values(
            "Study_000001", []
        )
        with self.assertRaises(ValidationException):
            ar.add_stratification_level_selection(
                _level(
                    "L1",
                    stratification_factor_uid="F1",
                    data_response_value_uid="CTTermRoot_000001",
                ),
                data_response_value_allowed_callback=lambda *_: False,
            )

    def test__data_response_value_allowed__ok(self):
        ar = StudySelectionStratificationLevelAR.from_repository_values(
            "Study_000001", []
        )
        ar.add_stratification_level_selection(
            _level(
                "L1",
                stratification_factor_uid="F1",
                data_response_value_uid="CTTermRoot_000001",
            ),
            data_response_value_allowed_callback=lambda *_: True,
            stratification_level_exists_callback_by=lambda *_: False,
        )
        selection, _ = ar.get_specific_stratification_level_selection("L1")
        self.assertEqual(selection.data_response_value_uid, "CTTermRoot_000001")

    def test__update__replaces_selection(self):
        ar = StudySelectionStratificationLevelAR.from_repository_values(
            "Study_000001", [_level("L1", stratification_factor_uid="F1")]
        )
        ar.update_selection(
            _level("L1", name="renamed", stratification_factor_uid="F1"),
            stratification_level_exists_callback_by=lambda *_: False,
        )
        selection, _ = ar.get_specific_stratification_level_selection("L1")
        self.assertEqual(selection.name, "renamed")
