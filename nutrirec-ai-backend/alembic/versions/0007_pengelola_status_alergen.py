"""Add explicit owner-review statuses; preserve evidence-backed approvals."""

from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name
    allowed = (
        "status_verifikasi IN ('Belum diverifikasi', 'Diperiksa pengelola', "
        "'Terverifikasi', 'Perlu pemeriksaan lanjutan')"
    )
    if dialect == "sqlite":
        with op.batch_alter_table("kandungan_alergen") as batch:
            batch.drop_constraint("ck_kandungan_status_valid", type_="check")
            batch.create_check_constraint("ck_kandungan_status_valid", allowed)
    elif dialect in {"mysql", "postgresql"}:
        op.drop_constraint("ck_kandungan_status_valid", "kandungan_alergen", type_="check")
        op.create_check_constraint("ck_kandungan_status_valid", "kandungan_alergen", allowed)
    else:
        raise RuntimeError(f"Dialect migrasi tidak didukung: {dialect}")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.execute(sa.text(
        "SELECT COUNT(*) FROM kandungan_alergen WHERE status_verifikasi "
        "IN ('Belum diperiksa', 'Diperiksa pengelola', 'Perlu pemeriksaan lanjutan')"
    )).scalar_one():
        raise RuntimeError("Downgrade diblokir: status pengelola perlu ekspor/rekonsiliasi eksplisit.")
    with op.batch_alter_table("kandungan_alergen") as batch:
        batch.drop_constraint("ck_kandungan_status_valid", type_="check")
        batch.create_check_constraint(
            "ck_kandungan_status_valid",
            "status_verifikasi IN ('Belum diverifikasi', 'Terverifikasi')",
        )
