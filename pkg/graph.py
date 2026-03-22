"""
KnowledgeGraph - Graph database for understanding task relationships

Provides Cypher-like query interface for knowledge graph operations.
"""

import json
import sqlite3
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class KGNode:
    """Knowledge graph node."""
    id: int
    node_type: str
    name: str
    properties: Dict[str, Any]
    created_at: float

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'KGNode':
        props = json.loads(row['properties']) if row['properties'] else {}
        return cls(
            id=row['id'],
            node_type=row['node_type'],
            name=row['name'],
            properties=props,
            created_at=row['created_at']
        )


@dataclass
class KGEdge:
    """Knowledge graph edge."""
    id: int
    from_node: int
    to_node: int
    edge_type: str
    properties: Dict[str, Any]

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'KGEdge':
        props = json.loads(row['properties']) if row['properties'] else {}
        return cls(
            id=row['id'],
            from_node=row['from_node'],
            to_node=row['to_node'],
            edge_type=row['edge_type'],
            properties=props
        )


class KnowledgeGraph:
    """
    Knowledge graph with Cypher-like query support.

    Node Types:
    - Task: User task or goal
    - Intent: User intent
    - File: Referenced file
    - Person: Person mentioned
    - TimeContext: Time reference
    - Entity: General entity

    Edge Types:
    - TRIGGERED: Intent triggers task
    - PRODUCED: Task produces file
    - SENT_TO: Task sent to person
    - MENTIONED: Conversation mentions entity
    - OCCURRED_ON: Task occurred at time
    - DEPENDS_ON: Task depends on task
    - CONTEXT_FOR: Entity provides context
    """

    NODE_TYPES = ['Task', 'Intent', 'File', 'Person', 'TimeContext', 'Entity', 'Conversation']
    EDGE_TYPES = ['TRIGGERED', 'PRODUCED', 'SENT_TO', 'MENTIONED', 'OCCURRED_ON', 'DEPENDS_ON', 'CONTEXT_FOR']

    def __init__(self, db_path: str = "~/.openclaw/.personal-kg/index.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = self._get_connection()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def create_node(
        self,
        node_type: str,
        name: str,
        properties: Dict[str, Any] = None
    ) -> int:
        """
        Create a new node.

        Args:
            node_type: Type of node (Task, Intent, File, etc.)
            name: Node name
            properties: Additional properties

        Returns:
            Node ID
        """
        if node_type not in self.NODE_TYPES:
            raise ValueError(f"Invalid node type: {node_type}")

        cursor = self.conn.execute("""
            INSERT INTO kg_nodes (node_type, name, properties)
            VALUES (?, ?, ?)
        """, (node_type, name, json.dumps(properties or {})))

        self.conn.commit()
        return cursor.lastrowid

    def create_edge(
        self,
        from_node: int,
        to_node: int,
        edge_type: str,
        properties: Dict[str, Any] = None
    ) -> int:
        """
        Create a new edge.

        Args:
            from_node: Source node ID
            to_node: Target node ID
            edge_type: Type of edge
            properties: Additional properties

        Returns:
            Edge ID
        """
        if edge_type not in self.EDGE_TYPES:
            raise ValueError(f"Invalid edge type: {edge_type}")

        cursor = self.conn.execute("""
            INSERT INTO kg_edges (from_node, to_node, edge_type, properties)
            VALUES (?, ?, ?, ?)
        """, (from_node, to_node, edge_type, json.dumps(properties or {})))

        self.conn.commit()
        return cursor.lastrowid

    def query(self, cypher: str) -> List[Dict]:
        """
        Execute a Cypher-like query.

        Supported patterns:
        - MATCH (n:Type) RETURN n
        - MATCH (n:Type {prop: value}) RETURN n
        - MATCH (n)->(m) RETURN n, m
        - MATCH (n)-[r:TYPE]->(m) RETURN n, r, m

        Args:
            cypher: Cypher-like query string

        Returns:
            List of matching records
        """
        # Parse simple MATCH patterns
        results = []

        # Pattern: MATCH (n:Type) RETURN n
        node_match = re.match(r"MATCH\s+\((\w+):(\w+)\)\s+RETURN\s+\1", cypher, re.IGNORECASE)
        if node_match:
            alias, node_type = node_match.groups()
            rows = self.conn.execute("""
                SELECT * FROM kg_nodes WHERE node_type = ?
            """, (node_type,)).fetchall()
            return [dict(row) for row in rows]

        # Pattern: MATCH (n) RETURN n
        simple_match = re.match(r"MATCH\s+\((\w+)\)\s+RETURN\s+\1", cypher, re.IGNORECASE)
        if simple_match:
            alias = simple_match.group(1)
            rows = self.conn.execute("SELECT * FROM kg_nodes").fetchall()
            return [dict(row) for row in rows]

        # Pattern with WHERE clause
        where_match = re.match(
            r"MATCH\s+\((\w+):(\w+)\)\s+WHERE\s+\w+\.(\w+)\s*=\s*['\"]?([^'\"]+)['\"]?\s+RETURN\s+\1",
            cypher, re.IGNORECASE
        )
        if where_match:
            alias, node_type, prop, value = where_match.groups()
            rows = self.conn.execute(f"""
                SELECT * FROM kg_nodes WHERE node_type = ? AND properties LIKE ?
            """, (node_type, f'%"{prop}":"{value}"%')).fetchall()
            return [dict(row) for row in rows]

        # Pattern: MATCH (n)-[r:TYPE]->(m) RETURN n, m
        edge_match = re.match(
            r"MATCH\s+\((\w+)\)-\[r:(\w+)\]->\((\w+)\)\s+RETURN\s+\w+,\s*\w+",
            cypher, re.IGNORECASE
        )
        if edge_match:
            from_alias, edge_type, to_alias = edge_match.groups()
            rows = self.conn.execute("""
                SELECT
                    f.id as from_id, f.node_type as from_type, f.name as from_name, f.properties as from_props,
                    t.id as to_id, t.node_type as to_type, t.name as to_name, t.properties as to_props,
                    e.edge_type, e.properties as edge_props
                FROM kg_edges e
                JOIN kg_nodes f ON e.from_node = f.id
                JOIN kg_nodes t ON e.to_node = t.id
                WHERE e.edge_type = ?
            """, (edge_type,)).fetchall()

            return [
                {
                    'from': {'id': r['from_id'], 'type': r['from_type'], 'name': r['from_name']},
                    'to': {'id': r['to_id'], 'type': r['to_type'], 'name': r['to_name']},
                    'edge_type': r['edge_type']
                }
                for r in rows
            ]

        # Fallback: return all nodes
        rows = self.conn.execute("SELECT * FROM kg_nodes").fetchall()
        return [dict(row) for row in rows]

    def get_stats(self) -> Dict[str, int]:
        """Get graph statistics."""
        nodes = self.conn.execute("SELECT COUNT(*) FROM kg_nodes").fetchone()[0]
        edges = self.conn.execute("SELECT COUNT(*) FROM kg_edges").fetchone()[0]

        node_types = {}
        for ntype in self.NODE_TYPES:
            count = self.conn.execute(
                "SELECT COUNT(*) FROM kg_nodes WHERE node_type = ?", (ntype,)
            ).fetchone()[0]
            if count > 0:
                node_types[ntype] = count

        return {
            'total_nodes': nodes,
            'total_edges': edges,
            'by_type': node_types
        }

    def list_nodes(self, node_type: str = None, limit: int = 100) -> List[KGNode]:
        """List nodes, optionally filtered by type."""
        if node_type:
            rows = self.conn.execute(
                "SELECT * FROM kg_nodes WHERE node_type = ? LIMIT ?",
                (node_type, limit)
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM kg_nodes LIMIT ?", (limit,)
            ).fetchall()

        return [KGNode.from_row(row) for row in rows]

    def extract_from_text(self, text: str, session_id: str = None) -> List[Tuple[KGNode, KGNode]]:
        """
        Extract entities and relationships from text.

        Args:
            text: Text to analyze
            session_id: Optional session ID

        Returns:
            List of (node, related_node) tuples
        """
        extracted = []

        # Extract @mentions (simulated)
        mentions = re.findall(r'@(\w+)', text)
        for mention in mentions:
            person_node = self.create_node('Person', mention, {'source': 'extracted'})

            # Create conversation node if session_id provided
            if session_id:
                conv_node = self.create_node('Conversation', session_id, {})
                self.create_edge(person_node, conv_node, 'MENTIONED')
                extracted.append((person_node, conv_node))

        # Extract time references
        time_patterns = [
            (r'yesterday', 'yesterday'),
            (r'today', 'today'),
            (r'tomorrow', 'tomorrow'),
            (r'last week', 'last_week'),
            (r'next week', 'next_week')
        ]

        for pattern, time_name in time_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                time_node = self.create_node('TimeContext', time_name, {'source': 'extracted'})
                extracted.append((time_node, None))

        return extracted

    def close(self):
        """Close database connection."""
        self.conn.close()


import os
import re
