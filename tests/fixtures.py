from app.auth import hash_password
from app.models import User


def create_test_user(db):
    user = User(
        username="pytest_user",
        email="pytest@example.com",
        hashed_password=hash_password("Password123"),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user