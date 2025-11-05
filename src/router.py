"""Phase 2: Query interface for routing tips to prompts."""

from typing import Dict, List
import config
from src.logger import get_logger

logger = get_logger(__name__)


class TipRouter:
    """Routes tips to user prompts based on multi-dimensional matching."""

    def __init__(self, db):
        self.db = db

    def query_tips(self, domain: str, reasoning: str = 'any',
                   creativity: str = 'any', factual_stakes: str = 'any',
                   complexity: str = 'any', min_score: float = 0.3,
                   limit: int = 10) -> List[Dict]:
        """
        Query tips matching user prompt characteristics.

        Args:
            domain: Primary domain (e.g., 'code_generation')
            reasoning/creativity/factual_stakes/complexity: Feature requirements
            min_score: Minimum domain score threshold (0-1)
            limit: Max tips to return

        Returns:
            List of matching tips with scores
        """
        logger.info(f"Querying tips for: domain={domain}, features=({reasoning}/{creativity}/{factual_stakes}/{complexity})")

        # Build SQL query
        query = f"""
            SELECT
                t.id, t.tip_idea, t.normalized_form, t.insertion_form,
                t.insertion_strategy, t.category,
                c.{domain} as domain_score,
                c.reasoning, c.creativity, c.factual_stakes, c.complexity
            FROM tips t
            JOIN tip_classifications c ON t.id = c.tip_id
            WHERE t.is_duplicate = 0
              AND c.{domain} >= ?
              AND (c.reasoning = ? OR c.reasoning = 'any' OR ? = 'any')
              AND (c.creativity = ? OR c.creativity = 'any' OR ? = 'any')
              AND (c.factual_stakes = ? OR c.factual_stakes = 'any' OR ? = 'any')
              AND (c.complexity = ? OR c.complexity = 'any' OR ? = 'any')
            ORDER BY c.{domain} DESC
            LIMIT ?
        """

        cursor = self.db.conn.execute(query, (
            min_score,
            reasoning, reasoning,
            creativity, creativity,
            factual_stakes, factual_stakes,
            complexity, complexity,
            limit
        ))

        tips = [dict(row) for row in cursor.fetchall()]
        logger.info(f"Found {len(tips)} matching tips")
        return tips

    def query_multi_domain(self, domains: List[str], **kwargs) -> List[Dict]:
        """Query tips across multiple domains."""
        all_tips = []
        for domain in domains:
            tips = self.query_tips(domain, **kwargs)
            all_tips.extend(tips)

        # Dedupe and sort by score
        seen = set()
        unique_tips = []
        for tip in sorted(all_tips, key=lambda x: x['domain_score'], reverse=True):
            if tip['id'] not in seen:
                seen.add(tip['id'])
                unique_tips.append(tip)

        return unique_tips[:kwargs.get('limit', 10)]

    def get_all_domains_for_tip(self, tip_id: int) -> Dict[str, float]:
        """Get domain scores for a specific tip."""
        query = f"""
            SELECT {', '.join(config.DOMAINS)}
            FROM tip_classifications
            WHERE tip_id = ?
        """
        cursor = self.db.conn.execute(query, (tip_id,))
        row = cursor.fetchone()

        if row:
            return {domain: row[domain] for domain in config.DOMAINS}
        return {}


def create_router(db):
    """Factory function to create router."""
    return TipRouter(db)
