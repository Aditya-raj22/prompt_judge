"""Two-stage deduplication: lexical then semantic."""

import re
from typing import List, Dict, Set, Tuple
from difflib import SequenceMatcher
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import config
from src.extractor import TipExtractor
from src.logger import get_logger

logger = get_logger(__name__)


class Deduplicator:
    """Handles tip deduplication using lexical and semantic approaches."""

    def __init__(self):
        """Initialize deduplicator."""
        self.extractor = TipExtractor()

    def deduplicate_tips(self, db) -> Dict[str, int]:
        """
        Run two-stage deduplication on all tips.

        Args:
            db: Database instance

        Returns:
            Dict with deduplication statistics
        """
        logger.info("Starting deduplication process")
        print("\n=== Starting Deduplication ===")

        # Get all tips (excluding already marked duplicates)
        tips = db.get_all_tips(exclude_duplicates=True)
        logger.info(f"Processing {len(tips)} tips for deduplication")
        print(f"Processing {len(tips)} tips...")

        # Stage 1: Lexical deduplication (fast, free)
        logger.info("Stage 1: Lexical deduplication")
        print("\nStage 1: Lexical deduplication...")
        lexical_duplicates = self._lexical_dedupe(tips)
        logger.info(f"Found {len(lexical_duplicates)} lexical duplicates")
        print(f"  Found {len(lexical_duplicates)} lexical duplicates")

        # Mark lexical duplicates in DB
        for duplicate_id, original_id in lexical_duplicates:
            db.mark_duplicate(duplicate_id, original_id)
            logger.debug(f"Marked tip {duplicate_id} as duplicate of {original_id}")

        # Stage 2: Semantic deduplication (slower, costs money)
        logger.info("Stage 2: Semantic deduplication")
        print("\nStage 2: Semantic deduplication...")

        # Get remaining unique tips
        remaining_tips = [t for t in tips if t['id'] not in {d[0] for d in lexical_duplicates}]
        logger.info(f"Processing {len(remaining_tips)} remaining tips for semantic deduplication")
        print(f"  Processing {len(remaining_tips)} remaining tips...")

        if len(remaining_tips) > 1:
            semantic_duplicates = self._semantic_dedupe(remaining_tips, db)
            logger.info(f"Found {len(semantic_duplicates)} semantic duplicates")
            print(f"  Found {len(semantic_duplicates)} semantic duplicates")

            # Mark semantic duplicates in DB
            for duplicate_id, original_id in semantic_duplicates:
                db.mark_duplicate(duplicate_id, original_id)
                logger.debug(f"Marked tip {duplicate_id} as semantic duplicate of {original_id}")
        else:
            semantic_duplicates = []
            logger.info("Not enough tips for semantic deduplication")

        stats = {
            "total_tips": len(tips),
            "lexical_duplicates": len(lexical_duplicates),
            "semantic_duplicates": len(semantic_duplicates),
            "unique_tips": len(tips) - len(lexical_duplicates) - len(semantic_duplicates)
        }

        logger.info(f"Deduplication complete: {stats['unique_tips']} unique tips from {stats['total_tips']} total")
        return stats

    def _lexical_dedupe(self, tips: List[Dict]) -> List[Tuple[int, int]]:
        """
        Find duplicates using tip_idea + insertion_strategy.

        Strategy: Tips with same idea AND same strategy are duplicates.
        Tips with same idea but different strategies are unique.

        Returns:
            List of (duplicate_id, original_id) tuples
        """
        duplicates = []
        seen_combinations = {}  # (tip_idea, insertion_strategy) -> tip_id

        # First pass: group by tip_idea + strategy
        for tip in tips:
            tip_idea = tip.get('tip_idea', '').lower().strip()
            strategy = tip.get('insertion_strategy', '').lower().strip()

            if not tip_idea:
                # If no tip_idea, fall back to text similarity
                continue

            key = (tip_idea, strategy)

            if key in seen_combinations:
                # This is a duplicate - same idea, same strategy
                original_id = seen_combinations[key]
                duplicates.append((tip['id'], original_id))
                logger.debug(f"Tip {tip['id']} is duplicate of {original_id} (idea: {tip_idea}, strategy: {strategy})")
            else:
                seen_combinations[key] = tip['id']

        # Second pass: text-based deduplication for tips without tip_idea
        normalized_texts = {}
        for tip in tips:
            if tip.get('tip_idea'):
                continue  # Already handled

            # Skip if already marked as duplicate
            if any(tip['id'] == dup[0] for dup in duplicates):
                continue

            normalized = self._normalize_text(tip['normalized_form'])

            # Check for exact match after normalization
            if normalized in normalized_texts:
                original_id = normalized_texts[normalized]
                duplicates.append((tip['id'], original_id))
            else:
                # Check for high similarity with existing tips
                is_duplicate = False
                for existing_norm, existing_id in normalized_texts.items():
                    similarity = self._string_similarity(normalized, existing_norm)
                    if similarity >= config.LEXICAL_SIMILARITY_THRESHOLD:
                        duplicates.append((tip['id'], existing_id))
                        is_duplicate = True
                        break

                if not is_duplicate:
                    normalized_texts[normalized] = tip['id']

        return duplicates

    def _semantic_dedupe(self, tips: List[Dict], db) -> List[Tuple[int, int]]:
        """
        Find semantic duplicates using embeddings.

        Returns:
            List of (duplicate_id, original_id) tuples
        """
        duplicates = []

        # Get or create embeddings
        tip_ids = [t['id'] for t in tips]
        embeddings = self._get_embeddings_for_tips(tips, db)

        # Convert to numpy array for efficient computation
        embedding_matrix = np.array(embeddings)

        # Compute cosine similarity matrix
        similarity_matrix = cosine_similarity(embedding_matrix)

        # Find duplicates (similarity above threshold, excluding self-comparison)
        seen = set()
        for i in range(len(tips)):
            if tip_ids[i] in seen:
                continue

            for j in range(i + 1, len(tips)):
                if tip_ids[j] in seen:
                    continue

                similarity = similarity_matrix[i][j]
                if similarity >= config.SEMANTIC_SIMILARITY_THRESHOLD:
                    # Mark the later one as duplicate of the earlier one
                    duplicates.append((tip_ids[j], tip_ids[i]))
                    seen.add(tip_ids[j])

        return duplicates

    def _get_embeddings_for_tips(self, tips: List[Dict], db) -> List[List[float]]:
        """Get or generate embeddings for tips."""
        embeddings = []
        tips_to_embed = []
        tips_to_embed_ids = []

        for tip in tips:
            # Check if embedding exists in DB
            existing_embedding = db.get_embedding(tip['id'])
            if existing_embedding:
                embeddings.append(existing_embedding)
            else:
                embeddings.append(None)
                tips_to_embed.append(tip['normalized_form'])
                tips_to_embed_ids.append(tip['id'])

        # Generate missing embeddings
        if tips_to_embed:
            print(f"  Generating {len(tips_to_embed)} embeddings...")
            new_embeddings = self.extractor.get_embeddings(tips_to_embed)

            # Store in DB and update list
            for tip_id, embedding in zip(tips_to_embed_ids, new_embeddings):
                db.insert_embedding(tip_id, embedding)

                # Update embeddings list
                for i, tip in enumerate(tips):
                    if tip['id'] == tip_id:
                        embeddings[i] = embedding
                        break

            # Log embedding cost
            avg_chars = sum(len(t) for t in tips_to_embed) / len(tips_to_embed)
            cost = self.extractor.get_embedding_cost(len(tips_to_embed), avg_chars)
            db.log_api_usage(
                operation='embedding',
                model=config.OPENAI_EMBEDDING_MODEL,
                prompt_tokens=int(len(tips_to_embed) * avg_chars / 4),
                completion_tokens=0,
                cost_usd=cost
            )

        return embeddings

    def _normalize_text(self, text: str) -> str:
        """Normalize text for lexical comparison."""
        # Lowercase
        text = text.lower()
        # Remove punctuation
        text = re.sub(r'[^\w\s]', '', text)
        # Collapse whitespace
        text = ' '.join(text.split())
        return text

    def _string_similarity(self, s1: str, s2: str) -> float:
        """Calculate similarity ratio between two strings."""
        return SequenceMatcher(None, s1, s2).ratio()
