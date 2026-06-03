from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.models import Company


def _company_to_dict(c: Company) -> dict:
    return {
        "company_id": c.company_id,
        "company_name": c.company_name,
        "contact_email": c.contact_email,
        "contact_phone": c.contact_phone,
        "status": c.status,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


class CompanyService:

    @classmethod
    def get_companies(cls, db: Session, skip: int = 0, limit: int = 100) -> List[dict]:
        companies = (
            db.query(Company)
            .filter(Company.status != "deleted")
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [_company_to_dict(c) for c in companies]

    @classmethod
    def get_company(cls, db: Session, company_id: str) -> Optional[dict]:
        c = db.query(Company).filter(Company.company_id == company_id, Company.status != "deleted").first()
        return _company_to_dict(c) if c else None

    @classmethod
    def create_company(cls, db: Session, name: str, email: str = None, phone: str = None) -> dict:
        company = Company(company_name=name, contact_email=email, contact_phone=phone)
        db.add(company)
        db.commit()
        db.refresh(company)
        return _company_to_dict(company)

    @classmethod
    def update_company(cls, db: Session, company_id: str, updates: dict) -> Optional[dict]:
        company = db.query(Company).filter(Company.company_id == company_id, Company.status != "deleted").first()
        if not company:
            return None
        allowed = {"company_name", "contact_email", "contact_phone", "status"}
        for key, value in updates.items():
            if key in allowed:
                setattr(company, key, value)
        db.commit()
        db.refresh(company)
        return _company_to_dict(company)

    @classmethod
    def delete_company(cls, db: Session, company_id: str) -> bool:
        company = db.query(Company).filter(Company.company_id == company_id, Company.status != "deleted").first()
        if not company:
            return False
        company.status = "deleted"
        db.commit()
        return True
