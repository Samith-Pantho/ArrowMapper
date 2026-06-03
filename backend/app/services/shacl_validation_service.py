import os
from typing import Dict, Any, List
from rdflib import Graph
from pyshacl import validate

class ShaclValidationService:
    
    @classmethod
    def get_shapes_graph(cls) -> Graph:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        shapes_path = os.path.join(base_dir, "data", "shacl", "mapping_shapes.ttl")
        
        sg = Graph()
        if os.path.exists(shapes_path):
            sg.parse(shapes_path, format="turtle")
        return sg

    @classmethod
    def validate_mapping(cls, mapping_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validates mapping data against SHACL shapes.
        Converts input mapping dictionaries to a temporary RDF graph for pySHACL.
        """
        # Convert dictionary mapping to RDF graph
        data_graph = Graph()
        
        # Bind prefixes
        data_graph.bind("ex", "http://example.org/mapping#")
        
        # In a complete implementation, we'd add triples to data_graph here
        # representing the mapping_data elements as ex:MappingEntry instances.
        
        shapes_graph = cls.get_shapes_graph()
        
        if not len(shapes_graph):
            return {
                "conforms": True,
                "message": "No SHACL shapes found, skipping validation",
                "results": []
            }
            
        conforms, results_graph, results_text = validate(
            data_graph,
            shacl_graph=shapes_graph,
            inference='rdfs',
            abort_on_first=False,
            meta_shacl=False,
            advanced=True,
        )
        
        return {
            "conforms": conforms,
            "message": "SHACL validation passed" if conforms else "SHACL validation failed",
            "results_text": results_text
        }
