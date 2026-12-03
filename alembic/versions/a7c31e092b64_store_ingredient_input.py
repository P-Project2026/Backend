"""보유 식재료에 원본 입력 수량과 단위를 저장합니다."""

from alembic import op
import sqlalchemy as sa


revision = "a7c31e092b64"
down_revision = "37df6cf557a5"
branch_labels = None
depends_on = None


# 기존 수량의 의미가 확실한 기록만 이전하고 기존 unit 컬럼을 제거합니다.
def upgrade() -> None:
    connection = op.get_bind()
    ambiguous = connection.execute(sa.text("""
        SELECT ui.id
        FROM user_ingredients AS ui
        LEFT JOIN ingredients AS i ON i.ingredient_id = ui.ingredient_id
        WHERE i.ingredient_id IS NULL OR ui.unit IS NULL OR ui.unit != i.unit
        LIMIT 1
    """)).first()
    if ambiguous is not None:
        raise RuntimeError(
            f"보유 항목 {ambiguous[0]}의 기존 수량·단위 확인이 필요합니다. "
            "기준 단위와 다른 기록은 원본 수량인지 이미 환산된 수량인지 "
            "확인한 후 별도로 이전해야 합니다."
        )

    with op.batch_alter_table("user_ingredients") as batch:
        batch.add_column(sa.Column("input_quantity", sa.Numeric(10, 2), nullable=True))
        batch.add_column(sa.Column("input_unit", sa.String(20), nullable=True))

    connection.execute(sa.text("""
        UPDATE user_ingredients
        SET input_quantity = quantity, input_unit = unit
    """))

    with op.batch_alter_table("user_ingredients") as batch:
        batch.alter_column("input_quantity", existing_type=sa.Numeric(10, 2), nullable=False)
        batch.alter_column("input_unit", existing_type=sa.String(20), nullable=False)
        batch.drop_column("unit")


# 이전 스키마에서는 수량과 단위가 함께 원본 입력을 나타내도록 복원합니다.
def downgrade() -> None:
    with op.batch_alter_table("user_ingredients") as batch:
        batch.add_column(sa.Column("unit", sa.String(), nullable=True))

    op.get_bind().execute(sa.text("""
        UPDATE user_ingredients SET quantity = input_quantity, unit = input_unit
    """))

    with op.batch_alter_table("user_ingredients") as batch:
        batch.alter_column("unit", existing_type=sa.String(), nullable=False)
        batch.drop_column("input_unit")
        batch.drop_column("input_quantity")
