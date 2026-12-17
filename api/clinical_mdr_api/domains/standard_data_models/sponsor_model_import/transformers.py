from collections.abc import Callable, Mapping
from typing import Any

from clinical_mdr_api.domains.standard_data_models.sponsor_model_import.parsers import (
    parse_dataset_class_name,
    parse_variable_class_name,
)

# A transformer receives the raw cell value and the whole row as a header -> cell
# mapping, so it can combine columns (e.g. the dataset class needs the Table).
Transformer = Callable[[str, Mapping[str, str]], Any]

_REGISTRY: dict[str, Transformer] = {}


def register_transformer(
    name: str, func: Transformer, *, overwrite: bool = False
) -> None:
    if name in _REGISTRY and not overwrite:
        raise ValueError(f"Transformer '{name}' is already registered.")
    _REGISTRY[name] = func


def is_registered(name: str) -> bool:
    return name in _REGISTRY


def get_transformer(name: str) -> Transformer:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(
            f"Transformer '{name}' is not registered. "
            f"Known transformers: {sorted(_REGISTRY)}"
        ) from None


def _dataset_class_with_table(value: str, row: Mapping[str, str]) -> str:
    return parse_dataset_class_name(value, row.get("Table", None))


def _dataset_class(value: str, row: Mapping[str, str]) -> str:
    return parse_dataset_class_name(class_name=value)


def _variable_class(value: str, row: Mapping[str, str]) -> str:
    return parse_variable_class_name(value)


register_transformer("dataset_class_with_table", _dataset_class_with_table)
register_transformer("dataset_class", _dataset_class)
register_transformer("variable_class", _variable_class)
