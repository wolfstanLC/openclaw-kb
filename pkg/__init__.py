"""
OpenClawKB - Personal Knowledge Graph for AI Assistants

A three-tier indexing system with knowledge graph and intent prediction.
"""

__version__ = "1.0.0"
__author__ = "wolfstanassistant"

from .indexer import Indexer
from .graph import KnowledgeGraph
from .predictor import IntentPredictor
from .cypher_engine import CypherEngine

__all__ = [
    "Indexer",
    "KnowledgeGraph",
    "IntentPredictor",
    "CypherEngine",
]
