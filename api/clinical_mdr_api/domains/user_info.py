"""The one place below the service layer that imports UserInfoService.

Domain modules, repositories and API models resolve user names through
UserInfoService, which lives in the service layer. They import it from here instead,
so that the upward dependency is a single import with a single entry in the layers
contract's ignore_imports in pyproject.toml, not one per importing module.
"""

from clinical_mdr_api.services.user_info import UserInfoService

__all__ = ["UserInfoService"]
