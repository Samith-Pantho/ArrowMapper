from sqlalchemy.orm import Session
from typing import List, Dict, Any
from app.models.models import CompanyMappingQuality, CompanyMappingPotential

class ReviewService:
    
    @classmethod
    def get_review_queue(cls, db: Session, company_id: str) -> List[Dict[str, Any]]:
        """
        Get all mappings for a company that have validation_status = 'needs_review'.
        """
        quality_reviews = db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company_id,
            CompanyMappingQuality.validation_status == "needs_review"
        ).all()
        
        potential_reviews = db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company_id,
            CompanyMappingPotential.validation_status == "needs_review"
        ).all()
        
        queue = []
        for q in quality_reviews:
            queue.append({
                "mapping_id": q.company_mapping_quality_id,
                "type": "quality",
                "name": q.company_mapping_quality_name,
                "confidence": q.confidence_score,
                "status": q.validation_status
            })
            
        for p in potential_reviews:
            queue.append({
                "mapping_id": p.company_mapping_potential_id,
                "type": "potential",
                "name": p.company_mapping_potential_name,
                "confidence": p.confidence_score,
                "status": p.validation_status
            })
            
        return queue
