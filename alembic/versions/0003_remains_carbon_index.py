from alembic import op
from sqlalchemy import text

revision = "0003_remains_carbon_index"
down_revision = "0002_required_media_password"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_remains_published_carbon_id",
        "remains",
        ["carbon_14_pmc", "id"],
        postgresql_where=text("status = 'published'"),
    )


def downgrade():
    op.drop_index("ix_remains_published_carbon_id", table_name="remains")
