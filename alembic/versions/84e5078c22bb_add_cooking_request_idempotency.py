"""add cooking request idempotency

Revision ID: 84e5078c22bb
Revises: ef4414e754a7
Create Date: 2026-12-11 22:11:48.707071

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '84e5078c22bb'
down_revision: Union[str, Sequence[str], None] = 'ef4414e754a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# 중복 요청 방지에 필요한 컬럼과 제약조건 추가
def upgrade() -> None:

    # SQLite에서 테이블 구조를 변경하기 위한 batch 처리
    with op.batch_alter_table('cooking_history') as batch_op:

        # 요리 완료 작업의 고유 요청 ID 추가
        batch_op.add_column(
            sa.Column(
                'request_id',
                sa.String(length=36),
                nullable=True
            )
        )

        # 요청 내용 검증용 해시값 추가
        batch_op.add_column(
            sa.Column(
                'request_hash',
                sa.String(length=64),
                nullable=True
            )
        )

        # 최초 성공 응답을 저장할 JSON 컬럼 추가
        batch_op.add_column(
            sa.Column(
                'response_data',
                sa.JSON(),
                nullable=True
            )
        )

        # 동일 사용자의 요청 ID 중복 저장 방지
        batch_op.create_unique_constraint(
            'uq_cooking_history_user_request',
            ['user_id', 'request_id']
        )


# 중복 요청 방지 기능 추가 이전의 DB 구조로 복원
def downgrade() -> None:

    with op.batch_alter_table('cooking_history') as batch_op:

        # 복합 UNIQUE 제약조건 제거
        batch_op.drop_constraint(
            'uq_cooking_history_user_request',
            type_='unique'
        )

        # 추가했던 컬럼 제거
        batch_op.drop_column('response_data')
        batch_op.drop_column('request_hash')
        batch_op.drop_column('request_id')