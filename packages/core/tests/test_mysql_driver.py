"""MySQL driver (decision 0008.43): SQLAlchemy resolves the asyncmy dialect for mysql+asyncmy URLs."""

from sqlalchemy.ext.asyncio import create_async_engine


def test_mysql_url_resolves_to_asyncmy_driver():
    engine = create_async_engine("mysql+asyncmy://u:p@127.0.0.1:3306/db")
    assert engine.dialect.driver == "asyncmy"
