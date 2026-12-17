import datetime
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Self

from clinical_mdr_api.domains.user_info import UserInfoService
from clinical_mdr_api.utils import normalize_string
from common import exceptions


@dataclass(frozen=True)
class StudySelectionStratificationLevelVO:
    """
    The StudySelectionStratificationLevelVO acts as the value object for a single
    selection between a study and a stratification level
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
    stratification_factor_uid: str
    author_username: str | None = None
    accepted_version: bool = False
    data_response_value_uid: str | None = None
    data_response_value_name: str | None = field(default=None, compare=False)
    data_response_value_codelist_uid: str | None = field(default=None, compare=False)

    @classmethod
    def from_input_values(
        cls,
        author_id: str,
        name: str,
        short_name: str,
        stratification_factor_uid: str,
        study_selection_uid: str | None = None,
        study_uid: str | None = None,
        code: str | None = None,
        description: str | None = None,
        data_response_value_uid: str | None = None,
        data_response_value_name: str | None = None,
        data_response_value_codelist_uid: str | None = None,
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
            stratification_factor_uid=stratification_factor_uid,
            data_response_value_uid=data_response_value_uid,
            data_response_value_name=data_response_value_name,
            data_response_value_codelist_uid=data_response_value_codelist_uid,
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
        stratification_factor_exists_callback: Callable[
            [str, str], bool
        ] = lambda x, y: True,
        data_response_value_allowed_callback: Callable[
            [str, str, str], bool
        ] = lambda x, y, z: True,
        stratification_level_exists_callback_by: Callable[
            [str, str, StudySelectionStratificationLevelVO], bool
        ] = lambda x, y, z: True,
    ) -> None:
        """
        Validating business logic for a VO
        :param stratification_factor_exists_callback: (study_uid, factor_uid) -> exists
        :param data_response_value_allowed_callback:
            (study_uid, factor_uid, term_uid) -> the term is one of the terms the
            activity instance measuring the factor offers as data response value
        :param stratification_level_exists_callback_by: uniqueness check within the study
        """
        exceptions.ValidationException.raise_if(
            not self.name or not self.short_name,
            msg="Stratification Level Name and Short Name must not be empty.",
        )
        exceptions.ValidationException.raise_if(
            self.study_uid
            and not stratification_factor_exists_callback(
                self.study_uid, self.stratification_factor_uid
            ),
            msg=f"There is no Study Stratification Factor with UID '{self.stratification_factor_uid}'.",
        )

        if self.data_response_value_uid:
            exceptions.ValidationException.raise_if(
                self.study_uid
                and not data_response_value_allowed_callback(
                    self.study_uid,
                    self.stratification_factor_uid,
                    self.data_response_value_uid,
                ),
                msg=f"Term with UID '{self.data_response_value_uid}' is not a "
                "valid Data Response Value for the Stratification Factor: it must be a "
                "term of the activity items of the Study Activity Instance "
                "measuring the factor.",
            )

        exceptions.ValidationException.raise_if(
            self.name and stratification_level_exists_callback_by("name", "name", self),
            msg=f"Value '{self.name}' in field Stratification Level Name is not unique for the study.",
        )

        exceptions.ValidationException.raise_if(
            self.short_name
            and stratification_level_exists_callback_by(
                "short_name", "short_name", self
            ),
            msg=f"Value '{self.short_name}' in field Stratification Level Short Name is not unique for the study.",
        )

        exceptions.ValidationException.raise_if(
            self.code and stratification_level_exists_callback_by("code", "code", self),
            msg=f"Value '{self.code}' in field Stratification Level code is not unique for the study.",
        )


@dataclass
class StudySelectionStratificationLevelAR:
    _study_uid: str
    _study_stratification_levels_selection: tuple[
        StudySelectionStratificationLevelVO, ...
    ]
    repository_closure_data: Any = field(
        init=False, compare=False, repr=True, default=None
    )

    @property
    def study_uid(self) -> str:
        return self._study_uid

    @property
    def study_stratification_levels_selection(
        self,
    ) -> tuple[StudySelectionStratificationLevelVO, ...]:
        return self._study_stratification_levels_selection

    def get_specific_stratification_level_selection(
        self, stratification_level_uid: str
    ) -> tuple[StudySelectionStratificationLevelVO, int]:
        for order, selection in enumerate(
            self.study_stratification_levels_selection, start=1
        ):
            if selection.study_selection_uid == stratification_level_uid:
                return selection, order
        raise exceptions.NotFoundException(
            "Study Stratification Level", stratification_level_uid
        )

    @classmethod
    def from_repository_values(
        cls,
        study_uid: str,
        study_stratification_levels_selection: Iterable[
            StudySelectionStratificationLevelVO
        ],
    ) -> Self:
        return cls(
            _study_uid=normalize_string(study_uid),
            _study_stratification_levels_selection=tuple(
                study_stratification_levels_selection
            ),
        )

    def add_stratification_level_selection(
        self,
        study_stratification_level_selection: StudySelectionStratificationLevelVO,
        stratification_factor_exists_callback: Callable[
            [str, str], bool
        ] = lambda x, y: True,
        data_response_value_allowed_callback: Callable[
            [str, str, str], bool
        ] = lambda x, y, z: True,
        stratification_level_exists_callback_by: Callable[
            [str, str, StudySelectionStratificationLevelVO], bool
        ] = lambda x, y, z: True,
        validate: bool = True,
    ) -> None:
        """Adding a new study stratification level to the selection"""
        if validate:
            study_stratification_level_selection.validate(
                stratification_factor_exists_callback=stratification_factor_exists_callback,
                data_response_value_allowed_callback=data_response_value_allowed_callback,
                stratification_level_exists_callback_by=stratification_level_exists_callback_by,
            )
        self._study_stratification_levels_selection = (
            *self._study_stratification_levels_selection,
            study_stratification_level_selection,
        )

    def remove_stratification_level_selection(self, study_selection_uid: str) -> None:
        """Removing a study stratification level"""
        self._study_stratification_levels_selection = tuple(
            selection
            for selection in self.study_stratification_levels_selection
            if selection.study_selection_uid != study_selection_uid
        )

    def set_new_order_for_selection(
        self, study_selection_uid: str, new_order: int
    ) -> None:
        """Used to reorder a study stratification level"""
        # robustness principle: clamp the new order into the valid range
        new_order = max(
            1, min(new_order, len(self.study_stratification_levels_selection))
        )
        selected_value, _ = self.get_specific_stratification_level_selection(
            study_selection_uid
        )
        remaining = [
            selection
            for selection in self.study_stratification_levels_selection
            if selection.study_selection_uid != study_selection_uid
        ]
        remaining.insert(new_order - 1, selected_value)
        self._study_stratification_levels_selection = tuple(remaining)

    def update_selection(
        self,
        updated_study_stratification_level_selection: StudySelectionStratificationLevelVO,
        stratification_factor_exists_callback: Callable[
            [str, str], bool
        ] = lambda x, y: True,
        data_response_value_allowed_callback: Callable[
            [str, str, str], bool
        ] = lambda x, y, z: True,
        stratification_level_exists_callback_by: Callable[
            [str, str, StudySelectionStratificationLevelVO], bool
        ] = lambda x, y, z: True,
        validate: bool = True,
    ) -> None:
        """Used when a study stratification level is patched"""
        if validate:
            updated_study_stratification_level_selection.validate(
                stratification_factor_exists_callback=stratification_factor_exists_callback,
                data_response_value_allowed_callback=data_response_value_allowed_callback,
                stratification_level_exists_callback_by=stratification_level_exists_callback_by,
            )
        self._study_stratification_levels_selection = tuple(
            (
                updated_study_stratification_level_selection
                if selection.study_selection_uid
                == updated_study_stratification_level_selection.study_selection_uid
                else selection
            )
            for selection in self.study_stratification_levels_selection
        )
