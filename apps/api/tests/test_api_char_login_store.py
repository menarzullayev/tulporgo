"""Characterization of the pending-login store: it is bounded, and a state can be used only once.

Pure in-memory checks with a fake clock: no network, no Telegram, no secrets.
"""

from tulporgo_api.presentation import auth_telegram as at


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


def _attempt(clock: Clock, *, ttl: float = 600.0) -> at.LoginAttempt:
    return at.LoginAttempt(verifier="v", nonce="n", return_to="/", expires=clock.now + ttl)


def test_a_state_can_be_used_only_once():
    clock = Clock()
    store = at.InMemoryLoginStore(clock=clock)
    store.put("state-1", _attempt(clock))
    assert store.pop("state-1") is not None
    assert store.pop("state-1") is None  # a replayed state finds nothing


def test_an_expired_state_is_refused():
    clock = Clock()
    store = at.InMemoryLoginStore(clock=clock)
    store.put("state-1", _attempt(clock, ttl=10.0))
    clock.now += 11.0
    assert store.pop("state-1") is None


def test_the_store_never_grows_past_its_limit(monkeypatch):
    monkeypatch.setattr(at, "MAX_PENDING", 3)
    clock = Clock()
    store = at.InMemoryLoginStore(clock=clock)
    for index in range(3):
        store.put(f"state-{index}", _attempt(clock))
    store.put("state-3", _attempt(clock))  # still full and nothing expired: the oldest is dropped
    assert len(store._items) == 3
    assert store.pop("state-0") is None
    assert store.pop("state-3") is not None


def test_expired_entries_are_cleared_before_the_oldest_is_dropped(monkeypatch):
    monkeypatch.setattr(at, "MAX_PENDING", 3)
    clock = Clock()
    store = at.InMemoryLoginStore(clock=clock)
    store.put("old-1", _attempt(clock, ttl=5.0))
    store.put("old-2", _attempt(clock, ttl=5.0))
    store.put("live", _attempt(clock, ttl=600.0))
    clock.now += 10.0
    store.put("new", _attempt(clock))  # the two expired entries go, the live one stays
    assert set(store._items) == {"live", "new"}
