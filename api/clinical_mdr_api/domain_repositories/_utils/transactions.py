import functools
import inspect
from collections.abc import Callable
from typing import Any, TypeVar

from neomodel.sync_.database import Database
from neomodel.sync_.transaction import TransactionProxy

_Func = TypeVar("_Func", bound=Callable[..., Any])


def ensure_transaction(db: Database) -> Callable[[_Func], _Func]:
    """decorator to manage transaction `with TransactionProxy(db)` only if not already in db a transaction"""

    def decorate(func: _Func) -> _Func:
        if inspect.iscoroutinefunction(func):
            raise TypeError(
                f"@ensure_transaction cannot be used with async function '{func.__name__}'"
            )

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if db._active_transaction is None:
                # No active transaction, wrap call into TransactionProxy to start and manage a transaction
                with TransactionProxy(db):
                    return func(*args, **kwargs)

            else:
                # Active transaction detected, just call func without managing a transaction
                return func(*args, **kwargs)

        return wrapper

    return decorate
