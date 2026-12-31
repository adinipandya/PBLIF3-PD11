"""Persist academic online-source audit independently from allergen verification."""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("kandungan_alergen", sa.Column("status_sumber", sa.String(30), nullable=True))
    op.add_column("kandungan_alergen", sa.Column("sumber_katalog", sa.String(100), nullable=True))
    op.add_column("kandungan_alergen", sa.Column("url_sumber_katalog", sa.Text(), nullable=True))
    op.add_column("kandungan_alergen", sa.Column("tanggal_telaah_sumber", sa.Date(), nullable=True))
    op.add_column("kandungan_alergen", sa.Column("catatan_sumber", sa.Text(), nullable=True))
    with op.batch_alter_table("kandungan_alergen") as batch:
        batch.create_check_constraint(
            "ck_kandungan_status_sumber_valid",
            "status_sumber IS NULL OR status_sumber IN ('Tag eksplisit', 'Nama atau uraian', 'Belum pasti')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    count = bind.execute(sa.text("SELECT COUNT(*) FROM kandungan_alergen WHERE status_sumber IS NOT NULL OR sumber_katalog IS NOT NULL OR url_sumber_katalog IS NOT NULL OR tanggal_telaah_sumber IS NOT NULL OR catatan_sumber IS NOT NULL")).scalar_one()
    if count:
        raise RuntimeError("Downgrade ditolak: source-audit metadata harus diekspor sebelum dihapus.")
    with op.batch_alter_table("kandungan_alergen") as batch:
        batch.drop_constraint("ck_kandungan_status_sumber_valid", type_="check")
        for column in ("catatan_sumber", "tanggal_telaah_sumber", "url_sumber_katalog", "sumber_katalog", "status_sumber"):
            batch.drop_column(column)
