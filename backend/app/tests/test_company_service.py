from sqlalchemy.orm import Session

from app.services.company_service import CompanyService
from app.models.models import Company


class TestGetCompanies:
    """CompanyService.get_companies / get_company"""

    def test_get_companies_list(self, test_db: Session):
        for i in range(3):
            CompanyService.create_company(test_db, f"Company {i}")

        companies = CompanyService.get_companies(test_db)

        assert len(companies) == 3
        assert {"company_id", "company_name", "status"} <= companies[0].keys()

    def test_get_companies_empty(self, test_db: Session):
        companies = CompanyService.get_companies(test_db)
        assert companies == []

    def test_get_companies_pagination(self, test_db: Session):
        for i in range(5):
            CompanyService.create_company(test_db, f"Company {i}")

        page = CompanyService.get_companies(test_db, skip=2, limit=2)

        assert len(page) == 2

    def test_get_company_found(self, test_db: Session):
        created = CompanyService.create_company(test_db, "Acme Corp", email="contact@acme.com")

        company = CompanyService.get_company(test_db, created["company_id"])

        assert company is not None
        assert company["company_name"] == "Acme Corp"
        assert company["contact_email"] == "contact@acme.com"

    def test_get_company_not_found(self, test_db: Session):
        company = CompanyService.get_company(test_db, "nonexistent-id")
        assert company is None


class TestCreateCompany:
    """CompanyService.create_company"""

    def test_create_company_success(self, test_db: Session):
        result = CompanyService.create_company(test_db, "Acme Corp", email="contact@acme.com", phone="555-1234")

        assert result["company_name"] == "Acme Corp"
        assert result["contact_email"] == "contact@acme.com"
        assert result["contact_phone"] == "555-1234"
        db_company = test_db.query(Company).filter(Company.company_id == result["company_id"]).first()
        assert db_company is not None

    def test_create_company_duplicate_name(self, test_db: Session):
        """No uniqueness constraint exists on company_name (in the model or the service) —
        creating a second company with the same name succeeds rather than erroring."""
        first = CompanyService.create_company(test_db, "Acme Corp")
        second = CompanyService.create_company(test_db, "Acme Corp")

        assert first["company_id"] != second["company_id"]
        assert test_db.query(Company).filter(Company.company_name == "Acme Corp").count() == 2


class TestUpdateCompany:
    """CompanyService.update_company"""

    def test_update_company_success(self, test_db: Session):
        created = CompanyService.create_company(test_db, "Old Name")

        updated = CompanyService.update_company(
            test_db, created["company_id"], {"company_name": "New Name", "contact_email": "new@acme.com"}
        )

        assert updated["company_name"] == "New Name"
        assert updated["contact_email"] == "new@acme.com"

    def test_update_company_ignores_disallowed_keys(self, test_db: Session):
        """Keys outside the allow-list (e.g. company_id) are silently skipped
        rather than being written onto the model."""
        created = CompanyService.create_company(test_db, "Guarded Name")

        updated = CompanyService.update_company(
            test_db, created["company_id"],
            {"company_name": "Allowed Update", "company_id": "hacked-id", "created_at": "2000-01-01"},
        )

        assert updated["company_name"] == "Allowed Update"
        assert updated["company_id"] == created["company_id"]

    def test_update_company_not_found(self, test_db: Session):
        result = CompanyService.update_company(test_db, "nonexistent-id", {"company_name": "New Name"})
        assert result is None


class TestDeleteCompany:
    """CompanyService.delete_company"""

    def test_delete_company_success(self, test_db: Session):
        created = CompanyService.create_company(test_db, "To Delete")

        success = CompanyService.delete_company(test_db, created["company_id"])

        assert success is True
        db_company = test_db.query(Company).filter(Company.company_id == created["company_id"]).first()
        assert db_company.status == "deleted"
        assert CompanyService.get_company(test_db, created["company_id"]) is None

    def test_delete_company_not_found(self, test_db: Session):
        success = CompanyService.delete_company(test_db, "nonexistent-id")
        assert success is False
