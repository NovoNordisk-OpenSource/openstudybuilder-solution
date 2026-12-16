import datetime
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Self

from clinical_mdr_api.domains.user_info import UserInfoService
from clinical_mdr_api.utils import normalize_string
from common import exceptions


@dataclass(frozen=True)
class StudyStratificationLevelReferenceVO:
    """
    Read-only reference to a study stratification level linked to a stratification factor.
    The link is owned by the level, the factor has no way to assign levels.
    """

    stratification_level_uid: str
    name: str | None
    short_name: str | None


@dataclass(frozen=True)
class StudySelectionStratificationFactorVO:
    """
    The StudySelectionStratificationFactorVO acts as the value object for a single
    selection between a study and a stratification factor
    """

    study_selection_uid: str
    study_uid: str | None
    name: str
    short_name: str
    code: str | None
    description: str | None
    start_date: datetime.datetime = field(compare=False)
    author_id: str
    end_date: datetime.datetime | None
    status: str | None
    change_type: str | None
    author_username: str | None = None
    accepted_version: bool = False
    activity_instance_uid: str | None = None
    # read-only; a newer Final version of the linked activity instance exists.
    # Part of the equality so that a no-op patch of a stale selection is still
    # saved, which re-links the factor to the latest Final version.
    activity_instance_updated: bool = False
    # read-only; name of the pinned activity instance version
    activity_instance_name: str | None = field(default=None, compare=False)
    # read-only, ordered by level order; derived from the levels linking to this
    # factor, so it is not part of the equality of the selection
    stratification_levels: tuple[StudyStratificationLevelReferenceVO, ...] = field(
        default=(), compare=False
    )

    @classmethod
    def from_input_values(
        cls,
        author_id: str,
        name: str,
        short_name: str,
        study_selection_uid: str | None = None,
        study_uid: str | None = None,
        code: str | None = None,
        description: str | None = None,
        activity_instance_uid: str | None = None,
        activity_instance_updated: bool = False,
        activity_instance_name: str | None = None,
        stratification_levels: Iterable[StudyStratificationLevelReferenceVO] = (),
        start_date: datetime.datetime | None = None,
        end_date: datetime.datetime | None = None,
        status: str | None = None,
        change_type: str | None = None,
        accepted_version: bool = False,
        generate_uid_callback: Callable[[], str] = lambda: "",
    ) -> Self:
        """
        Factory method
        """
        if study_selection_uid is None:
            study_selection_uid = generate_uid_callback()

        if start_date is None:
            start_date = datetime.datetime.now(datetime.UTC)

        return cls(
            study_uid=study_uid,
            study_selection_uid=normalize_string(study_selection_uid),
            name=name,
            short_name=short_name,
            code=code,
            description=description,
            activity_instance_uid=activity_instance_uid,
            activity_instance_updated=activity_instance_updated,
            activity_instance_name=activity_instance_name,
            stratification_levels=tuple(stratification_levels),
            start_date=start_date,
            author_id=author_id,
            author_username=UserInfoService.get_author_username_from_id(author_id),
            end_date=end_date,
            status=status,
            change_type=change_type,
            accepted_version=accepted_version,
        )

    def validate(
        self,
        activity_instance_exists_callback: Callable[[str], bool] = lambda x: True,
        stratification_factor_exists_callback_by: Callable[
            [str, str, StudySelectionStratificationFactorVO], bool
        ] = lambda x, y, z: True,
    ) -> None:
        """
        Validating business logic for a VO
        """
        exceptions.ValidationException.raise_if(
            not self.name or not self.short_name,
            msg="Stratification Factor Name and Short Name must not be empty.",
        )
        exceptions.ValidationException.raise_if(
            self.activity_instance_uid
            and not activity_instance_exists_callback(self.activity_instance_uid),
            msg=f"There is no Final Activity Instance with UID '{self.activity_instance_uid}'.",
        )

        exceptions.ValidationException.raise_if(
            self.name
            and stratification_factor_exists_callback_by("name", "name", self),
            msg=f"Value '{self.name}' in field Stratification Factor Name is not unique for the study.",
        )

        exceptions.ValidationException.raise_if(
            self.short_name
            and stratification_factor_exists_callback_by(
                "short_name", "short_name", self
            ),
            msg=f"Value '{self.short_name}' in field Stratification Factor Short Name is not unique for the study.",
        )

        exceptions.ValidationException.raise_if(
            self.code
            and stratification_factor_exists_callback_by("code", "code", self),
            msg=f"Value '{self.code}' in field Stratification Factor code is not unique for the study.",
        )


