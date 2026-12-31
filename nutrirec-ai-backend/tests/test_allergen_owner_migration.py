import importlib.util
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


def test_owner_status_migration_preserves_existing_rows(tmp_path):
    db = tmp_path / "migration.db"
    config = Config(str(Path(__file__).parents[1] / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db}")
    engine = create_engine(f"sqlite:///{db}")
    connection = engine.connect()
    config.attributes["connection"] = connection
    command.upgrade(config, "0006")
    with connection.begin():
        connection.execute(text("INSERT INTO makanan (id_makanan,nama_makanan,deskripsi_porsi,sumber_data,versi_dataset) VALUES (1,'Menu','Porsi','Sumber','v1')"))
        assert connection.execute(text("SELECT COUNT(*) FROM alergen WHERE id_alergen=1")).scalar_one() == 1
        connection.execute(text("INSERT INTO kandungan_alergen (id_makanan,id_alergen,status_verifikasi) VALUES (1,1,'Belum diverifikasi')"))
    command.upgrade(config, "head")
    with engine.begin() as conn:
        conn.execute(text("UPDATE kandungan_alergen SET status_verifikasi='Diperiksa pengelola' WHERE id_makanan=1 AND id_alergen=1"))
        assert conn.execute(text("SELECT status_verifikasi FROM kandungan_alergen")).scalar_one() == "Diperiksa pengelola"
        assert not conn.execute(text("PRAGMA foreign_key_check")).all()
    config.attributes["connection"].close()
    engine.dispose()
