"""python -m app.make_admin person@example.com"""

import sys

from sqlalchemy.orm import Session

from app.core.db import get_engine
from app.modules.accounts.repository import user_by_email

with Session(get_engine()) as db:
    user = user_by_email(db, sys.argv[1].lower())
    if user is None:
        sys.exit("No account with that email.")
    user.is_admin = True
    db.commit()
    print("Done.")
