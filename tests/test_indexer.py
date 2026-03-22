#!/usr/bin/env python3
"""Test for Indexer module."""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pkg.indexer import Indexer, SearchResult


def test_indexer_init():
    """Test indexer initialization."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        indexer = Indexer(db_path=db_path)
        assert os.path.exists(db_path)
        indexer.close()
        print("✅ test_indexer_init passed")


def test_indexer_search():
    """Test search functionality."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        indexer = Indexer(db_path=db_path)

        # Search should return empty initially
        results = indexer.search("test", limit=5)
        assert isinstance(results, list)
        print("✅ test_indexer_search passed")

        indexer.close()


def test_indexer_stats():
    """Test statistics."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        indexer = Indexer(db_path=db_path)

        stats = indexer.get_stats()
        assert stats.total_files == 0
        assert stats.total_blocks == 0
        assert stats.total_lines == 0
        print("✅ test_indexer_stats passed")

        indexer.close()


if __name__ == '__main__':
    test_indexer_init()
    test_indexer_search()
    test_indexer_stats()
    print("\n✅ All tests passed!")
