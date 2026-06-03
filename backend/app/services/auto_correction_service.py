from rapidfuzz import fuzz, process
from typing import List, Dict, Any, Tuple

class AutoCorrectionService:
    
    @classmethod
    def suggest_corrections(cls, internal_name: str, available_terms: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Uses rapidfuzz (Levenshtein distance) to suggest matching terms from the ontology
        for a given internal company property name.
        
        available_terms format: [{"uri": "http://...", "label": "Pressure"}, ...]
        """
        if not internal_name or not available_terms:
            return []
            
        # Extract just the labels for matching
        labels = [term["label"] for term in available_terms]
        
        # Get top 5 matches
        matches = process.extract(internal_name, labels, scorer=fuzz.token_sort_ratio, limit=5)
        
        suggestions = []
        for match_str, score, index in matches:
            if score > 60.0:  # Threshold
                suggestions.append({
                    "suggested_term": match_str,
                    "uri": available_terms[index]["uri"],
                    "confidence": round(score / 100.0, 2),
                    "method": "levenshtein_distance"
                })
                
        return suggestions

    @classmethod
    def apply_auto_corrections(cls, mappings: List[Dict[str, Any]], available_terms: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Automatically correct mappings that have high confidence suggestions.
        """
        corrected_mappings = []
        for mapping in mappings:
            internal_name = mapping.get("company_mapping_quality_name", "")
            if not mapping.get("pca_rdl_quality_uri") and internal_name:
                suggestions = cls.suggest_corrections(internal_name, available_terms)
                if suggestions and suggestions[0]["confidence"] >= 0.90:
                    # Auto apply highly confident match
                    mapping["pca_rdl_quality_uri"] = suggestions[0]["uri"]
                    mapping["validation_status"] = "auto_corrected"
                    mapping["confidence_score"] = suggestions[0]["confidence"]
            corrected_mappings.append(mapping)
            
        return corrected_mappings
