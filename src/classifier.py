"""Phase 2: Smart hybrid tip classification using embeddings + LLM."""

import json
import numpy as np
from typing import Dict, List
from sklearn.metrics.pairwise import cosine_similarity
from openai import OpenAI
from dotenv import load_dotenv
import config
from src.logger import get_logger
from src.extractor import TipExtractor

load_dotenv()
logger = get_logger(__name__)

# Domain archetype descriptions for embedding matching
DOMAIN_ARCHETYPES = {
    "code_generation": "Writing new code from scratch, implementing algorithms, creating functions and classes",
    "code_debug_fix": "Debugging code, fixing bugs, troubleshooting errors, code review",
    "math_quant": "Mathematical problems, quantitative analysis, calculations, formulas",
    "data_analysis": "Analyzing data, statistics, data processing, interpreting results",
    "research_synthesis": "Research, information gathering, synthesizing sources, literature review",
    "longform_writing": "Essays, articles, blog posts, stories, long-form content creation",
    "shortform_copy_ux": "Short copy, UX text, microcopy, buttons, labels, headlines",
    "creative_brainstorming": "Creative ideation, brainstorming, naming, concept generation",
    "learning_tutoring": "Teaching, tutoring, educational content, explaining concepts",
    "advice_decision_support": "Giving advice, decision-making, recommendations, guidance",
    "planning_structuring": "Planning, organizing, structuring, project management",
    "summarization_extraction": "Summarizing text, extracting key points, condensing information",
    "qa_information_retrieval": "Answering questions, fact retrieval, information lookup",
    "technical_documentation": "Technical docs, API docs, specifications, technical writing"
}


class TipClassifier:
    """Hybrid classifier: embeddings for domains, LLM for features."""

    def __init__(self):
        self.client = OpenAI()
        self.extractor = TipExtractor()
        self.domain_embeddings = None

    def _get_domain_embeddings(self) -> Dict[str, List[float]]:
        """Get embeddings for domain archetypes (once)."""
        if self.domain_embeddings:
            return self.domain_embeddings

        logger.info("Generating domain archetype embeddings...")
        texts = list(DOMAIN_ARCHETYPES.values())
        embeddings = self.extractor.get_embeddings(texts)

        self.domain_embeddings = {
            domain: embeddings[i]
            for i, domain in enumerate(DOMAIN_ARCHETYPES.keys())
        }
        logger.info(f"Generated {len(self.domain_embeddings)} domain embeddings")
        return self.domain_embeddings

    def classify_domains_via_embeddings(self, tip_embedding: List[float]) -> Dict[str, float]:
        """Match tip to domains using cosine similarity."""
        domain_embs = self._get_domain_embeddings()
        tip_emb = np.array(tip_embedding).reshape(1, -1)

        scores = {}
        for domain, domain_emb in domain_embs.items():
            domain_emb_arr = np.array(domain_emb).reshape(1, -1)
            similarity = cosine_similarity(tip_emb, domain_emb_arr)[0][0]
            # Convert similarity [-1,1] to score [0,1], with threshold
            score = max(0, (similarity + 1) / 2)  # Normalize to 0-1
            scores[domain] = round(float(score), 3)

        return scores

    def classify_features_via_llm(self, tip: Dict) -> Dict[str, str]:
        """Use LLM for feature classification (cheap, focused prompt)."""
        prompt = f"""Classify feature requirements for this prompting tip:

"{tip['normalized_form']}"

Features (choose one for each):
- reasoning: low/medium/high/any
- creativity: low/medium/high/any
- factual_stakes: low/medium/high/any
- complexity: short/long/multi-step/any

JSON: {{"reasoning": "...", "creativity": "...", "factual_stakes": "...", "complexity": "..."}}"""

        response = self.client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=100,
            response_format={"type": "json_object"}
        )

        result = json.loads(response.choices[0].message.content)
        result['_usage'] = response.usage
        return result

    def classify_all_tips(self, db) -> Dict:
        """Hybrid classification: embeddings for domains, LLM for features."""
        logger.info("Starting smart hybrid classification")
        tips = db.get_all_tips(exclude_duplicates=True)
        logger.info(f"Classifying {len(tips)} tips")

        # Get domain embeddings once
        self._get_domain_embeddings()

        stats = {"classified": 0, "total_cost": 0.0}

        for idx, tip in enumerate(tips, 1):
            logger.info(f"[{idx}/{len(tips)}] Classifying tip {tip['id']}: {tip.get('tip_idea', 'N/A')}")

            try:
                # Get existing embedding (from Phase 1)
                tip_embedding = db.get_embedding(tip['id'])
                if not tip_embedding:
                    logger.warning(f"No embedding for tip {tip['id']}, skipping")
                    continue

                # Fast: Domain classification via embeddings
                domain_scores = self.classify_domains_via_embeddings(tip_embedding)

                # Cheap: Feature classification via LLM
                features = self.classify_features_via_llm(tip)

                # Store
                self._store_classification(db, tip['id'], domain_scores, features)

                # Log cost (only LLM call)
                usage = features.pop('_usage')
                cost = (usage.prompt_tokens * 2.50 / 1_000_000 +
                       usage.completion_tokens * 10.00 / 1_000_000)
                db.log_api_usage('classification', config.OPENAI_MODEL,
                               usage.prompt_tokens, usage.completion_tokens, cost)

                stats['total_cost'] += cost
                stats['classified'] += 1

            except Exception as e:
                logger.error(f"Failed to classify tip {tip['id']}: {e}", exc_info=True)

        logger.info(f"Classification complete: {stats['classified']} tips, ${stats['total_cost']:.4f}")
        return stats

    def _store_classification(self, db, tip_id: int, domains: Dict, features: Dict):
        """Store classification in database."""
        cols = ['tip_id'] + config.DOMAINS + list(config.FEATURE_LEVELS.keys())
        vals = ([tip_id] +
                [domains.get(d, 0) for d in config.DOMAINS] +
                [features.get(f, 'any') for f in config.FEATURE_LEVELS.keys()])

        placeholders = ','.join(['?'] * len(cols))
        db.conn.execute(
            f"INSERT OR REPLACE INTO tip_classifications ({','.join(cols)}) VALUES ({placeholders})",
            vals
        )
        db.conn.commit()


def classify_all(db):
    """Classify all tips - called from main pipeline."""
    classifier = TipClassifier()
    return classifier.classify_all_tips(db)
