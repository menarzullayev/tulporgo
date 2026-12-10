"""Ports of the payments application layer: what the use cases need from the outside.

The use cases do not import the gateways (Click, Payme, Stars, P2P, others). The caller passes the registry
(`gateways=get_provider`) to start_checkout: the dependency points from the outside in.
"""

from collections.abc import Awaitable, Callable
from typing import Any, Protocol

TgCall = Callable[[str, dict[str, Any]], Awaitable[Any]]


class Gateway(Protocol):
    def configured(self) -> bool: ...

    def start(self, payment: Any, *args: Any, **kwargs: Any) -> Awaitable[dict[str, Any]]: ...


class GatewayRegistry(Protocol):
    # Returns the infrastructure gateway (or None). Typed as Any: the use case calls only configured() and start().
    def __call__(self, name: str, settings: Any, tg_call: TgCall | None = None) -> Any: ...
