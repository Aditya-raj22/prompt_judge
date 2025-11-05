## Version 1.0.0

Definitions:
Task: Broad category: 
“coding,” “writing,” “learning,” “advice” 
Use Case: A subset of a Task. A narrower slice where “good output” looks similar:
Task = “coding”: use case = “fix a Python bug”
Task = “writing”: use case = “tighten essays for clarity but preserve tone”
Tip: An atomic idea intended to improve a prompt (straight from source)
“Ask for chain-of-thought but hide reasoning” 
“Specify audience and tone explicitly.” 
Draft Schema below:
{
  "id": "...",
  "form": "Ask the model to explain its reasoning step by step, but only show the final answer to the user.",
  "insertion_strategy": "prepend|append|wrap|translate",
  "applicable_sections": ["system", "user", "assistant"],
  "expected_effects": ["reasoning_depth_up", "hallucinations_down"],
  "category": "reasoning",
  "cluster_id": "chain_of_thought"
}

Tip Idea: The core idea of a tip regardless of framing (used as toggle)
“Role playing”
“Ask for questions before beginning task”
Tip Cluster: Group of related tip ideas (used as label)
“structure & formatting,”
“ hallucination control”
Experimental unit: One (prompt, tip configuration, model) → one output → one score.


Phase 1: Tip Collection & Canonicalization
Scrape + ingest (Deliverable - human readable excel of {source link, tip} also {source link, credibility score based on url domain}
Official sources (LLM providers, big tech)
Curated sources (Prompt Engineering Guide, PromptHero, arXiv, Medium, GitHub repos).
Niche sources (Linkedin, Youtube, X)
Parse and normalize: 
split each into “Tips” i.e. one change you can toggle on/off in a prompt
rewrite as “Do X…” (Deliverable {original tip, normalized rule, tip instance})
Separate rules from examples 


Layer -->  Purpose --> Technique --> Output 
Lexical segmentation --> Chop text into usable chunks --> newline, bullets, markdown headers --> "candidate tip blocks"
Heuristic filtering --> Tag blocks as rule/example --> imperative cues, e.g.-markers --> labeled tips
Contextual pairing --> Link examples to nearest rule --> position adjacency --> linked groups
LLM refinement (Gpt 5) --> Resolve when Heuristic and Contextual don’t agree --> "Classify each sentence as Rule / Example / Context" --> high-confidence data
Normalization --> Rewrite rules into imperative form --> simple grammar rephrasing --> clean atomic tips


Embed + dedupe: use text embeddings (text-embedding-3-large) → cluster similar tips
Cheap lexical dedupe (exact/near-exact string matching: lowercased, stripped punctuation)
Semantic dedupe using embeddings + cosine similarity
For each deduped tip: 
find its nearest neighbors to group Ideas. 
Use those graphs + a simple clustering algorithm (or manual sweep) to define Clusters
Transform tip ideas: 
Classify by insertion strategy: "prepend|append|transform|duplicate".
Rephrase into that exact insertion.
Store next to tip idea
Store relevant metadata: source, date, tip text, category (style/structure/meta), token cost

Phase 2: Tip Classification (Routing Layer)
Define task feature vectors for multi-dimensional matching

Domain (14 task types):
{
  code_generation,           # Writing new code from scratch
  code_debug_fix,           # Debugging and fixing existing code
  math_quant,               # Mathematical and quantitative problems
  data_analysis,            # Data processing and analysis
  research_synthesis,       # Research and information synthesis
  longform_writing,         # Long-form content (articles, essays, stories)
  shortform_copy_ux,        # Short copy, UX text, microcopy
  creative_brainstorming,   # Creative ideation, naming, concepts
  learning_tutoring,        # Educational content and tutoring
  advice_decision_support,  # Advisory and decision-making help
  planning_structuring,     # Planning and organization
  summarization_extraction, # Summarizing and extracting key information
  qa_information_retrieval, # Question-answering and fact retrieval
  technical_documentation   # Technical docs and specifications
}

Feature Vectors (for n-dimensional space):
Reasoning: {low, medium, high}        # Depth of logical reasoning required
Creativity: {low, medium, high}       # Need for creative/novel thinking
Factual stakes: {low, medium, high}   # Importance of factual accuracy
Length/complexity: {short, long, multi-step}  # Output length and complexity

Classification Strategy:
1. For each tip: Classify applicable domains + feature requirements
2. Store as bit vectors for fast matching
3. For user prompts: Classify same dimensions
4. Match tips to prompts by coordinate proximity in n-dimensional space

Deliverable:
A routing database where:
- Each tip has domain applicability scores (0-1 per domain)
- Each tip has feature vector requirements
- Query by (domain, reasoning, creativity, stakes, complexity) → ranked tips
- Return tips with insertion_form ready to use


