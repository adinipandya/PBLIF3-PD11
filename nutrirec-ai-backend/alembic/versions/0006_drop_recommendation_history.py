"""Drop anonymous recommendation history table.

Revision ID: 0006
Revises: 0005
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "riwayat_rekomendasi" in inspector.get_table_names():
        indexes = {index["name"] for index in inspector.get_indexes("riwayat_rekomendasi")}
        if "ix_riwayat_session_dibuat" in indexes:
            op.drop_index("ix_riwayat_session_dibuat", table_name="riwayat_rekomendasi")
        op.drop_table("riwayat_rekomendasi")


def downgrade() -> None:
    op.create_table(
        "riwayat_rekomendasi",
        sa.Column("id_riwayat", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("session_id", sa.String(length=36), nullable=False),
        sa.Column("permintaan", sa.JSON(), nullable=False),
        sa.Column("hasil", sa.JSON(), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_riwayat_session_dibuat",
        "riwayat_rekomendasi",
        ["session_id", "dibuat_pada"],
    )
