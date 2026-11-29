"""Remove OEM, categories and manufacturers.

Revision ID: 3b7c9d2e4a10
Revises: afeb49266177
"""
from alembic import op
import sqlalchemy as sa

revision = "3b7c9d2e4a10"
down_revision = "afeb49266177"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Drop indexes before removing their columns.
    op.drop_index("ix_parts_oem_number", table_name="parts")
    op.drop_index("ix_parts_category_id", table_name="parts")
    op.drop_index("ix_parts_manufacturer_id", table_name="parts")

    # Rebuild `parts` to remove its foreign-key columns safely. The online
    # migration environment temporarily disables FK enforcement for this DDL.
    with op.batch_alter_table("parts", recreate="always") as batch_op:
        batch_op.drop_column("oem_number")
        batch_op.drop_column("category_id")
        batch_op.drop_column("manufacturer_id")

    op.drop_table("manufacturers")
    op.drop_table("categories")


def downgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
    )
    op.create_table(
        "manufacturers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
    )
    with op.batch_alter_table("parts", recreate="always") as batch_op:
        batch_op.add_column(sa.Column("oem_number", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("category_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("manufacturer_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_parts_category_id_categories", "categories", ["category_id"], ["id"], ondelete="RESTRICT")
        batch_op.create_foreign_key("fk_parts_manufacturer_id_manufacturers", "manufacturers", ["manufacturer_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_parts_oem_number", "parts", ["oem_number"])
    op.create_index("ix_parts_category_id", "parts", ["category_id"])
    op.create_index("ix_parts_manufacturer_id", "parts", ["manufacturer_id"])
