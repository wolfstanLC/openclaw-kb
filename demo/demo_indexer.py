#!/usr/bin/env python3
"""
Demo: Indexer - Three-tier indexing with FTS5

This demo shows how to index files and search content.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pkg.indexer import Indexer


def demo_build_index():
    """Demo: Build index of sample directory."""
    print("=" * 60)
    print("Demo: Building Index")
    print("=" * 60)

    # Create indexer
    indexer = Indexer(
        workspace=os.path.expanduser("~/.openclaw/workspace"),
        db_path="/tmp/demo_index.db"
    )

    # Build index
    print("\n🔨 Building index of workspace...")
    stats = indexer.build_all()

    print(f"\n✅ Index built successfully!")
    print(f"   📄 Files: {stats.total_files}")
    print(f"   📦 Blocks: {stats.total_blocks}")
    print(f"   📝 Lines: {stats.total_lines}")
    print(f"   💾 Database size: {stats.db_size_kb:.1f} KB")

    return indexer


def demo_search(indexer):
    """Demo: Search indexed content."""
    print("\n" + "=" * 60)
    print("Demo: Searching Content")
    print("=" * 60)

    queries = [
        "github",
        "opencl",
        "fire emblem",
    ]

    for query in queries:
        print(f"\n🔍 Searching for: '{query}'")
        results = indexer.search(query, level='block', limit=3)

        if not results:
            print("   No results found.")
        else:
            print(f"   Found {len(results)} results:")
            for r in results[:3]:
                print(f"   - [{r.block_type}] {r.path}")
                print(f"     {r.snippet[:80]}...")


def demo_stats(indexer):
    """Demo: Show statistics."""
    print("\n" + "=" * 60)
    print("Demo: Index Statistics")
    print("=" * 60)

    stats = indexer.get_stats()
    print(f"""
📊 Index Statistics:
   Files: {stats.total_files}
   Blocks: {stats.total_blocks}
   Lines: {stats.total_lines}
   Database: {stats.db_size_kb:.1f} KB
""")


def main():
    print("""
╔══════════════════════════════════════════════════════════════╗
║          OpenClawKB - Indexer Demo                           ║
║                                                              ║
║  Three-tier indexing: File → Block → Line                   ║
║  Powered by SQLite FTS5                                     ║
╚══════════════════════════════════════════════════════════════╝
""")

    # Run demos
    indexer = demo_build_index()
    demo_search(indexer)
    demo_stats(indexer)

    print("\n✅ Demo complete!")
    print("\nNext steps:")
    print("  1. Try: ./pkg index search 'your query'")
    print("  2. Try: ./pkg graph query 'MATCH (n) RETURN n'")
    print("  3. Try: ./pkg intent predict 'send the report to Li Cheng'")


if __name__ == '__main__':
    main()
