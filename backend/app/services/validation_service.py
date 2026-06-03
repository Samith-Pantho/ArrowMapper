import logging
import re
from typing import List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    field: str
    message: str
    severity: str = "error"


class ValidationService:
    """Service for data validation (URI format, data types, etc.)."""
    
    # Unicode ranges from RFC 3987 Section 2.2
    #   ucschar: U+00A0–U+D7FF, U+F900–U+FDCF, U+FDF0–U+FFEF,
    #            U+10000–U+1FFFD, U+20000–U+2FFFD, U+30000–U+3FFFD,
    #            U+40000–U+4FFFD, U+50000–U+5FFFD, U+60000–U+6FFFD,
    #            U+70000–U+7FFFD, U+80000–U+8FFFD, U+90000–U+9FFFD,
    #            U+A0000–U+AFFFD, U+B0000–U+BFFFD, U+C0000–U+CFFFD,
    #            U+D0000–U+DFFFD, U+E1000–U+EFFFD
    #   iprivate (query only): U+E000–U+F8FF, U+F0000–U+FFFFD, U+100000–U+10FFFD

    _UCSCHAR = (
        '\u00A0-\uD7FF'
        '\uF900-\uFDCF'
        '\uFDF0-\uFFEF'
        '\U00010000-\U0001FFFD'
        '\U00020000-\U0002FFFD'
        '\U00030000-\U0003FFFD'
        '\U00040000-\U0004FFFD'
        '\U00050000-\U0005FFFD'
        '\U00060000-\U0006FFFD'
        '\U00070000-\U0007FFFD'
        '\U00080000-\U0008FFFD'
        '\U00090000-\U0009FFFD'
        '\U000A0000-\U000AFFFD'
        '\U000B0000-\U000BFFFD'
        '\U000C0000-\U000CFFFD'
        '\U000D0000-\U000DFFFD'
        '\U000E1000-\U000EFFFD'
    )

    _IPRIVATE = (
        '\uE000-\uF8FF'
        '\U000F0000-\U000FFFFD'
        '\U00100000-\U0010FFFD'
    )

    # iunreserved = ALPHA / DIGIT / "-" / "." / "_" / "~" / ucschar
    _IUNRESERVED = r'a-zA-Z0-9\-._~' + _UCSCHAR

    # ipchar = iunreserved / pct-encoded / sub-delims / ":" / "@"
    _IPCHAR = _IUNRESERVED + r"%!$&'()*+,;=:@"

    IRI_PATTERN = re.compile(
        r'^[a-zA-Z][a-zA-Z0-9+.\-]*:'                          # scheme (ASCII only per spec)
        r'(?://(?:[' + _IPCHAR + r']+@)?'                       # userinfo@
        r'(?:\[[\da-fA-F:.]+\]'                                 # IP-literal (IPv6/IPvFuture)
        r'|[' + _IUNRESERVED + r"%!$&'()*+,;=" + r']*)'        # ireg-name (no ":" / "@")
        r'(?::[0-9]+)?'                                         # port
        r')?'
        r'(?:[/?#][' + _IPCHAR + r'/' + _IPRIVATE + r'?#]*)?$'  # path + query (iprivate ok) + fragment
    )
    
    # Data type compatibility matrix
    DATA_TYPE_MATRIX = {
        "xsd:float": ["xsd:float", "xsd:decimal", "xsd:double"],
        "xsd:integer": ["xsd:integer", "xsd:int", "xsd:long"],
        "xsd:string": ["xsd:string"],
        "xsd:boolean": ["xsd:boolean"],
        "xsd:date": ["xsd:date", "xsd:dateTime"],
        "xsd:dateTime": ["xsd:dateTime", "xsd:date"],
    }
    
    @staticmethod
    def validate_uri_format(uri: str) -> tuple[bool, str]:
        """Validate URI/IRI format."""
        if not uri:
            return False, "URI cannot be empty"
        
        if ValidationService.IRI_PATTERN.match(uri):
            return True, ""
        else:
            return False, "Invalid IRI format"
    
    @staticmethod
    def validate_data_type_compatibility(internal_type: str, pca_type: str) -> tuple[bool, str]:
        """Check if data types are compatible."""
        if not internal_type or not pca_type:
            return True, ""  # Allow missing types
        
        # If exact match
        if internal_type == pca_type:
            return True, ""
        
        # Check compatibility matrix
        if pca_type in ValidationService.DATA_TYPE_MATRIX:
            if internal_type in ValidationService.DATA_TYPE_MATRIX[pca_type]:
                return True, ""
        
        return False, f"Type mismatch: {internal_type} vs {pca_type}"
    
    @staticmethod
    def validate_mapping_row(row: Dict[str, Any], is_quality: bool = True) -> List[ValidationError]:
        """Validate a single mapping row."""
        errors = []
        
        # Check if row has at least mapping name
        mapping_name = row.get("company_mapping_quality_name" if is_quality else "company_mapping_potential_name")
        if not mapping_name:
            errors.append(ValidationError(
                field="name",
                message="Mapping name is required",
                severity="error"
            ))
        
        # Validate URI format if present
        mapping_uri = row.get("company_mapping_quality_uri" if is_quality else "company_mapping_potential_uri")
        if mapping_uri:
            valid, msg = ValidationService.validate_uri_format(mapping_uri)
            if not valid:
                errors.append(ValidationError(
                    field="uri",
                    message=msg,
                    severity="error"
                ))
        
        # For quality properties, check data type and unit
        if is_quality:
            data_type = row.get("company_mapping_quality_data_type")
            pca_data_type = row.get("pca_data_type")
            
            if pca_data_type and data_type:
                valid, msg = ValidationService.validate_data_type_compatibility(data_type, pca_data_type)
                if not valid:
                    errors.append(ValidationError(
                        field="data_type",
                        message=msg,
                        severity="warning"
                    ))
            
            unit = row.get("company_mapping_quality_unit")
            if not unit and pca_data_type not in ["xsd:boolean", "xsd:string"]:
                errors.append(ValidationError(
                    field="unit",
                    message="Unit of measurement recommended for numeric types",
                    severity="warning"
                ))
        
        else:  # Potential property
            return_type = row.get("company_mapping_potential_return_type")
            if not return_type:
                errors.append(ValidationError(
                    field="return_type",
                    message="Return type is recommended",
                    severity="warning"
                ))
        
        return errors
    
    @staticmethod
    def validate_inline_mappings(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate a batch of mapping rows."""
        results = []
        
        for row in rows:
            row_id = row.get("row_id")
            is_quality = row.get("type") == "Quality"
            
            validation_errors = ValidationService.validate_mapping_row(row, is_quality)
            
            result = {
                "row_id": row_id,
                "errors": [e.__dict__ for e in validation_errors if e.severity == "error"],
                "warnings": [e.__dict__ for e in validation_errors if e.severity == "warning"]
            }
            
            results.append(result)
        
        return {"results": results}
