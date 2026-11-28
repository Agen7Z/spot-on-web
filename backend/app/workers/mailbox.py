"""Read a synthetic mailbox from a trusted local shell."""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import make_engine
from app.modules.accounts.models import Mail, User


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    args = parser.parse_args()
    settings = get_settings()
    if settings.environment == "production":
        parser.error("The fake mailbox is available only in local mode.")
    engine = make_engine(settings)
    if engine is None:
        parser.error("Configure the local PostgreSQL database.")
    try:
        with Session(engine) as db:
            messages = db.scalars(
                select(Mail)
                .join(User, User.id == Mail.user_id)
                .where(
                    User.email == args.email.casefold(),
                )
                .order_by(Mail.created_at.desc())
                .limit(20)
            )
            for item in messages:
                print(f"{item.subject}\n{item.body}\n")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
