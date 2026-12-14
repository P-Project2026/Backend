from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

import os

from alembic import context

from app.database import Base

from app.service.models.users import User # 사용자 모델
from app.service.models.ingredient import UserIngredient # 냉장고 모델
from app.service.models.tokens import AuthToken # 토큰 모델
from app.service.models.ingredients import Ingredient # 표준 식재료 모델
from app.service.models.recipes import Recipe # 레시피 모델
from app.service.models.recipe_ingredients import RecipeIngredient # 레시피 별 필요 식재료 모델
from app.service.models.cooking_history import CookingHistory # 요리 완료 및 절약 기록 모델
from app.service.models.submitted_recipes import SubmittedRecipe # 사용자 등록 레시피 모델

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

#배포용
database_url = os.getenv("DATABASE_URL")

if database_url:
    config.set_main_option("sqlalchemy.url", database_url)

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
