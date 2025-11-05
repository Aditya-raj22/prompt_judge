"""Database operations for prompt tip storage and retrieval."""

import sqlite3
import pickle
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import config


class Database:
    """Handles all database operations for the tip collection system."""

    def __init__(self, db_path: str = config.DB_PATH):
        """Initialize database connection and create tables if needed."""
        self.db_path = db_path
        self.conn = None
        self._connect()
        self._initialize_schema()

    def _connect(self):
        """Establish database connection."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row  # Enable column access by name

    def _initialize_schema(self):
        """Create tables from schema.sql if they don't exist."""
        with open('schema.sql', 'r') as f:
            schema = f.read()
        self.conn.executescript(schema)
        self.conn.commit()

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    # Source operations
    def insert_source(self, url: str, name: str, source_type: str, credibility_score: int) -> int:
        """Insert a new source and return its ID."""
        cursor = self.conn.execute(
            "INSERT INTO sources (url, name, type, credibility_score) VALUES (?, ?, ?, ?)",
            (url, name, source_type, credibility_score)
        )
        self.conn.commit()
        return cursor.lastrowid

    def update_source_content(self, source_id: int, raw_content: str, status: str = 'success',
                             error_message: Optional[str] = None):
        """Update source with scraped content."""
        self.conn.execute(
            """UPDATE sources
               SET raw_content = ?, status = ?, error_message = ?, scraped_at = ?
               WHERE id = ?""",
            (raw_content, status, error_message, datetime.now(), source_id)
        )
        self.conn.commit()

    def get_source(self, source_id: int) -> Optional[Dict]:
        """Get source by ID."""
        cursor = self.conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all_sources(self) -> List[Dict]:
        """Get all sources."""
        cursor = self.conn.execute("SELECT * FROM sources ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    # Tip operations
    def insert_tip(self, source_id: int, original_text: str, normalized_form: str,
                   tip_idea: Optional[str] = None, insertion_strategy: Optional[str] = None,
                   insertion_form: Optional[str] = None, category: Optional[str] = None) -> int:
        """Insert a new tip and return its ID."""
        cursor = self.conn.execute(
            """INSERT INTO tips (source_id, original_text, normalized_form, tip_idea,
               insertion_strategy, insertion_form, category)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (source_id, original_text, normalized_form, tip_idea, insertion_strategy, insertion_form, category)
        )
        self.conn.commit()
        return cursor.lastrowid

    def mark_duplicate(self, tip_id: int, duplicate_of: int):
        """Mark a tip as duplicate of another."""
        self.conn.execute(
            "UPDATE tips SET is_duplicate = 1, duplicate_of = ? WHERE id = ?",
            (duplicate_of, tip_id)
        )
        self.conn.commit()

    def update_tip_cluster(self, tip_id: int, cluster_id: int):
        """Assign tip to a cluster."""
        self.conn.execute(
            "UPDATE tips SET cluster_id = ? WHERE id = ?",
            (cluster_id, tip_id)
        )
        self.conn.commit()

    def get_tip(self, tip_id: int) -> Optional[Dict]:
        """Get tip by ID."""
        cursor = self.conn.execute("SELECT * FROM tips WHERE id = ?", (tip_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all_tips(self, exclude_duplicates: bool = False) -> List[Dict]:
        """Get all tips, optionally excluding duplicates."""
        query = "SELECT * FROM tips"
        if exclude_duplicates:
            query += " WHERE is_duplicate = 0"
        cursor = self.conn.execute(query + " ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]

    def get_tips_by_source(self, source_id: int) -> List[Dict]:
        """Get all tips from a specific source."""
        cursor = self.conn.execute(
            "SELECT * FROM tips WHERE source_id = ? ORDER BY id",
            (source_id,)
        )
        return [dict(row) for row in cursor.fetchall()]

    # Embedding operations
    def insert_embedding(self, tip_id: int, vector: List[float]):
        """Store embedding vector for a tip."""
        # Pickle the vector to store as BLOB
        vector_blob = pickle.dumps(vector)
        self.conn.execute(
            "INSERT OR REPLACE INTO embeddings (tip_id, vector) VALUES (?, ?)",
            (tip_id, vector_blob)
        )
        self.conn.commit()

    def get_embedding(self, tip_id: int) -> Optional[List[float]]:
        """Retrieve embedding vector for a tip."""
        cursor = self.conn.execute(
            "SELECT vector FROM embeddings WHERE tip_id = ?",
            (tip_id,)
        )
        row = cursor.fetchone()
        if row:
            return pickle.loads(row['vector'])
        return None

    def get_all_embeddings(self) -> List[Tuple[int, List[float]]]:
        """Get all tip embeddings as (tip_id, vector) tuples."""
        cursor = self.conn.execute("SELECT tip_id, vector FROM embeddings ORDER BY tip_id")
        return [(row['tip_id'], pickle.loads(row['vector'])) for row in cursor.fetchall()]

    # Cluster operations
    def insert_cluster(self, name: str, description: Optional[str] = None,
                      representative_tip_id: Optional[int] = None, size: int = 0) -> int:
        """Create a new cluster."""
        cursor = self.conn.execute(
            """INSERT INTO clusters (name, description, representative_tip_id, size)
               VALUES (?, ?, ?, ?)""",
            (name, description, representative_tip_id, size)
        )
        self.conn.commit()
        return cursor.lastrowid

    def update_cluster_size(self, cluster_id: int):
        """Update cluster size based on member count."""
        self.conn.execute(
            """UPDATE clusters SET size = (
                SELECT COUNT(*) FROM tips WHERE cluster_id = ?
               ) WHERE id = ?""",
            (cluster_id, cluster_id)
        )
        self.conn.commit()

    def get_cluster(self, cluster_id: int) -> Optional[Dict]:
        """Get cluster by ID."""
        cursor = self.conn.execute("SELECT * FROM clusters WHERE id = ?", (cluster_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all_clusters(self) -> List[Dict]:
        """Get all clusters."""
        cursor = self.conn.execute("SELECT * FROM clusters ORDER BY size DESC")
        return [dict(row) for row in cursor.fetchall()]

    # API usage tracking
    def log_api_usage(self, operation: str, model: str, prompt_tokens: int,
                     completion_tokens: int, cost_usd: float):
        """Log API usage for cost tracking."""
        total_tokens = prompt_tokens + completion_tokens
        self.conn.execute(
            """INSERT INTO api_usage (operation, model, prompt_tokens, completion_tokens,
               total_tokens, cost_usd) VALUES (?, ?, ?, ?, ?, ?)""",
            (operation, model, prompt_tokens, completion_tokens, total_tokens, cost_usd)
        )
        self.conn.commit()

    def get_total_cost(self) -> float:
        """Calculate total API cost."""
        cursor = self.conn.execute("SELECT SUM(cost_usd) as total FROM api_usage")
        result = cursor.fetchone()
        return result['total'] if result['total'] else 0.0

    # Export operations
    def export_tips_to_csv(self) -> List[Dict]:
        """Export tips with source metadata for CSV generation."""
        cursor = self.conn.execute("""
            SELECT
                t.id,
                t.original_text,
                t.normalized_form,
                t.tip_idea,
                t.insertion_strategy,
                t.insertion_form,
                t.category,
                t.cluster_id,
                t.is_duplicate,
                s.url as source_url,
                s.name as source_name,
                s.type as source_type,
                s.credibility_score
            FROM tips t
            JOIN sources s ON t.source_id = s.id
            WHERE t.is_duplicate = 0
            ORDER BY s.credibility_score DESC, t.id
        """)
        return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> Dict:
        """Get database statistics."""
        stats = {}

        # Source stats
        cursor = self.conn.execute("SELECT COUNT(*) as count FROM sources")
        stats['total_sources'] = cursor.fetchone()['count']

        cursor = self.conn.execute("SELECT COUNT(*) as count FROM sources WHERE status = 'success'")
        stats['successful_sources'] = cursor.fetchone()['count']

        # Tip stats
        cursor = self.conn.execute("SELECT COUNT(*) as count FROM tips")
        stats['total_tips'] = cursor.fetchone()['count']

        cursor = self.conn.execute("SELECT COUNT(*) as count FROM tips WHERE is_duplicate = 0")
        stats['unique_tips'] = cursor.fetchone()['count']

        cursor = self.conn.execute("SELECT COUNT(*) as count FROM tips WHERE is_duplicate = 1")
        stats['duplicate_tips'] = cursor.fetchone()['count']

        # Cluster stats
        cursor = self.conn.execute("SELECT COUNT(*) as count FROM clusters")
        stats['total_clusters'] = cursor.fetchone()['count']

        # Cost
        stats['total_cost_usd'] = self.get_total_cost()

        return stats
