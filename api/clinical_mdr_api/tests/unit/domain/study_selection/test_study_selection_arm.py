import pytest

from clinical_mdr_api.domains.study_selections.study_selection_arm import (
    StudySelectionArmAR,
    StudySelectionArmVO,
)
from clinical_mdr_api.services.user_info import UserInfoService
from clinical_mdr_api.tests.unit.domain.utils import AUTHOR_ID
from common import exceptions

STUDY_UID = "Study_000001"


@pytest.fixture(autouse=True)
def _no_author_lookup(monkeypatch):
    # The arm VO factory resolves the author's username from the database
    monkeypatch.setattr(
        UserInfoService, "get_author_username_from_id", lambda author_id: author_id
    )


def _arm(uid: str) -> StudySelectionArmVO:
    return StudySelectionArmVO.from_input_values(
        author_id=AUTHOR_ID,
        study_selection_uid=uid,
        study_uid=STUDY_UID,
        name=f"name {uid}",
        short_name=f"short {uid}",
    )


def _aggregate(*uids: str) -> StudySelectionArmAR:
    return StudySelectionArmAR.from_repository_values(
        study_uid=STUDY_UID, study_arms_selection=[_arm(uid) for uid in uids]
    )


def _uids(aggregate: StudySelectionArmAR) -> list[str]:
    return [arm.study_selection_uid for arm in aggregate.study_arms_selection]


@pytest.mark.parametrize(
    "order, expected_uids",
    [
        pytest.param(None, ["X", "Y", "Z", "NEW"], id="no order appends"),
        pytest.param(1, ["NEW", "X", "Y", "Z"], id="order 1 inserts first"),
        pytest.param(2, ["X", "NEW", "Y", "Z"], id="middle order shifts the rest"),
        pytest.param(3, ["X", "Y", "NEW", "Z"], id="order len inserts before last"),
        pytest.param(4, ["X", "Y", "Z", "NEW"], id="order len+1 appends"),
        pytest.param(99, ["X", "Y", "Z", "NEW"], id="order past the end appends"),
        pytest.param(0, ["NEW", "X", "Y", "Z"], id="order 0 is clamped to first"),
        pytest.param(-3, ["NEW", "X", "Y", "Z"], id="negative order is first"),
    ],
)
def test__add_arm_selection__order__places_new_arm(
    order: int | None, expected_uids: list[str]
):
    aggregate = _aggregate("X", "Y", "Z")

    aggregate.add_arm_selection(_arm("NEW"), order=order)

    assert _uids(aggregate) == expected_uids
    _, final_order = aggregate.get_specific_arm_selection("NEW")
    assert final_order == expected_uids.index("NEW") + 1


def test__add_arm_selection__default_call__appends():
    # Callers that predate `order` (e.g. copy-from-study) must keep appending
    aggregate = _aggregate("X", "Y")

    aggregate.add_arm_selection(_arm("NEW"))

    assert _uids(aggregate) == ["X", "Y", "NEW"]


@pytest.mark.parametrize("order", [None, 1, 5])
def test__add_arm_selection__empty_aggregate__holds_only_new_arm(order: int | None):
    aggregate = _aggregate()

    aggregate.add_arm_selection(_arm("NEW"), order=order)

    assert _uids(aggregate) == ["NEW"]


def test__add_arm_selection__consecutive_ordered_inserts__keep_requested_order():
    # Mirrors a batch of [POST(order=1), POST(order=2)] on a study with X, Y
    aggregate = _aggregate("X", "Y")

    aggregate.add_arm_selection(_arm("NEW1"), order=1)
    aggregate.add_arm_selection(_arm("NEW2"), order=2)

    assert _uids(aggregate) == ["NEW1", "NEW2", "X", "Y"]


def test__add_arm_selection__insert__keeps_existing_value_objects():
    # The repository detects moved arms by identity against its closure data,
    # so an insertion must shift the existing VOs, not replace them
    aggregate = _aggregate("X", "Y")
    existing_x, existing_y = aggregate.study_arms_selection

    aggregate.add_arm_selection(_arm("NEW"), order=1)

    _, moved_x, moved_y = aggregate.study_arms_selection
    assert moved_x is existing_x
    assert moved_y is existing_y


def test__add_arm_selection__failed_validation__leaves_order_untouched():
    aggregate = _aggregate("X", "Y")

    with pytest.raises(exceptions.ValidationException):
        aggregate.add_arm_selection(
            _arm("NEW"),
            arm_exists_callback_by=lambda *_: object(),
            order=1,
        )

    assert _uids(aggregate) == ["X", "Y"]
