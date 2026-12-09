"""Factories for the core tests: plain helpers, imported by name (not from conftest.py)."""

import itertools

from tulporgo_core.infrastructure import drivers, users

_ids = itertools.count(1000)


async def make_user(s, **kw):
    u = await users.get_or_create_user(
        s, next(_ids), username=kw.pop("username", None), first_name="Test"
    )
    for k, v in kw.items():
        setattr(u, k, v)
    await s.flush()
    return u


async def make_driver(s, settings, plate=None, **kw):
    u = await make_user(s, phone="+998901234567")
    d = await drivers.register_driver(
        s,
        u,
        settings,
        car_make="Cobalt",
        car_color="oq",
        car_plate=plate or f"30A{next(_ids) % 1000:03d}BC",
        **kw,
    )
    await s.flush()
    return d