@dataclass
class StudySelectionStratificationFactorAR:
    _study_uid: str
    _study_stratification_factors_selection: tuple[
        StudySelectionStratificationFactorVO, ...
    ]
    repository_closure_data: Any = field(
        init=False, compare=False, repr=True, default=None
    )

    @property
    def study_uid(self) -> str:
        return self._study_uid

    @property
    def study_stratification_factors_selection(
        self,
    ) -> tuple[StudySelectionStratificationFactorVO, ...]:
        return self._study_stratification_factors_selection

    def get_specific_stratification_factor_selection(
        self, stratification_factor_uid: str
    ) -> tuple[StudySelectionStratificationFactorVO, int]:
        for order, selection in enumerate(
            self.study_stratification_factors_selection, start=1
        ):
            if selection.study_selection_uid == stratification_factor_uid:
                return selection, order
        raise exceptions.NotFoundException(
            "Study Stratification Factor", stratification_factor_uid
        )

    @classmethod
    def from_repository_values(
        cls,
        study_uid: str,
        study_stratification_factors_selection: Iterable[
            StudySelectionStratificationFactorVO
        ],
    ) -> Self:
        return cls(
            _study_uid=normalize_string(study_uid),
            _study_stratification_factors_selection=tuple(
                study_stratification_factors_selection
            ),
        )

    def add_stratification_factor_selection(
        self,
        study_stratification_factor_selection: StudySelectionStratificationFactorVO,
        activity_instance_exists_callback: Callable[[str], bool] = lambda x: True,
        stratification_factor_exists_callback_by: Callable[
            [str, str, StudySelectionStratificationFactorVO], bool
        ] = lambda x, y, z: True,
        validate: bool = True,
    ) -> None:
        """Adding a new study stratification factor to the selection"""
        if validate:
            study_stratification_factor_selection.validate(
                activity_instance_exists_callback=activity_instance_exists_callback,
                stratification_factor_exists_callback_by=stratification_factor_exists_callback_by,
            )
        self._study_stratification_factors_selection = (
            *self._study_stratification_factors_selection,
            study_stratification_factor_selection,
        )

    def remove_stratification_factor_selection(self, study_selection_uid: str) -> None:
        """Removing a study stratification factor"""
        self._study_stratification_factors_selection = tuple(
            selection
            for selection in self.study_stratification_factors_selection
            if selection.study_selection_uid != study_selection_uid
        )

    def set_new_order_for_selection(
        self, study_selection_uid: str, new_order: int
    ) -> None:
        """Used to reorder a study stratification factor"""
        # robustness principle: clamp the new order into the valid range
        new_order = max(
            1, min(new_order, len(self.study_stratification_factors_selection))
        )
        selected_value, _ = self.get_specific_stratification_factor_selection(
            study_selection_uid
        )
        remaining = [
            selection
            for selection in self.study_stratification_factors_selection
            if selection.study_selection_uid != study_selection_uid
        ]
        remaining.insert(new_order - 1, selected_value)
        self._study_stratification_factors_selection = tuple(remaining)

    def update_selection(
        self,
        updated_study_stratification_factor_selection: StudySelectionStratificationFactorVO,
        activity_instance_exists_callback: Callable[[str], bool] = lambda x: True,
        stratification_factor_exists_callback_by: Callable[
            [str, str, StudySelectionStratificationFactorVO], bool
        ] = lambda x, y, z: True,
        validate: bool = True,
    ) -> None:
        """Used when a study stratification factor is patched"""
        if validate:
            updated_study_stratification_factor_selection.validate(
                activity_instance_exists_callback=activity_instance_exists_callback,
                stratification_factor_exists_callback_by=stratification_factor_exists_callback_by,
            )
        self._study_stratification_factors_selection = tuple(
            (
                updated_study_stratification_factor_selection
                if selection.study_selection_uid
                == updated_study_stratification_factor_selection.study_selection_uid
                else selection
            )
            for selection in self.study_stratification_factors_selection
        )
