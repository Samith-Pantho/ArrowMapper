import pytest
from sqlalchemy.orm import Session

from app.services.user_service import UserService
from app.models.models import Company, User


def _make_company(db: Session, name: str) -> Company:
    company = Company(company_name=name, status="active")
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _make_user(db: Session, company: Company, email: str, full_name: str, role: str = "user") -> User:
    user = User(
        company_id=company.company_id, email=email, full_name=full_name,
        password_hash="hashed", role=role, status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


class TestGetUsers:
    """UserService.get_users"""

    def test_get_users_list(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        _make_user(test_db, company, "a@example.com", "Alice")
        _make_user(test_db, company, "b@example.com", "Bob")

        users, total = UserService.get_users(test_db)

        assert total == 2
        assert len(users) == 2
        assert "password_hash" not in users[0]

    def test_get_users_filtered_by_company(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        _make_user(test_db, company_a, "a@example.com", "Alice")
        _make_user(test_db, company_b, "b@example.com", "Bob")

        users, total = UserService.get_users(test_db, company_id=company_a.company_id)

        assert total == 1
        assert users[0]["email"] == "a@example.com"

    def test_get_users_pagination(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        for i in range(5):
            _make_user(test_db, company, f"user{i}@example.com", f"User{i}")

        users, total = UserService.get_users(test_db, skip=2, limit=2)

        assert total == 5
        assert len(users) == 2

    def test_get_users_empty(self, test_db: Session):
        users, total = UserService.get_users(test_db)

        assert users == []
        assert total == 0

    def test_get_users_search_by_name(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        _make_user(test_db, company, "a@example.com", "Alice")
        _make_user(test_db, company, "b@example.com", "Bob")

        users, total = UserService.get_users(test_db, search="alic")

        assert total == 1
        assert users[0]["full_name"] == "Alice"

    def test_get_users_search_by_email(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        _make_user(test_db, company, "alice@example.com", "Alice")
        _make_user(test_db, company, "bob@example.com", "Bob")

        users, total = UserService.get_users(test_db, search="bob@")

        assert total == 1
        assert users[0]["email"] == "bob@example.com"

    def test_get_users_search_blank_string_ignored(self, test_db: Session):
        """A search string that's only whitespace is treated as no filter."""
        company = _make_company(test_db, "Company A")
        _make_user(test_db, company, "a@example.com", "Alice")
        _make_user(test_db, company, "b@example.com", "Bob")

        users, total = UserService.get_users(test_db, search="   ")

        assert total == 2


class TestUpdateRole:
    """UserService.update_role"""

    def test_update_role_success(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company, "a@example.com", "Alice", role="user")

        result = UserService.update_role(test_db, user.user_id, "admin")

        assert result is not None
        assert result["role"] == "admin"
        test_db.refresh(user)
        assert user.role == "admin"

    def test_update_role_invalid_user(self, test_db: Session):
        result = UserService.update_role(test_db, "nonexistent-id", "admin")
        assert result is None

    def test_update_role_invalid_role(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company, "a@example.com", "Alice", role="user")

        with pytest.raises(ValueError, match="Role must be one of"):
            UserService.update_role(test_db, user.user_id, "superadmin")
