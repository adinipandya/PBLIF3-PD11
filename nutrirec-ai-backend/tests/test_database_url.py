from app.core.config import normalize_database_url


def test_railway_mysql_url_uses_pymysql_driver():
    url = normalize_database_url("mysql://user:placeholder@mysql.internal:3306/nutrirec")

    assert url.drivername == "mysql+pymysql"
    assert url.host == "mysql.internal"
    assert url.database == "nutrirec"


def test_existing_mysql_pymysql_url_is_preserved():
    url = normalize_database_url("mysql+pymysql://user:placeholder@localhost/nutrirec")

    assert url.drivername == "mysql+pymysql"
