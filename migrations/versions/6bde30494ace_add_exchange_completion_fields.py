"""Add exchange completion fields

Revision ID: 6bde30494ace
Revises: e219ad49473e
Create Date: 2026-12-29 00:33:33.262311

"""

from alembic import op
import sqlalchemy as sa


revision = '6bde30494ace'
down_revision = 'e219ad49473e'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('exchange_requests', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'sender_confirmed',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false()
            )
        )

        batch_op.add_column(
            sa.Column(
                'owner_confirmed',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false()
            )
        )

        batch_op.add_column(
            sa.Column(
                'completed_at',
                sa.DateTime(timezone=True),
                nullable=True
            )
        )


def downgrade():
    with op.batch_alter_table('exchange_requests', schema=None) as batch_op:
        batch_op.drop_column('completed_at')
        batch_op.drop_column('owner_confirmed')
        batch_op.drop_column('sender_confirmed')