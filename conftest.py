"""Root conftest: the test plugins are declared here, not in addopts.

An `-p` plugin given in addopts is imported before pytest-cov starts measuring, so its import-time
lines were never counted. Declaring the plugins here lets coverage measure them too.
pytest_plugins is honoured only in the root conftest, so do not add it to nested conftest files.
"""

pytest_plugins = ["db_fixtures", "db_project", "bot_harness"]
