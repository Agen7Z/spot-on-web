from alembic import context

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import make_engine
from app.modules.accounts import models as accounts_models  # noqa: F401
from app.modules.checkins import models as checkin_models  # noqa: F401
from app.modules.cycles import models as cycle_models  # noqa: F401
from app.modules.notifications import models as notification_models  # noqa: F401
from app.modules.periods import models as period_models  # noqa: F401
from app.modules.privacy import models as privacy_models  # noqa: F401
from app.modules.recommendations import models as recommendation_models  # noqa: F401

settings = get_settings()

if settings.database_url is None:
    raise RuntimeError("Set SPOT_ON_DATABASE_URL before running migrations.")

if context.is_offline_mode():
    context.configure(
        url=settings.database_url.get_secret_value(),
        target_metadata=Base.metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = make_engine(settings)
    assert engine is not None
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
