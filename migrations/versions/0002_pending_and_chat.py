"""estado pendente no perfil e histórico de conversa (substitui o checkpoint do LangGraph)

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("learners", sa.Column("pending", sa.JSON(), nullable=True))
    op.create_table(
        "chat_messages",
        sa.Column("message_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(length=32), nullable=False),
        sa.Column("language", sa.String(length=2), nullable=False),
        sa.Column("role", sa.String(length=10), nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"]),
        sa.PrimaryKeyConstraint("message_id"),
    )
    op.create_index(
        "ix_chat_messages_user_language", "chat_messages", ["user_id", "language"], unique=False
    )
    # As tabelas do checkpointer (checkpoints, checkpoint_*) ficam: apague à mão se quiser.


def downgrade() -> None:
    op.drop_index("ix_chat_messages_user_language", table_name="chat_messages")
    op.drop_table("chat_messages")
    op.drop_column("learners", "pending")
