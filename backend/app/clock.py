from collections.abc import Callable
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

type Clock = Callable[[Session], datetime]


def database_now(session: Session) -> datetime:
    return session.execute(select(func.clock_timestamp())).scalar_one()
