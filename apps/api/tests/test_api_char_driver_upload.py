"""Characterization of the driver document upload limits: an unknown file type and an oversized request are refused.

Uses the fake uploader and the temporary database of api_fixtures; no Telegram, no real files.
"""

from test_api_driver import JPEG, PNG, files, register

pytest_plugins = ["api_fixtures"]

GIF = b"GIF89a" + b"\x00" * 64  # a type the upload does not accept


def test_an_unknown_file_type_is_refused_and_nothing_is_stored(env, H):
    register(env, H)
    res = env.client.post(
        "/api/driver/documents", headers=H(7), files=files(license=GIF, techpass=PNG)
    )
    assert 400 <= res.status_code < 500
    assert env.uploader.calls == []  # nothing is sent to Telegram for a refused file


def test_an_oversized_request_is_refused_before_the_upload(env, H):
    register(env, H)
    res = env.client.post(
        "/api/driver/documents",
        headers={**H(7), "content-length": str(64 * 1024 * 1024)},
        files=files(license=JPEG, techpass=PNG),
    )
    assert res.status_code == 413
    assert env.uploader.calls == []
