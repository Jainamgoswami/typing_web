"""Enable typing sound by default

Revision ID: a1b2c3d4e5f6
Revises: 75d5194df393
Create Date: 2026-12-26 12:00:00.000000

"""
from alembic import op


# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = '75d5194df393'
branch_labels = None
depends_on = None


def upgrade():
    # Existing accounts were created before the typing sound existed;
    # enable it for them while letting them turn it off in Settings.
    op.execute("UPDATE user_settings SET keyboard_sounds = true")


def downgrade():
    op.execute("UPDATE user_settings SET keyboard_sounds = false")
