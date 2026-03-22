#!/usr/bin/env python3
"""
Demo: Knowledge Graph - Cypher-like graph queries

This demo shows how to create nodes, edges, and query the graph.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pkg.graph import KnowledgeGraph


def demo_create_nodes(kg):
    """Demo: Create knowledge graph nodes."""
    print("=" * 60)
    print("Demo: Creating Nodes")
    print("=" * 60)

    # Create task node
    task_id = kg.create_node(
        'Task',
        'Send report to Li Cheng',
        {'date': '2026-03-22', 'priority': 'high'}
    )
    print(f"✅ Created task node: ID={task_id}")

    # Create intent node
    intent_id = kg.create_node(
        'Intent',
        'send_to_person',
        {'recipient': 'Li Cheng', 'confidence': 0.95}
    )
    print(f"✅ Created intent node: ID={intent_id}")

    # Create person node
    person_id = kg.create_node(
        'Person',
        'Li Cheng',
        {'role': 'manager', 'department': 'engineering'}
    )
    print(f"✅ Created person node: ID={person_id}")

    # Create file node
    file_id = kg.create_node(
        'File',
        'weekly-report.pdf',
        {'path': '/docs/weekly-report.pdf', 'size': 1024000}
    )
    print(f"✅ Created file node: ID={file_id}")

    # Create time node
    time_id = kg.create_node(
        'TimeContext',
        '2026-03-22',
        {'period': 'this_week'}
    )
    print(f"✅ Created time node: ID={time_id}")

    return task_id, intent_id, person_id, file_id, time_id


def demo_create_edges(kg, task_id, intent_id, person_id, file_id, time_id):
    """Demo: Create relationships between nodes."""
    print("\n" + "=" * 60)
    print("Demo: Creating Edges")
    print("=" * 60)

    # Intent triggers task
    edge1 = kg.create_edge(intent_id, task_id, 'TRIGGERED', {})
    print(f"✅ Created edge: Intent → Task (TRIGGERED)")

    # Task sent to person
    edge2 = kg.create_edge(task_id, person_id, 'SENT_TO', {'completed': False})
    print(f"✅ Created edge: Task → Person (SENT_TO)")

    # Task produces file
    edge3 = kg.create_edge(task_id, file_id, 'PRODUCED', {})
    print(f"✅ Created edge: Task → File (PRODUCED)")

    # Task occurred on date
    edge4 = kg.create_edge(task_id, time_id, 'OCCURRED_ON', {})
    print(f"✅ Created edge: Task → Time (OCCURRED_ON)")


def demo_query(kg):
    """Demo: Query the knowledge graph."""
    print("\n" + "=" * 60)
    print("Demo: Querying Graph")
    print("=" * 60)

    # Query all nodes
    print("\n📋 All nodes:")
    results = kg.query("MATCH (n) RETURN n")
    for r in results:
        print(f"   [{r.get('node_type')}] {r.get('name')}")

    # Query tasks
    print("\n📋 Task nodes:")
    results = kg.query("MATCH (n:Task) RETURN n")
    for r in results:
        print(f"   [{r.get('node_type')}] {r.get('name')}")

    # Query with relationships
    print("\n🔗 Tasks with outgoing edges:")
    results = kg.query("MATCH (n)-[r:TRIGGERED]->(m) RETURN n, m")
    for r in results:
        print(f"   [{r['from']['name']}] → [{r['to']['name']}]")


def demo_stats(kg):
    """Demo: Show graph statistics."""
    print("\n" + "=" * 60)
    print("Demo: Graph Statistics")
    print("=" * 60)

    stats = kg.get_stats()
    print(f"""
📊 Graph Statistics:
   🔷 Total Nodes: {stats['total_nodes']}
   🔗 Total Edges: {stats['total_edges']}
   By Type:
""")
    for ntype, count in stats.get('by_type', {}).items():
        print(f"      - {ntype}: {count}")


def demo_extract(kg):
    """Demo: Extract entities from text."""
    print("\n" + "=" * 60)
    print("Demo: Entity Extraction")
    print("=" * 60)

    text = "Send the report to Li Cheng @manager and @alice yesterday"
    print(f"\n📝 Input text: '{text}'")

    extracted = kg.extract_from_text(text, session_id="session_123")
    print(f"\n✅ Extracted {len(extracted)} entities:")
    for node, related in extracted:
        if related:
            print(f"   [{node.node_type}] {node.name} → {related.node_type}")
        else:
            print(f"   [{node.node_type}] {node.name}")


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║          OpenClawKB - Knowledge Graph Demo                   ║
║                                                              ║
║  Cypher-like queries for understanding task relationships   ║
╚══════════════════════════════════════════════════════════════╝
""")

    # Create graph
    kg = KnowledgeGraph(db_path="/tmp/demo_graph.db")

    # Run demos
    nodes = demo_create_nodes(kg)
    demo_create_edges(kg, *nodes)
    demo_query(kg)
    demo_stats(kg)
    demo_extract(kg)

    kg.close()

    print("\n✅ Demo complete!")
    print("\nNext steps:")
    print("  1. Try: ./pkg graph query 'MATCH (n:Task) RETURN n'")
    print("  2. Try: ./pkg intent predict 'send the report to Li Cheng'")


if __name__ == '__main__':
    main()
