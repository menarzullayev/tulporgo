"""Ports of the payments application layer: what the use cases need from the outside.

The use cases do not import the gateways (Click, Payme, Stars, P2P, others). The composition registers the factory
once, when the presentation modules load (`register_gateways(get_provider)`), so the dependency points from the
outside in: application -> port, infrastructure -> application, presentation -> both.
"""

from collections.abc import Awaitable, Callable
from typing import Any, Protocol

TgCall = Callable[[str, dict[str, Any]], Awaitable[Any]]


class Gateway(Protocol):
    def configured(self) -> bool: ...

    def start(self, payment: Any, *args: Any, **kwargs: Any) -> Awaitable[dict[str, Any]]: ...


GatewayFactory = Callable[..., Gateway | None]

_factory: GatewayFactory | None = None


def register_gateways(factory: GatewayFactory) -> None:
    global _factory
    _factory = factory


def gateway_factory() -> GatewayFactory:
    if _factory is None:
        raise RuntimeError(
            "payment gateways are not registered: import tulporgo_payments.presentation first"
        )
    return _factory
