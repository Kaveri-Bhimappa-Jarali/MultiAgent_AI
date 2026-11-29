"""Create or recover the local SOC administrator in the selected database."""
import getpass
from datetime import datetime, timezone

from app.database import Base, SessionLocal, engine
from app.models.audit import AuditLog
from app.models.user import User
from app.services.auth_service import get_password_hash
from app.services.database_migrations import ensure_schema_migrations


def configure_admin(password, *, recover=False):
    if len(password.strip()) < 14 or len(password.encode()) > 72:
        raise ValueError("Use a passphrase of at least 14 characters and at most 72 UTF-8 bytes.")
    Base.metadata.create_all(engine)
    ensure_schema_migrations(engine)
    with SessionLocal.begin() as db:
        user = db.query(User).filter_by(username="admin").first()
        if user is not None and not recover:
            raise ValueError("The admin account already exists. Use the explicit recovery command.")
        if user is None:
            user = User(username="admin", email="admin@soc-enterprise.local", full_name="SOC Administrator")
            db.add(user)
        user.role = "SOC Admin"
        user.hashed_password = get_password_hash(password)
        user.is_active = True
        user.credential_managed = True
        db.add(AuditLog(actor="local-operator", action="RECOVER_ADMIN" if recover else "INITIALIZE_ADMIN",
                        target_type="USER", target_id="admin", timestamp=datetime.now(timezone.utc)))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recover", action="store_true")
    args = parser.parse_args()
    password = getpass.getpass("New SOC admin passphrase: ")
    if password != getpass.getpass("Confirm passphrase: "):
        parser.error("The passphrases do not match")
    try:
        configure_admin(password, recover=args.recover)
    except ValueError as error:
        parser.error(str(error))
    print("SOC administrator ready. Sign in as admin.")


if __name__ == "__main__":
    main()
