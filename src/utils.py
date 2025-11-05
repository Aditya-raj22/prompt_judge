"""Utility functions for the tip collection system."""

import os
import csv
from datetime import datetime
from typing import List, Dict
import config


def export_to_csv(db, output_filename: str = None) -> str:
    """
    Export tips to CSV for manual review.

    Args:
        db: Database instance
        output_filename: Optional custom filename

    Returns:
        Path to created CSV file
    """
    if not output_filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"tips_export_{timestamp}.csv"

    output_path = os.path.join(config.OUTPUT_DIR, output_filename)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    # Get data from database
    tips = db.export_tips_to_csv()

    if not tips:
        print("No tips to export")
        return None

    # Write to CSV
    fieldnames = [
        'tip_id',
        'original_text',
        'normalized_form',
        'tip_idea',
        'insertion_strategy',
        'insertion_form',
        'category',
        'cluster_id',
        'source_name',
        'source_url',
        'source_type',
        'credibility_score'
    ]

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for tip in tips:
            writer.writerow({
                'tip_id': tip['id'],
                'original_text': tip['original_text'],
                'normalized_form': tip['normalized_form'],
                'tip_idea': tip['tip_idea'] or '',
                'insertion_strategy': tip['insertion_strategy'] or '',
                'insertion_form': tip['insertion_form'] or '',
                'category': tip['category'] or '',
                'cluster_id': tip['cluster_id'] or '',
                'source_name': tip['source_name'],
                'source_url': tip['source_url'],
                'source_type': tip['source_type'],
                'credibility_score': tip['credibility_score']
            })

    print(f"\n✓ Exported {len(tips)} tips to: {output_path}")
    return output_path


def export_sources_to_csv(db, output_filename: str = None) -> str:
    """
    Export source metadata to CSV.

    Args:
        db: Database instance
        output_filename: Optional custom filename

    Returns:
        Path to created CSV file
    """
    if not output_filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"sources_export_{timestamp}.csv"

    output_path = os.path.join(config.OUTPUT_DIR, output_filename)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    sources = db.get_all_sources()

    fieldnames = [
        'source_id',
        'name',
        'url',
        'type',
        'credibility_score',
        'status',
        'error_message',
        'content_length',
        'scraped_at'
    ]

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for source in sources:
            writer.writerow({
                'source_id': source['id'],
                'name': source['name'],
                'url': source['url'],
                'type': source['type'],
                'credibility_score': source['credibility_score'],
                'status': source['status'],
                'error_message': source['error_message'] or '',
                'content_length': len(source['raw_content']) if source['raw_content'] else 0,
                'scraped_at': source['scraped_at'] or ''
            })

    print(f"✓ Exported {len(sources)} sources to: {output_path}")
    return output_path


def export_clusters_to_csv(db, output_filename: str = None) -> str:
    """
    Export cluster information to CSV.

    Args:
        db: Database instance
        output_filename: Optional custom filename

    Returns:
        Path to created CSV file
    """
    if not output_filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"clusters_export_{timestamp}.csv"

    output_path = os.path.join(config.OUTPUT_DIR, output_filename)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    clusters = db.get_all_clusters()

    if not clusters:
        print("No clusters to export")
        return None

    fieldnames = [
        'cluster_id',
        'name',
        'description',
        'size',
        'representative_tip_id',
        'representative_text'
    ]

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for cluster in clusters:
            # Get representative tip text
            rep_text = ''
            if cluster['representative_tip_id']:
                rep_tip = db.get_tip(cluster['representative_tip_id'])
                if rep_tip:
                    rep_text = rep_tip['normalized_form']

            writer.writerow({
                'cluster_id': cluster['id'],
                'name': cluster['name'],
                'description': cluster['description'] or '',
                'size': cluster['size'],
                'representative_tip_id': cluster['representative_tip_id'] or '',
                'representative_text': rep_text
            })

    print(f"✓ Exported {len(clusters)} clusters to: {output_path}")
    return output_path


def print_stats(db):
    """Print database statistics."""
    stats = db.get_stats()

    print("\n" + "="*50)
    print("PIPELINE STATISTICS")
    print("="*50)
    print(f"\nSources:")
    print(f"  Total sources:      {stats['total_sources']}")
    print(f"  Successfully scraped: {stats['successful_sources']}")
    print(f"  Failed:             {stats['total_sources'] - stats['successful_sources']}")

    print(f"\nTips:")
    print(f"  Total extracted:    {stats['total_tips']}")
    print(f"  Unique tips:        {stats['unique_tips']}")
    print(f"  Duplicates removed: {stats['duplicate_tips']}")

    print(f"\nClusters:")
    print(f"  Total clusters:     {stats['total_clusters']}")

    print(f"\nCost:")
    print(f"  Total API cost:     ${stats['total_cost_usd']:.4f}")
    print("="*50 + "\n")
