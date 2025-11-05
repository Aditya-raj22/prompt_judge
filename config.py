"""Configuration for prompt tip collection system."""

# Credibility scores by source type
CREDIBILITY_SCORES = {
    "official": 10,
    "course": 8,
    "youtube": 6
}

# Source definitions
# MVP Test: Using 2 sources per category (6 total)
SOURCES = [
    # YouTube AI Guides (2 active, 8 commented for MVP test)
    {
        "url": "https://www.youtube.com/watch?v=T9aRN5JkmL8",
        "name": "Anthropic Prompt Engineering Tutorial",
        "type": "youtube",
    },
    {
        "url": "https://www.youtube.com/watch?v=ahnGLM-RC1Y",
        "name": "OpenAI Prompt Engineering",
        "type": "youtube",
    },
    # {
    #     "url": "https://www.youtube.com/watch?v=1EkIT9kdfmo",
    #     "name": "Sam Witteveen - Advanced Prompt Engineering",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=hQhXUb7mUL0",
    #     "name": "Matt Wolfe - Prompt Engineering Guide",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=dOxUroR57xs",
    #     "name": "AI Explained - Prompting Techniques",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=pZsJbYIFCCw",
    #     "name": "AssemblyAI Prompt Engineering",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=bZQun8Y4L2A",
    #     "name": "David Shapiro - Prompt Patterns",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=jC4v5AS4RIM",
    #     "name": "All About AI - Prompting",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=EYjG6i53-xk",
    #     "name": "WorldofAI Prompt Tips",
    #     "type": "youtube",
    # },
    # {
    #     "url": "https://www.youtube.com/watch?v=GwhBH7ZLFsA",
    #     "name": "1littlecoder Prompt Engineering",
    #     "type": "youtube",
    # },

    # Official Chatbot Guides (2 active, 8 commented for MVP test)
    {
        "url": "https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview",
        "name": "Anthropic Prompt Engineering Guide",
        "type": "official",
    },
    {
        "url": "https://platform.openai.com/docs/guides/prompt-engineering",
        "name": "OpenAI Prompt Engineering Guide",
        "type": "official",
    },
    # {
    #     "url": "https://ai.google.dev/gemini-api/docs/prompting-intro",
    #     "name": "Google Gemini Prompting Guide",
    #     "type": "official",
    # },
    # {
    #     "url": "https://support.microsoft.com/en-us/topic/best-practices-for-copilot-prompts-5bc87a3e-9c1f-4e0c-9e5a-0b8c6a6c7b4e",
    #     "name": "Microsoft Copilot Best Practices",
    #     "type": "official",
    # },
    # {
    #     "url": "https://docs.cohere.com/docs/crafting-effective-prompts",
    #     "name": "Cohere Prompt Engineering",
    #     "type": "official",
    # },
    # {
    #     "url": "https://llama.meta.com/docs/how-to-guides/prompting",
    #     "name": "Meta Llama Prompting Guide",
    #     "type": "official",
    # },
    # {
    #     "url": "https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-engineering-guidelines.html",
    #     "name": "AWS Bedrock Prompt Engineering",
    #     "type": "official",
    # },
    # {
    #     "url": "https://docs.mistral.ai/guides/prompting_capabilities/",
    #     "name": "Mistral AI Documentation",
    #     "type": "official",
    # },
    # {
    #     "url": "https://docs.perplexity.ai/guides/prompting",
    #     "name": "Perplexity AI Guidelines",
    #     "type": "official",
    # },
    # {
    #     "url": "https://huggingface.co/docs/transformers/main/en/tasks/prompting",
    #     "name": "HuggingFace LLM Prompting",
    #     "type": "official",
    # },

    # Online Prompting Courses (2 active, 8 commented for MVP test)
    {
        "url": "https://learnprompting.org/docs/intro",
        "name": "Learn Prompting",
        "type": "course",
    },
    {
        "url": "https://www.promptingguide.ai/",
        "name": "Prompting Guide AI",
        "type": "course",
    },
    # {
    #     "url": "https://www.deeplearning.ai/short-courses/chatgpt-prompt-engineering-for-developers/",
    #     "name": "DeepLearning.AI Prompt Engineering",
    #     "type": "course",
    # },
    # {
    #     "url": "https://www.coursera.org/learn/prompt-engineering",
    #     "name": "Coursera Prompt Engineering",
    #     "type": "course",
    # },
    # {
    #     "url": "https://prompthero.com/academy",
    #     "name": "PromptHero Academy",
    #     "type": "course",
    # },
    # {
    #     "url": "https://github.com/f/awesome-chatgpt-prompts",
    #     "name": "Awesome ChatGPT Prompts",
    #     "type": "course",
    # },
    # {
    #     "url": "https://github.com/brexhq/prompt-engineering",
    #     "name": "Brex Prompt Engineering Guide",
    #     "type": "course",
    # },
    # {
    #     "url": "https://lilianweng.github.io/posts/2023-03-15-prompt-engineering/",
    #     "name": "Lil'Log Prompt Engineering",
    #     "type": "course",
    # },
    # {
    #     "url": "https://scale.com/blog/prompt-engineering-guide",
    #     "name": "Scale AI Prompt Engineering Guide",
    #     "type": "course",
    # },
    # {
    #     "url": "https://github.com/dair-ai/Prompt-Engineering-Guide",
    #     "name": "DAIR.AI Prompt Engineering Guide",
    #     "type": "course",
    # },
]

# Database configuration
DB_PATH = "judge.db"

# OpenAI configuration
OPENAI_MODEL = "gpt-4o"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-large"
OPENAI_MAX_TOKENS = 4096

# Deduplication thresholds
LEXICAL_SIMILARITY_THRESHOLD = 0.9  # For string matching
SEMANTIC_SIMILARITY_THRESHOLD = 0.85  # For embedding similarity

# Clustering parameters
MIN_CLUSTER_SIZE = 2
CLUSTER_SIMILARITY_THRESHOLD = 0.75

# Output paths
OUTPUT_DIR = "outputs"
CACHE_DIR = "cache"

# Phase 2: Task Classification Domains
DOMAINS = [
    "code_generation",
    "code_debug_fix",
    "math_quant",
    "data_analysis",
    "research_synthesis",
    "longform_writing",
    "shortform_copy_ux",
    "creative_brainstorming",
    "learning_tutoring",
    "advice_decision_support",
    "planning_structuring",
    "summarization_extraction",
    "qa_information_retrieval",
    "technical_documentation"
]

FEATURE_LEVELS = {
    "reasoning": ["low", "medium", "high", "any"],
    "creativity": ["low", "medium", "high", "any"],
    "factual_stakes": ["low", "medium", "high", "any"],
    "complexity": ["short", "long", "multi-step", "any"]
}
