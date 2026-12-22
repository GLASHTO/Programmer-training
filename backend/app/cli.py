"""Служебные команды: python -m app.cli --help"""

import argparse
import getpass
import sys

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import Task, User
from app.seed_tasks import TASKS


def _find_user(db, username: str) -> User:
    user = db.query(User).filter(User.username == username).first()
    if not user:
        sys.exit(f"Пользователь {username} не найден")
    return user


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="добавить стартовый набор задач (существующие не трогает)")
    for name, text in (
        ("make-admin", "выдать права администратора"),
        ("reset-password", "задать пользователю новый пароль"),
    ):
        commands.add_parser(name, help=text).add_argument("username")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if args.command == "seed":
            existing = {title for (title,) in db.query(Task.title)}
            new = [Task(**task) for task in TASKS if task["title"] not in existing]
            db.add_all(new)
            print(f"Добавлено задач: {len(new)}")
        elif args.command == "make-admin":
            _find_user(db, args.username).is_admin = True
            print(f"{args.username} теперь администратор")
        else:
            user = _find_user(db, args.username)
            password = getpass.getpass("Новый пароль: ")
            if len(password) < 6:
                sys.exit("Пароль должен быть не короче 6 символов")
            user.password = hash_password(password)
            print("Пароль изменён")
        db.commit()


if __name__ == "__main__":
    main()
