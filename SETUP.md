# Prompt Tip Collection System - Setup Guide

This guide will help you set up and run Phase 1 of the prompt tip collection system.

## Prerequisites

- Python 3.8 or higher
- OpenAI API key
- Internet connection for scraping

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up OpenAI API Key

Edit the `.env` file and add your OpenAI API key:

```bash
OPENAI_API_KEY=sk-your-actual-api-key-here
```

Get your API key from: https://platform.openai.com/api-keys

## Running Phase 1

### Full Pipeline (Recommended for first run)

Run the complete pipeline: scraping → extraction → deduplication → clustering → export

```bash
python main.py
```

This will:
1. Scrape content from all 30 sources (YouTube + web)
2. Extract and normalize tips using GPT-4o
3. Deduplicate tips (lexical + semantic)
4. Cluster similar tips together
5. Export results to CSV files in `outputs/` directory

**Expected runtime:** 20-40 minutes (depending on API speed)
**Expected cost:** $5-15 USD (varies based on content length)

### Skip Already Completed Steps

If you want to re-run only certain steps:

```bash
# Skip scraping (use cached content)
python main.py --skip-scraping

# Skip both scraping and extraction
python main.py --skip-scraping --skip-extraction

# Just export existing data to CSV
python main.py --export-only

# Show statistics only
python main.py --stats
```

## Output Files

After running, you'll find these files:

### 1. Database: `judge.db`
- SQLite database with all data
- Can be opened with any SQLite viewer (e.g., DB Browser for SQLite)

### 2. CSV Exports in `outputs/`:
- `tips_export_YYYYMMDD_HHMMSS.csv` - All unique tips with metadata
- `sources_export_YYYYMMDD_HHMMSS.csv` - Source metadata and scraping status
- `clusters_export_YYYYMMDD_HHMMSS.csv` - Tip clusters

### 3. Cache in `cache/`:
- Scraped content (prevents re-scraping during development)
- Stored as `.txt` files with MD5-hashed filenames

## CSV File Formats

### Tips Export
Columns:
- `tip_id` - Unique identifier
- `original_text` - Exact quote from source
- `normalized_form` - Imperative form ("Do X...")
- `insertion_strategy` - How to apply: prepend/append/wrap/transform
- `category` - reasoning/structure/style/context/examples/meta
- `cluster_id` - Which cluster this tip belongs to
- `source_name` - Source name
- `source_url` - Source URL
- `source_type` - youtube/official/course
- `credibility_score` - 10 (official) / 8 (course) / 6 (youtube)

### Sources Export
Columns:
- `source_id` - Unique identifier
- `name` - Source name
- `url` - Source URL
- `type` - youtube/official/course
- `credibility_score` - Quality score
- `status` - success/failed
- `error_message` - If failed, reason why
- `content_length` - Characters scraped
- `scraped_at` - Timestamp

### Clusters Export
Columns:
- `cluster_id` - Unique identifier
- `name` - Cluster name (category + snippet)
- `description` - Brief description
- `size` - Number of tips in cluster
- `representative_tip_id` - Most central tip
- `representative_text` - Text of representative tip

## Cost Tracking

The system tracks all API costs in the `api_usage` table. View costs with:

```bash
python main.py --stats
```

Typical costs:
- Extraction (GPT-4o): $0.10-0.30 per source
- Embeddings (text-embedding-3-large): $0.001-0.005 per tip
- **Total Phase 1: $5-15 USD** for 30 sources

## Troubleshooting

### Issue: "Please set OPENAI_API_KEY in .env file"
- **Solution:** Edit `.env` file and add your actual API key

### Issue: YouTube video unavailable
- **Solution:** Check if video has captions/transcript enabled
- The system will skip and log the error, continuing with other sources

### Issue: Website scraping fails (403/404)
- **Solution:** The system will skip and log the error
- Some sites may block automated scraping
- Check `sources_export.csv` to see which sources failed

### Issue: "Rate limit exceeded" from OpenAI
- **Solution:** Add delays or reduce batch size in config.py
- Wait a few minutes and re-run with `--skip-scraping`

## Next Steps

After Phase 1 completes:

1. **Review the CSV exports**
   - Check `tips_export_*.csv` for quality
   - Verify normalization makes sense
   - Review insertion strategies

2. **Validate the data**
   - Look for obvious errors or missing tips
   - Check if duplicates were properly detected
   - Review cluster groupings

3. **Manual cleanup (optional)**
   - Edit tips directly in CSV if needed
   - Re-import to database if necessary

4. **Proceed to Phase 2**
   - Task classification and routing
   - Build query interface
   - Add task-specific filtering

## Project Structure

```
judge/
├── .env                    # API keys (DO NOT COMMIT)
├── .gitignore             # Git ignore rules
├── requirements.txt       # Python dependencies
├── config.py              # Configuration and sources
├── schema.sql             # Database schema
├── main.py                # Main pipeline
├── SETUP.md              # This file
├── src/
│   ├── __init__.py
│   ├── database.py        # Database operations
│   ├── scraper.py         # Content scraping
│   ├── extractor.py       # LLM extraction/normalization
│   ├── deduplicator.py    # Deduplication logic
│   ├── clusterer.py       # Clustering
│   └── utils.py           # Exports and utilities
├── outputs/               # CSV exports
├── cache/                 # Scraped content cache
└── judge.db              # SQLite database (created on run)
```

## Support

For issues or questions:
- Check error messages in console output
- Review log entries in database
- Check the source CSV to identify problematic sources
