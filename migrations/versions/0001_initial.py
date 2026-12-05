"""initial schema: users, scans, blocklist, group_settings"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("telegram_id", sa.BigInteger(), primary_key=True),
        sa.Column("language", sa.String(2), nullable=False, server_default="en"),
        sa.Column("check_links", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("check_files", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("alerts", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "scans",
        sa.Column("id", sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False),
        sa.Column("kind", sa.String(5), nullable=False),
        sa.Column("subject", sa.String(2048), nullable=False),
        sa.Column("verdict", sa.String(10), nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("chat_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["telegram_id"], ["users.telegram_id"], ondelete="CASCADE"
        ),
    )
    op.create_index("ix_scans_user_created", "scans", ["telegram_id", "created_at"])
    op.create_index("ix_scans_subject", "scans", ["subject"])

    op.create_table(
        "blocklist",
        sa.Column("id", sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column("pattern", sa.String(2048), nullable=False),
        sa.Column("match_type", sa.String(10), nullable=False),
        sa.Column("reason", sa.String(255), nullable=False, server_default=""),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("pattern", name="uq_blocklist_pattern"),
    )
    op.create_index("ix_blocklist_pattern", "blocklist", ["pattern"])

    op.create_table(
        "group_settings",
        sa.Column("chat_id", sa.BigInteger(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("allow_delete", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "allow_restrict", sa.Boolean(), nullable=False, server_default="false"
        ),
        sa.Column("language", sa.String(2), nullable=False, server_default="en"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_table("group_settings")
    op.drop_table("blocklist")
    op.drop_index("ix_scans_subject", table_name="scans")
    op.drop_index("ix_scans_user_created", table_name="scans")
    op.drop_table("scans")
    op.drop_table("users")
