"""drop article body fields, rss-only summary search

Revision ID: 5a371c2d8801
Revises: f442e9e4423e
Create Date: 2026-06-24 21:02:03.322407

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '5a371c2d8801'
down_revision: Union[str, None] = 'f442e9e4423e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # search_vector (generated, STORED) currently reads from body_text — must drop it
    # (and its index) before body_text can be dropped, then recreate against summary.
    op.drop_index('ix_articles_search_vector', table_name='articles', postgresql_using='gin')
    op.drop_column('articles', 'search_vector')

    op.alter_column('articles', 'author',
               existing_type=sa.VARCHAR(length=200),
               type_=sa.Text(),
               existing_nullable=True)
    op.alter_column('articles', 'category',
               existing_type=sa.VARCHAR(length=60),
               type_=sa.String(length=255),
               existing_nullable=True)
    op.drop_column('articles', 'body_text')
    op.drop_column('articles', 'body_html')

    op.add_column(
        'articles',
        sa.Column(
            'search_vector',
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('romanian', coalesce(title, '') || ' ' || coalesce(summary, ''))", persisted=True),
            nullable=False,
        ),
    )
    op.create_index('ix_articles_search_vector', 'articles', ['search_vector'], unique=False, postgresql_using='gin')
    # ### end Alembic commands ###


def downgrade() -> None:
    op.drop_index('ix_articles_search_vector', table_name='articles', postgresql_using='gin')
    op.drop_column('articles', 'search_vector')

    op.add_column('articles', sa.Column('body_html', sa.TEXT(), autoincrement=False, nullable=True))
    op.add_column('articles', sa.Column('body_text', sa.TEXT(), autoincrement=False, nullable=False))
    op.alter_column('articles', 'category',
               existing_type=sa.String(length=255),
               type_=sa.VARCHAR(length=60),
               existing_nullable=True)
    op.alter_column('articles', 'author',
               existing_type=sa.Text(),
               type_=sa.VARCHAR(length=200),
               existing_nullable=True)

    op.add_column(
        'articles',
        sa.Column(
            'search_vector',
            postgresql.TSVECTOR(),
            sa.Computed("to_tsvector('romanian', coalesce(title, '') || ' ' || coalesce(body_text, ''))", persisted=True),
            nullable=False,
        ),
    )
    op.create_index('ix_articles_search_vector', 'articles', ['search_vector'], unique=False, postgresql_using='gin')
    # ### end Alembic commands ###
