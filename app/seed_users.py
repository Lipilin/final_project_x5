from argon2 import PasswordHasher
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert

from app.database import get_database_url
from app.models.user import User


if __name__ == "__main__":
    print("Создаём тестовых пользователей.")
    hasher = PasswordHasher()
    rows = [
        {"username": name, "role": role, "password_hash": hasher.hash(password)}
        for name, password, role in (
            ("alice", "alice-secret", "employee"),
            ("bob", "bob-secret", "employee"),
            ("admin", "admin-secret", "admin"),
        )
    ]
    with create_engine(get_database_url(), hide_parameters=True).begin() as connection:
        connection.execute(insert(User).on_conflict_do_nothing(index_elements=["username"]), rows)
    print("Сид завершён.")
