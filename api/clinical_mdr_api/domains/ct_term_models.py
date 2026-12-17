"""The one place in the domain layer that imports the CT term API models.

Domain modules use these Pydantic models from clinical_mdr_api.models to hold CT term
references. They import them from here instead, so that the dependency on the API
models is a single import with a single entry in the "domains must not import models"
contract's ignore_imports in pyproject.toml, not one per importing module.
"""

from clinical_mdr_api.models.controlled_terminologies.ct_term import (
    SimpleCTTermNameAndAttributes,
    SimpleCTTermNameWithConflictFlag,
    SimpleTermModel,
)

__all__ = [
    "SimpleCTTermNameAndAttributes",
    "SimpleCTTermNameWithConflictFlag",
    "SimpleTermModel",
]
