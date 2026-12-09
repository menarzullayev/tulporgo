"""Root conftest: the test plugins are declared here, not in addopts.

pytest-cov starts before a conftest is loaded, but an `-p` plugin given in addopts is imported even earlier. Declaring
the plugins in the root conftest lets coverage measure their import-time lines too.
pytest_plugins is honoured only in the root conftest, so do not add it to nested conftest files.
"""

pytest_plugins = ["db_fixtures", "db_project", "bot_harness"]
