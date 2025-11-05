# MVP Test Run Guide

## Configuration
- **6 sources total** (2 per category)
- YouTube: Anthropic, OpenAI
- Official: Anthropic Docs, OpenAI Docs
- Course: Learn Prompting, Prompting Guide AI

## Logging Added
All modules now have comprehensive logging:
- **Console output**: INFO level (user-friendly)
- **Log files**: DEBUG level (detailed) in `logs/` directory
- Log files named: `pipeline_YYYYMMDD_HHMMSS.log`

### What's Logged:
1. **Scraper**: URL fetching, cache hits, errors with source names
2. **Extractor**: API calls, token usage, costs, extraction results
3. **Deduplicator**: Lexical/semantic matches, duplicate IDs
4. **Clusterer**: Clustering progress, cluster creation
5. **Main Pipeline**: Overall progress, step completion, errors

### Error Tracking:
- Each error includes:
  - Module name (e.g., `src.scraper`)
  - Error type and message
  - Full stack trace (in log file only)
  - Context (which source, which step)

## Running the MVP Test

```bash
# Install dependencies first (if not done)
pip install -r requirements.txt

# Run the full pipeline
python main.py
```

## Expected Output

### Console:
```
============================================================
PHASE 1: TIP COLLECTION & CANONICALIZATION
============================================================
✓ Database initialized

------------------------------------------------------------
STEP 1: SCRAPING SOURCES
------------------------------------------------------------
Scraping: Anthropic Prompt Engineering Tutorial...
  ✓ Success (15234 characters)
Scraping: OpenAI Prompt Engineering...
  ✓ Success (12456 characters)
...
```

### Log File (logs/pipeline_*.log):
```
2025-01-04 10:30:15 - src.scraper - INFO - Starting to scrape 6 sources
2025-01-04 10:30:15 - src.scraper - INFO - [1/6] Scraping: Anthropic...
2025-01-04 10:30:15 - src.scraper - DEBUG - Scraping URL: https://...
...
```

## Expected Results

### Time:
- MVP run: **5-10 minutes** (6 sources vs 30)

### Cost:
- Extraction: ~$0.50-1.50 (6 sources)
- Embeddings: ~$0.01-0.05 (50-200 tips estimated)
- **Total: $0.50-2.00 USD**

### Output Files:
1. `judge.db` - SQLite database
2. `outputs/tips_export_*.csv` - Extracted tips
3. `outputs/sources_export_*.csv` - Source metadata
4. `outputs/clusters_export_*.csv` - Tip clusters
5. `logs/pipeline_*.log` - Detailed execution log

## Debugging with Logs

### If scraping fails:
```bash
grep "ERROR.*scraper" logs/pipeline_*.log
```

### If extraction fails:
```bash
grep "ERROR.*extractor" logs/pipeline_*.log
```

### View API costs:
```bash
grep "API usage" logs/pipeline_*.log
```

### View all errors:
```bash
grep "ERROR" logs/pipeline_*.log
```

## What to Check After Run

1. **Log file**: Review `logs/pipeline_*.log` for any errors
2. **Sources CSV**: Verify all 6 sources scraped successfully
3. **Tips CSV**: Check quality of extraction and normalization
4. **Console output**: Look for any warnings or failures

## Next Steps After MVP Validation

1. Uncomment remaining 24 sources in `config.py`
2. Run full pipeline: `python main.py`
3. Review logs for any source-specific issues
4. Proceed to Phase 2 when data quality looks good

## Troubleshooting

### Issue: Import errors
```bash
pip install -r requirements.txt
```

### Issue: OpenAI API errors
- Check `.env` file has valid API key
- Check API quota/billing on OpenAI dashboard

### Issue: Permission errors on logs/
```bash
chmod 755 logs
```

### Issue: Database locked
```bash
rm judge.db  # Delete and rerun
```
