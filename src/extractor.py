"""LLM-based tip extraction and normalization."""

import json
import os
from typing import List, Dict
from openai import OpenAI
from dotenv import load_dotenv
import config
from src.logger import get_logger

# Load environment variables
load_dotenv()

logger = get_logger(__name__)


class TipExtractor:
    """Extracts and normalizes prompting tips using GPT-4o."""

    def __init__(self):
        """Initialize OpenAI client."""
        logger.debug("Initializing TipExtractor")
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key or api_key == 'your_openai_api_key_here':
            logger.error("OPENAI_API_KEY not set in .env file")
            raise ValueError("Please set OPENAI_API_KEY in .env file")

        self.client = OpenAI(api_key=api_key)
        self.model = config.OPENAI_MODEL
        logger.info(f"TipExtractor initialized with model: {self.model}")

    def extract_and_normalize(self, content: str, source_name: str) -> Dict:
        """
        Extract atomic tips from content and normalize them in one LLM call.

        Returns:
            Dict with keys: tips (List[Dict]), usage (Dict), cost (float)
        """
        logger.info(f"Extracting tips from: {source_name}")
        logger.debug(f"Content length: {len(content)} characters")

        prompt = self._build_extraction_prompt(content, source_name)

        try:
            logger.debug(f"Sending extraction request to OpenAI API (model: {self.model})")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at analyzing prompting guides and extracting actionable tips. You output only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=config.OPENAI_MAX_TOKENS,
                response_format={"type": "json_object"}
            )

            # Parse response
            result = json.loads(response.choices[0].message.content)
            tips = result.get('tips', [])
            logger.info(f"Extracted {len(tips)} tips from {source_name}")

            # Calculate cost (GPT-4o pricing: $2.50/1M input, $10/1M output)
            usage = response.usage
            cost = (usage.prompt_tokens * 2.50 / 1_000_000 +
                   usage.completion_tokens * 10.00 / 1_000_000)

            logger.debug(f"API usage: {usage.prompt_tokens} prompt + {usage.completion_tokens} completion = {usage.total_tokens} tokens (${cost:.4f})")

            return {
                "tips": tips,
                "usage": {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens
                },
                "cost": cost
            }

        except Exception as e:
            logger.error(f"Error extracting tips from {source_name}: {e}", exc_info=True)
            return {"tips": [], "usage": {}, "cost": 0.0}

    def _build_extraction_prompt(self, content: str, source_name: str) -> str:
        """Build the prompt for tip extraction and normalization."""
        return f"""Extract ALL atomic prompting tips from the following content.

Source: {source_name}

Content:
{content[:20000]}  # Limit to ~20k chars to stay within context

Instructions:
1. Extract EVERY distinct prompting tip or technique mentioned
2. Each tip should be atomic (one actionable idea)
3. Identify the core idea/concept (2-4 word identifier like "chain-of-thought" or "few-shot-examples")
4. Normalize each tip into imperative form ("Do X...")
5. Generate ready-to-use insertion text that can be directly added to a prompt
6. Classify the insertion strategy for how this tip would be applied
7. Categorize the tip's purpose

Output JSON format:
{{
  "tips": [
    {{
      "original_text": "exact quote from source",
      "tip_idea": "short-identifier-for-core-concept",
      "normalized_form": "Clear imperative instruction (e.g., 'Ask the model to explain its reasoning step-by-step')",
      "insertion_strategy": "prepend|append|wrap|transform",
      "insertion_form": "Ready-to-use text that can be directly inserted (e.g., 'Please explain your reasoning step-by-step before providing your final answer.')",
      "category": "reasoning|structure|style|context|examples|meta"
    }}
  ]
}}

Insertion strategy definitions:
- prepend: Add instruction before user's prompt
- append: Add instruction after user's prompt
- wrap: Add instruction that wraps/frames the entire prompt
- transform: Modify how the prompt is written (not additive)

Insertion form guidelines:
- For prepend/append: Write complete, polite instructions ready to add
- For wrap: Provide a template with {{USER_PROMPT}} placeholder
- For transform: Provide guidance on how to rewrite (e.g., "Rewrite as a question")
- Use natural, conversational language
- Be specific and actionable

Tip idea guidelines:
- Use lowercase with hyphens (e.g., "chain-of-thought", "role-assignment")
- Capture the CORE concept, not the specific phrasing
- Multiple tips can share the same idea if they implement it differently

Categories:
- reasoning: Tips about thinking, chain-of-thought, step-by-step
- structure: Tips about formatting, organization, templates
- style: Tips about tone, voice, formality
- context: Tips about providing background, examples, constraints
- examples: Tips about few-shot learning, demonstrations
- meta: Tips about prompt iteration, testing, evaluation

Be thorough - extract every tip, even if similar to others. Do not skip tips."""

    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Get embeddings for texts using OpenAI's embedding model.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        # Process in batches of 100 to avoid rate limits
        batch_size = 100
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]

            response = self.client.embeddings.create(
                model=config.OPENAI_EMBEDDING_MODEL,
                input=batch
            )

            embeddings = [item.embedding for item in response.data]
            all_embeddings.extend(embeddings)

        return all_embeddings

    def get_embedding_cost(self, num_texts: int, avg_chars: int) -> float:
        """
        Estimate embedding cost.

        text-embedding-3-large pricing: $0.13/1M tokens
        Rough estimate: 1 token ≈ 4 characters
        """
        estimated_tokens = (num_texts * avg_chars) / 4
        cost = estimated_tokens * 0.13 / 1_000_000
        return cost


