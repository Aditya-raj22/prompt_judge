"""Main pipeline orchestrator for Phase 1: Tip Collection & Canonicalization."""

import sys
import argparse
from src.database import Database
from src.scraper import scrape_all_sources
from src.extractor import extract_from_all_sources
from src.deduplicator import Deduplicator
from src.clusterer import TipClusterer
from src.utils import export_to_csv, export_sources_to_csv, export_clusters_to_csv, print_stats
from src.logger import get_logger
import config

logger = get_logger(__name__)


def run_phase_1(skip_scraping: bool = False, skip_extraction: bool = False):
    """
    Run Phase 1 pipeline: scraping, extraction, deduplication, clustering.

    Args:
        skip_scraping: Skip scraping if sources already exist
        skip_extraction: Skip extraction if tips already exist
    """
    logger.info("="*60)
    logger.info("STARTING PHASE 1: TIP COLLECTION & CANONICALIZATION")
    logger.info("="*60)

    print("\n" + "="*60)
    print("PHASE 1: TIP COLLECTION & CANONICALIZATION")
    print("="*60)

    # Initialize database
    logger.info("Initializing database")
    db = Database()
    print("✓ Database initialized")
    logger.info("Database initialized successfully")

    try:
        # Step 1: Scrape sources
        if not skip_scraping:
            print("\n" + "-"*60)
            print("STEP 1: SCRAPING SOURCES")
            print("-"*60)
            scrape_stats = scrape_all_sources(config.SOURCES, db)
            print(f"\n✓ Scraping complete: {scrape_stats['success']} succeeded, {scrape_stats['failed']} failed")
        else:
            print("\n⊘ Skipping scraping (using cached data)")

        # Step 2: Extract and normalize tips
        if not skip_extraction:
            print("\n" + "-"*60)
            print("STEP 2: EXTRACTING & NORMALIZING TIPS")
            print("-"*60)
            extract_stats = extract_from_all_sources(db)
            print(f"\n✓ Extraction complete: {extract_stats['tips_extracted']} tips from {extract_stats['sources_processed']} sources")
            print(f"  Cost: ${extract_stats['total_cost']:.4f}")
        else:
            print("\n⊘ Skipping extraction (using existing tips)")

        # Step 3: Deduplicate tips
        print("\n" + "-"*60)
        print("STEP 3: DEDUPLICATING TIPS")
        print("-"*60)
        deduplicator = Deduplicator()
        dedupe_stats = deduplicator.deduplicate_tips(db)
        print(f"\n✓ Deduplication complete:")
        print(f"  Total tips: {dedupe_stats['total_tips']}")
        print(f"  Lexical duplicates: {dedupe_stats['lexical_duplicates']}")
        print(f"  Semantic duplicates: {dedupe_stats['semantic_duplicates']}")
        print(f"  Unique tips remaining: {dedupe_stats['unique_tips']}")

        # Step 4: Cluster tips
        print("\n" + "-"*60)
        print("STEP 4: CLUSTERING TIPS")
        print("-"*60)
        clusterer = TipClusterer()
        cluster_stats = clusterer.cluster_tips(db)
        print(f"\n✓ Clustering complete:")
        print(f"  Clusters created: {cluster_stats['clusters_created']}")
        print(f"  Tips clustered: {cluster_stats['tips_clustered']}")

        # Step 5: Export results
        print("\n" + "-"*60)
        print("STEP 5: EXPORTING RESULTS")
        print("-"*60)
        export_to_csv(db)
        export_sources_to_csv(db)
        export_clusters_to_csv(db)

        # Print final statistics
        print_stats(db)

        print("\n" + "="*60)
        print("✓ PHASE 1 COMPLETE!")
        print("="*60)
        print("\nNext steps:")
        print("1. Review the CSV files in the 'outputs/' directory")
        print("2. Verify the tips are correctly extracted and normalized")
        print("3. Check the database (judge.db) for detailed data")
        print("4. Ready to proceed to Phase 2 when validated")

    except Exception as e:
        logger.error(f"Error during pipeline execution: {e}", exc_info=True)
        print(f"\n✗ Error during pipeline execution: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    finally:
        logger.info("Closing database connection")
        db.close()
        logger.info("Pipeline execution complete")


def export_only():
    """Export current database contents to CSV."""
    print("\nExporting current data...")
    db = Database()
    try:
        export_to_csv(db)
        export_sources_to_csv(db)
        export_clusters_to_csv(db)
        print_stats(db)
    finally:
        db.close()


def show_stats():
    """Show current database statistics."""
    db = Database()
    try:
        print_stats(db)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Prompt Tip Collection System - Phase 1"
    )
    parser.add_argument(
        '--skip-scraping',
        action='store_true',
        help='Skip scraping step (use cached data)'
    )
    parser.add_argument(
        '--skip-extraction',
        action='store_true',
        help='Skip extraction step (use existing tips)'
    )
    parser.add_argument(
        '--export-only',
        action='store_true',
        help='Only export existing data to CSV'
    )
    parser.add_argument(
        '--stats',
        action='store_true',
        help='Show database statistics only'
    )

    args = parser.parse_args()

    if args.export_only:
        export_only()
    elif args.stats:
        show_stats()
    else:
        run_phase_1(
            skip_scraping=args.skip_scraping,
            skip_extraction=args.skip_extraction
        )
