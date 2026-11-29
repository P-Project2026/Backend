"""보유 식재료 구조 변경

Revision ID: 731ab63f0330
Revises: ffdb35a96d02
Create Date: 2026-11-29 19:59:25.184149

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '731ab63f0330'
down_revision: Union[str, Sequence[str], None] = 'ffdb35a96d02'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('user_ingredients')}
    indexes = {index['name'] for index in inspector.get_indexes('user_ingredients')}

    # 이전 실행이 컬럼/인덱스 추가 후 실패한 DB도 다시 적용할 수 있게 처리합니다.
    with op.batch_alter_table('user_ingredients') as batch_op:
        if 'ingredient_id' not in columns:
            # 기존 행이 있다면 아래 데이터 검증에서 중단합니다.
            batch_op.add_column(sa.Column('ingredient_id', sa.Integer(), nullable=True))

    # 이름으로 ID를 임의 매칭하거나 기존 데이터를 삭제하지 않습니다.
    invalid_count = op.get_bind().execute(sa.text('''
        SELECT COUNT(*) FROM user_ingredients AS ui
        LEFT JOIN ingredients AS i ON ui.ingredient_id = i.ingredient_id
        WHERE ui.ingredient_id IS NULL OR i.ingredient_id IS NULL
    ''')).scalar_one()
    if invalid_count:
        raise RuntimeError(
            'user_ingredients의 ingredient_id를 공통 식재료의 유효한 ID로 '
            '먼저 채운 뒤 마이그레이션을 다시 실행하세요.'
        )

    # SQLite는 외래키 추가와 컬럼 삭제를 테이블 재생성 방식으로 처리합니다.
    with op.batch_alter_table('user_ingredients') as batch_op:
        batch_op.alter_column('ingredient_id', existing_type=sa.Integer(), nullable=False)
        if 'ix_user_ingredients_ingredient_id' not in indexes:
            batch_op.create_index('ix_user_ingredients_ingredient_id', ['ingredient_id'])
        batch_op.create_foreign_key(
            'fk_user_ingredients_ingredient_id_ingredients',
            'ingredients', ['ingredient_id'], ['ingredient_id'],
        )
        if 'unit' in columns:
            batch_op.drop_column('unit')
        if 'name' in columns:
            batch_op.drop_column('name')


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('user_ingredients') as batch_op:
        batch_op.add_column(sa.Column('name', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('unit', sa.String(20), nullable=True))

    # 원래 값은 복원할 수 없으므로 공통 식재료의 현재 이름과 단위로 채웁니다.
    op.execute(sa.text('''
        UPDATE user_ingredients
        SET name = (SELECT name FROM ingredients
                    WHERE ingredients.ingredient_id = user_ingredients.ingredient_id),
            unit = (SELECT unit FROM ingredients
                    WHERE ingredients.ingredient_id = user_ingredients.ingredient_id)
    '''))
    with op.batch_alter_table('user_ingredients') as batch_op:
        batch_op.alter_column('name', existing_type=sa.String(100), nullable=False)
        batch_op.alter_column('unit', existing_type=sa.String(20), nullable=False)
        batch_op.drop_constraint(
            'fk_user_ingredients_ingredient_id_ingredients', type_='foreignkey'
        )
        batch_op.drop_index('ix_user_ingredients_ingredient_id')
        batch_op.drop_column('ingredient_id')
