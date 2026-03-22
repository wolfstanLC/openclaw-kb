"""
Indexer - Three-tier indexing system (File → Block → Line)

Provides FTS5 full-text search with dramatically reduced token usage.
"""

import os
import re
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime


@dataclass
class SearchResult:
    """Search result with metadata."""
    path: str
    block_type: str
    content: str
    line_number: int
    score: float
    snippet: str


@dataclass
class IndexStats:
    """Index statistics."""
    total_files: int
    total_blocks: int
    total_lines: int
    db_size_kb: float


class Indexer:
    """
    Three-tier indexer using SQLite FTS5.

    Tiers:
    - File level: File metadata (path, type, size, mtime)
    - Block level: Paragraphs, code blocks, headings
    - Line level: Individual lines with keywords
    """

    def __init__(
        self,
        workspace: str = "~/.openclaw/workspace",
        db_path: str = "~/.openclaw/.personal-kg/index.db"
    ):
        self.workspace = os.path.expanduser(workspace)
        self.db_path = os.path.expanduser(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.conn = self._get_connection()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize database schema."""
        schema = """
        -- File index
        CREATE TABLE IF NOT EXISTS file_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            type TEXT,
            size INTEGER,
            mtime REAL,
            indexed_at REAL DEFAULT (strftime('%s', 'now'))
        );

        -- Block index (paragraphs, code blocks, headings)
        CREATE TABLE IF NOT EXISTS block_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER,
            block_type TEXT,
            content TEXT,
            line_start INTEGER,
            line_end INTEGER,
            FOREIGN KEY (file_id) REFERENCES file_index(id)
        );

        -- Line index
        CREATE TABLE IF NOT EXISTS line_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_id INTEGER,
            line_number INTEGER,
            content TEXT,
            keywords TEXT,
            FOREIGN KEY (file_id) REFERENCES file_index(id)
        );

        -- Keyword inverted index
        CREATE TABLE IF NOT EXISTS keyword_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            keyword TEXT UNIQUE,
            doc_count INTEGER DEFAULT 0
        );

        -- FTS5 virtual table
        CREATE VIRTUAL TABLE IF NOT EXISTS block_index_fts USING fts5(
            content,
            content=block_index,
            content_rowid=id
        );

        -- Triggers to keep FTS in sync
        CREATE TRIGGER IF NOT EXISTS block_index_ai AFTER INSERT ON block_index BEGIN
            INSERT INTO block_index_fts(rowid, content) VALUES (new.id, new.content);
        END;

        CREATE TRIGGER IF NOT EXISTS block_index_ad AFTER DELETE ON block_index BEGIN
            INSERT INTO block_index_fts(block_index_fts, rowid, content) VALUES('delete', old.id, old.content);
        END;

        CREATE TRIGGER IF NOT EXISTS block_index_au AFTER UPDATE ON block_index BEGIN
            INSERT INTO block_index_fts(block_index_fts, rowid, content) VALUES('delete', old.id, old.content);
            INSERT INTO block_index_fts(rowid, content) VALUES (new.id, new.content);
        END;

        -- Knowledge graph nodes
        CREATE TABLE IF NOT EXISTS kg_nodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_type TEXT,
            name TEXT,
            properties TEXT,
            created_at REAL DEFAULT (strftime('%s', 'now'))
        );

        -- Knowledge graph edges
        CREATE TABLE IF NOT EXISTS kg_edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_node INTEGER,
            to_node INTEGER,
            edge_type TEXT,
            properties TEXT,
            FOREIGN KEY (from_node) REFERENCES kg_nodes(id),
            FOREIGN KEY (to_node) REFERENCES kg_nodes(id)
        );

        -- Intent history
        CREATE TABLE IF NOT EXISTS intent_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT,
            intent TEXT,
            confidence REAL,
            params TEXT,
            created_at REAL DEFAULT (strftime('%s', 'now'))
        );

        -- Create indexes
        CREATE INDEX IF NOT EXISTS idx_block_file ON block_index(file_id);
        CREATE INDEX IF NOT EXISTS idx_line_file ON line_index(file_id);
        CREATE INDEX IF NOT EXISTS idx_kg_type ON kg_nodes(node_type);
        CREATE INDEX IF NOT EXISTS idx_kg_from ON kg_edges(from_node);
        CREATE INDEX IF NOT EXISTS idx_kg_to ON kg_edges(to_node);
        """
        self.conn.executescript(schema)
        self.conn.commit()

    def build_all(self, extensions: List[str] = None) -> IndexStats:
        """
        Build complete index of workspace.

        Args:
            extensions: List of file extensions to index (e.g., ['.md', '.py'])
                      If None, indexes all text files.

        Returns:
            IndexStats with counts
        """
        if extensions is None:
            extensions = ['.md', '.py', '.js', '.txt', '.json', '.yaml', '.yml']

        total_files = 0
        total_blocks = 0
        total_lines = 0

        for root, dirs, files in os.walk(self.workspace):
            # Skip hidden directories and common non-source dirs
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', 'venv']]

            for file in files:
                ext = os.path.splitext(file)[1]
                if ext in extensions:
                    path = os.path.join(root, file)
                    try:
                        stats = self._index_file(path)
                        total_files += 1
                        total_blocks += stats['blocks']
                        total_lines += stats['lines']
                    except Exception as e:
                        print(f"Error indexing {path}: {e}")

        db_size = os.path.getsize(self.db_path) / 1024

        return IndexStats(
            total_files=total_files,
            total_blocks=total_blocks,
            total_lines=total_lines,
            db_size_kb=db_size
        )

    def _index_file(self, path: str) -> Dict:
        """Index a single file."""
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        stat = os.stat(path)
        file_type = os.path.splitext(path)[1]

        # Insert file record
        cursor = self.conn.execute("""
            INSERT OR REPLACE INTO file_index (path, type, size, mtime)
            VALUES (?, ?, ?, ?)
        """, (path, file_type, stat.st_size, stat.st_mtime))

        file_id = cursor.lastrowid

        # Split into blocks (paragraphs, code blocks, headings)
        blocks = self._split_into_blocks(content)
        lines = content.split('\n')

        block_count = 0
        line_count = 0

        for i, block in enumerate(blocks):
            if not block.strip():
                continue

            # Determine block type
            block_type = 'paragraph'
            if block.startswith('#'):
                block_type = 'heading'
            elif block.startswith('```'):
                block_type = 'code'
            elif block.strip().startswith('- ') or block.strip().startswith('* '):
                block_type = 'list'

            # Insert block
            self.conn.execute("""
                INSERT INTO block_index (file_id, block_type, content, line_start, line_end)
                VALUES (?, ?, ?, ?, ?)
            """, (file_id, block_type, block[:5000], i * 10, (i + 1) * 10))
            block_count += 1

        # Index lines
        for i, line in enumerate(lines):
            if line.strip():
                keywords = self._extract_keywords(line)
                self.conn.execute("""
                    INSERT INTO line_index (file_id, line_number, content, keywords)
                    VALUES (?, ?, ?, ?)
                """, (file_id, i + 1, line[:2000], ','.join(keywords)))
                line_count += 1

        self.conn.commit()
        return {'blocks': block_count, 'lines': line_count}

    def _split_into_blocks(self, content: str) -> List[str]:
        """Split content into blocks."""
        # Split by double newlines (paragraphs)
        blocks = re.split(r'\n\n+', content)
        return [b.strip() for b in blocks if b.strip()]

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text."""
        # Simple keyword extraction (could be improved with NLP)
        words = re.findall(r'\b[a-zA-Z\u4e00-\u9fff]{3,}\b', text.lower())
        # Remove common stop words
        stopwords = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'her', 'was', 'one', 'our', 'out'}
        return [w for w in words if w not in stopwords][:10]

    def search(
        self,
        query: str,
        level: str = 'block',
        limit: int = 10
    ) -> List[SearchResult]:
        """
        Search indexed content.

        Args:
            query: Search query
            level: 'file', 'block', or 'line'
            limit: Maximum results

        Returns:
            List of SearchResult
        """
        if level == 'block':
            results = self.conn.execute("""
                SELECT
                    f.path,
                    b.block_type,
                    b.content,
                    b.line_start as line_number,
                    bm25(block_index_fts) as score,
                    substr(b.content, 1, 200) as snippet
                FROM block_index_fts
                JOIN block_index b ON block_index_fts.rowid = b.id
                JOIN file_index f ON b.file_id = f.id
                WHERE block_index_fts MATCH ?
                ORDER BY score
                LIMIT ?
            """, (query, limit)).fetchall()
        else:
            results = self.conn.execute("""
                SELECT
                    f.path,
                    'line' as block_type,
                    l.content,
                    l.line_number,
                    0.0 as score,
                    substr(l.content, 1, 200) as snippet
                FROM line_index l
                JOIN file_index f ON l.file_id = f.id
                WHERE l.content LIKE ? OR l.keywords LIKE ?
                LIMIT ?
            """, (f'%{query}%', f'%{query}%', limit)).fetchall()

        return [
            SearchResult(
                path=r['path'],
                block_type=r['block_type'],
                content=r['content'],
                line_number=r['line_number'],
                score=r['score'],
                snippet=r['snippet']
            )
            for r in results
        ]

    def get_stats(self) -> IndexStats:
        """Get index statistics."""
        files = self.conn.execute("SELECT COUNT(*) FROM file_index").fetchone()[0]
        blocks = self.conn.execute("SELECT COUNT(*) FROM block_index").fetchone()[0]
        lines = self.conn.execute("SELECT COUNT(*) FROM line_index").fetchone()[0]
        db_size = os.path.getsize(self.db_path) / 1024 if os.path.exists(self.db_path) else 0

        return IndexStats(
            total_files=files,
            total_blocks=blocks,
            total_lines=lines,
            db_size_kb=db_size
        )

    def close(self):
        """Close database connection."""
        self.conn.close()