def extract_from_all_sources(db) -> Dict[str, any]:
    """
    Extract tips from all successfully scraped sources.

    Args:
        db: Database instance

    Returns:
        Dict with statistics
    """
    logger.info("Starting tip extraction from all sources")
    extractor = TipExtractor()
    sources = db.get_all_sources()

    # Count sources to process
    sources_to_process = [s for s in sources if s['status'] == 'success' and s['raw_content']]
    logger.info(f"Found {len(sources_to_process)} sources to process")

    stats = {
        "sources_processed": 0,
        "tips_extracted": 0,
        "total_cost": 0.0
    }

    for idx, source in enumerate(sources, 1):
        if source['status'] != 'success' or not source['raw_content']:
            logger.debug(f"Skipping source {source['name']} (status: {source['status']})")
            continue

        logger.info(f"[{idx}/{len(sources)}] Extracting from: {source['name']}")
        print(f"\nExtracting from: {source['name']}...")

        try:
            result = extractor.extract_and_normalize(
                source['raw_content'],
                source['name']
            )

            # Store tips in database
            tips_inserted = 0
            for tip in result['tips']:
                db.insert_tip(
                    source_id=source['id'],
                    original_text=tip['original_text'],
                    normalized_form=tip['normalized_form'],
                    tip_idea=tip.get('tip_idea'),
                    insertion_strategy=tip.get('insertion_strategy'),
                    insertion_form=tip.get('insertion_form'),
                    category=tip.get('category')
                )
                tips_inserted += 1

            logger.debug(f"Inserted {tips_inserted} tips into database")

            # Log API usage
            if result['usage']:
                db.log_api_usage(
                    operation='extraction',
                    model=config.OPENAI_MODEL,
                    prompt_tokens=result['usage']['prompt_tokens'],
                    completion_tokens=result['usage']['completion_tokens'],
                    cost_usd=result['cost']
                )

            stats['sources_processed'] += 1
            stats['tips_extracted'] += len(result['tips'])
            stats['total_cost'] += result['cost']

            logger.info(f"✓ Extracted {len(result['tips'])} tips (${result['cost']:.4f})")
            print(f"  Extracted {len(result['tips'])} tips (${result['cost']:.4f})")

        except Exception as e:
            logger.error(f"Failed to extract tips from {source['name']}: {e}", exc_info=True)
            print(f"  ✗ Extraction failed: {e}")

    logger.info(f"Extraction complete: {stats['sources_processed']} sources, {stats['tips_extracted']} tips, ${stats['total_cost']:.4f}")
    return stats
