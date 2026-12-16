from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Self

from common.exceptions import BusinessLogicException, NotFoundException
from common.utils import convert_to_datetime


@dataclass(frozen=True)
class StudyDataSupplierInputVO:
    data_supplier_uid: str
    study_data_supplier_type_uid: str | None = None
    blinded: bool | None = None
    provided_fields: frozenset[str] = frozenset()

    def is_provided(self, field_name: str) -> bool:
        return field_name in self.provided_fields

    @property
    def key(self) -> tuple[str, str | None]:
        return (self.data_supplier_uid, self.study_data_supplier_type_uid)


@dataclass
class StudyDataSupplierSaveVO:
    """Values needed to persist one data supplier selection version."""

    study_uid: str
    data_supplier_uid: str
    order: int
    uid: str | None = None
    study_data_supplier_type_uid: str | None = None
    blinded: bool | None = None
    provided_fields: frozenset[str] = frozenset()

    def is_provided(self, field_name: str) -> bool:
        return field_name in self.provided_fields


@dataclass
class StudyDataSupplierVO:
    study_uid: str | None
    study_data_supplier_uid: str
    study_data_supplier_order: int | None
    data_supplier_uid: str
    study_data_supplier_type_uid: str | None = None
    name: str | None = None
    description: str | None = None
    order: int | None = None
    api_base_url: str | None = None
    ui_base_url: str | None = None
    blinded: bool | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    author_username: str | None = None
    change_type: str = ""
    study_version: str | None = None
    study_effective_date: datetime | None = None

    @property
    def key(self) -> tuple[str, str | None]:
        return (self.data_supplier_uid, self.study_data_supplier_type_uid)

    @classmethod
    def from_repository_row(cls, row: dict[str, Any]) -> Self:
        # create/update/set_order rows name the type column differently
        type_uid = row.get("study_data_supplier_type_uid") or row.get(
            "data_supplier_type_uid"
        )
        return cls(
            study_uid=row.get("study_uid"),
            study_data_supplier_uid=row["study_data_supplier_uid"],
            study_data_supplier_order=row.get("study_data_supplier_order"),
            data_supplier_uid=row["data_supplier_uid"],
            study_data_supplier_type_uid=type_uid,
            name=row.get("name"),
            description=row.get("description"),
            order=row.get("order"),
            api_base_url=row.get("api_base_url"),
            ui_base_url=row.get("ui_base_url"),
            blinded=row.get("blinded"),
            start_date=convert_to_datetime(row.get("start_date")),
            end_date=convert_to_datetime(row.get("end_date")),
            author_username=row.get("author_username"),
            change_type=next(
                (
                    label
                    for label in row.get("change_type") or []
                    if "StudyAction" not in label
                ),
                "",
            ),
            study_version=row.get("study_version"),
            study_effective_date=convert_to_datetime(row.get("study_effective_date")),
        )


@dataclass
class StudyDataSupplierSyncPlan:
    to_delete: list[StudyDataSupplierVO] = field(default_factory=list)
    to_create: list[StudyDataSupplierInputVO] = field(default_factory=list)
    to_update: list[tuple[StudyDataSupplierVO, StudyDataSupplierInputVO]] = field(
        default_factory=list
    )


@dataclass
class StudyDataSupplierSelectionAR:
    """Holds the data supplier selections of a study and enforces their rules.

    A (data_supplier_uid, study_data_supplier_type_uid) combination may appear
    only once per study; the same data supplier may appear with different types.
    """

    study_uid: str
    selections: tuple[StudyDataSupplierVO, ...]

    @classmethod
    def from_selections(
        cls, study_uid: str, selections: Iterable[StudyDataSupplierVO]
    ) -> Self:
        return cls(study_uid=study_uid, selections=tuple(selections))

    def next_order(self) -> int:
        return (
            max((s.study_data_supplier_order or 0 for s in self.selections), default=0)
            + 1
        )

    def _ordered(self) -> list[StudyDataSupplierVO]:
        return sorted(self.selections, key=lambda s: s.study_data_supplier_order or 0)

    @staticmethod
    def _changed_positions(
        ordered: list[StudyDataSupplierVO],
    ) -> list[tuple[StudyDataSupplierVO, int]]:
        return [
            (selection, position)
            for position, selection in enumerate(ordered, start=1)
            if selection.study_data_supplier_order != position
        ]

    def plan_after_delete(
        self, study_data_supplier_uid: str
    ) -> list[tuple[StudyDataSupplierVO, int]]:
        """Selections that move up to close the gap left by the deleted one."""
        return self._changed_positions(
            [
                s
                for s in self._ordered()
                if s.study_data_supplier_uid != study_data_supplier_uid
            ]
        )

    def plan_reorder(
        self, study_data_supplier_uid: str, new_order: int
    ) -> list[tuple[StudyDataSupplierVO, int]]:
        moved = self.get(study_data_supplier_uid)
        if moved is None:
            raise NotFoundException("Study Data Supplier", study_data_supplier_uid)
        if new_order == moved.study_data_supplier_order:
            raise BusinessLogicException(msg="Order is the same as the current order.")
        if len(self.selections) == 1:
            raise BusinessLogicException(
                msg="Cannot set order when there is only one Study Data Supplier."
            )
        others = [
            s
            for s in self._ordered()
            if s.study_data_supplier_uid != moved.study_data_supplier_uid
        ]
        others.insert(min(new_order, len(self.selections)) - 1, moved)
        return self._changed_positions(others)

    def get(self, study_data_supplier_uid: str) -> StudyDataSupplierVO | None:
        return next(
            (
                s
                for s in self.selections
                if s.study_data_supplier_uid == study_data_supplier_uid
            ),
            None,
        )

    def resolve_type_uid(
        self, study_data_supplier_uid: str, requested_type_uid: str | None
    ) -> str | None:
        """An omitted type keeps the current one, so every version stays typed."""
        if requested_type_uid is not None:
            return requested_type_uid
        current = self.get(study_data_supplier_uid)
        return current.study_data_supplier_type_uid if current else None

    def ensure_unique(
        self,
        data_supplier_uid: str,
        type_uid: str | None,
        type_name_callback: Callable[[str | None], str],
        exclude_study_data_supplier_uid: str | None = None,
    ) -> None:
        for selection in self.selections:
            if (
                selection.study_data_supplier_uid == exclude_study_data_supplier_uid
                or selection.key != (data_supplier_uid, type_uid)
            ):
                continue
            raise BusinessLogicException(
                msg=f"Data Supplier with Name '{selection.name}' and Type "
                f"'{type_name_callback(type_uid)}' already exists."
            )

    @staticmethod
    def ensure_no_duplicates(inputs: Iterable[StudyDataSupplierInputVO]) -> None:
        seen: set[tuple[str, str | None]] = set()
        for item in inputs:
            if item.key in seen:
                raise BusinessLogicException(
                    msg=f"Duplicate data supplier '{item.data_supplier_uid}' with "
                    f"type '{item.study_data_supplier_type_uid}' in request."
                )
            seen.add(item.key)

    def plan_sync(
        self, desired: list[StudyDataSupplierInputVO]
    ) -> StudyDataSupplierSyncPlan:
        existing_by_key = {s.key: s for s in self.selections}
        desired_keys = {d.key for d in desired}
        plan = StudyDataSupplierSyncPlan(
            to_delete=[s for k, s in existing_by_key.items() if k not in desired_keys]
        )
        for item in desired:
            current = existing_by_key.get(item.key)
            if current is None:
                plan.to_create.append(item)
            elif item.is_provided("blinded") and current.blinded != item.blinded:
                plan.to_update.append((current, item))
        return plan
