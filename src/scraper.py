"""Content scraping from YouTube and web sources."""

import os
import re
import time
import hashlib
import requests
from typing import Optional, Dict
from youtube_transcript_api import YouTubeTranscriptApi
from bs4 import BeautifulSoup
import config
from src.logger import get_logger

logger = get_logger(__name__)


class Scraper:
    """Handles content extraction from various source types."""

    def __init__(self, cache_dir: str = config.CACHE_DIR):
        """Initialize scraper with caching."""
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        logger.debug(f"Scraper initialized with cache directory: {cache_dir}")

    def scrape(self, url: str, source_type: str) -> Dict[str, any]:
        """
        Scrape content from URL based on source type.

        Returns:
            Dict with keys: success (bool), content (str), error (Optional[str])
        """
        logger.debug(f"Scraping URL: {url} (type: {source_type})")

        # Check cache first
        cached = self._get_from_cache(url)
        if cached:
            logger.info(f"Using cached content for {url}")
            return {"success": True, "content": cached, "error": None}

        # Scrape based on type
        try:
            logger.info(f"Fetching fresh content from {url}")
            if source_type == "youtube":
                content = self._scrape_youtube(url)
            else:  # official or course (both are web pages)
                content = self._scrape_web(url)

            # Cache the result
            self._save_to_cache(url, content)
            logger.debug(f"Scraped {len(content)} characters from {url}")

            return {"success": True, "content": content, "error": None}

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            logger.error(f"Failed to scrape {url}: {error_msg}")
            return {"success": False, "content": None, "error": error_msg}

    def _scrape_youtube(self, url: str) -> str:
        """Extract transcript from YouTube video."""
        # Extract video ID from URL
        video_id = self._extract_youtube_id(url)
        if not video_id:
            logger.error(f"Could not extract video ID from URL: {url}")
            raise ValueError(f"Could not extract video ID from URL: {url}")

        logger.debug(f"Extracted video ID: {video_id}")

        # Get transcript using newer API
        logger.info(f"Fetching YouTube transcript for video {video_id}")
        api = YouTubeTranscriptApi()
        transcript_obj = api.fetch(video_id)

        # Extract text from FetchedTranscript object's snippets
        snippets = transcript_obj.snippets
        full_text = " ".join([snippet.text for snippet in snippets])

        logger.debug(f"Retrieved {len(snippets)} transcript snippets ({len(full_text)} characters)")

        return full_text

    def _scrape_web(self, url: str) -> str:
        """Extract text content from web page."""
        logger.debug(f"Scraping web page: {url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }

        logger.info(f"Sending HTTP request to {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        logger.debug(f"Received response: {response.status_code}, {len(response.content)} bytes")

        soup = BeautifulSoup(response.content, 'html.parser')

        # Remove script, style, and nav elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header']):
            element.decompose()

        # Extract text from main content areas
        # Try to find main content first
        main_content = soup.find('main') or soup.find('article') or soup.find('div', class_=re.compile('content|main|article'))

        if main_content:
            text = main_content.get_text(separator='\n', strip=True)
        else:
            text = soup.get_text(separator='\n', strip=True)

        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        clean_text = '\n'.join(lines)

        return clean_text

    def _extract_youtube_id(self, url: str) -> Optional[str]:
        """Extract video ID from various YouTube URL formats."""
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/embed\/([a-zA-Z0-9_-]{11})',
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    def _get_cache_path(self, url: str) -> str:
        """Generate cache file path from URL."""
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{url_hash}.txt")

    def _get_from_cache(self, url: str) -> Optional[str]:
        """Retrieve content from cache if available."""
        cache_path = self._get_cache_path(url)
        if os.path.exists(cache_path):
            with open(cache_path, 'r', encoding='utf-8') as f:
                return f.read()
        return None

    def _save_to_cache(self, url: str, content: str):
        """Save content to cache."""
        cache_path = self._get_cache_path(url)
        with open(cache_path, 'w', encoding='utf-8') as f:
            f.write(content)


def scrape_all_sources(sources: list, db) -> Dict[str, int]:
    """
    Scrape all sources and store in database.

    Args:
        sources: List of source dicts from config
        db: Database instance

    Returns:
        Dict with success/failure counts
    """
    logger.info(f"Starting to scrape {len(sources)} sources")
    scraper = Scraper()
    stats = {"success": 0, "failed": 0}

    for idx, source in enumerate(sources, 1):
        logger.info(f"[{idx}/{len(sources)}] Scraping: {source['name']}")
        print(f"Scraping: {source['name']}...")

        try:
            # Check if source already exists
            credibility = config.CREDIBILITY_SCORES[source['type']]

            # Try to get existing source
            existing_source = db.conn.execute(
                "SELECT id, status FROM sources WHERE url = ?",
                (source['url'],)
            ).fetchone()

            if existing_source:
                source_id = existing_source[0]
                logger.debug(f"Source already exists with ID: {source_id}")
                # Skip if already successfully scraped
                if existing_source[1] == 'success':
                    logger.info(f"Skipping {source['name']} - already scraped successfully")
                    stats['success'] += 1
                    print(f"  ⊘ Skipped (already scraped)")
                    continue
            else:
                # Insert new source
                source_id = db.insert_source(
                    url=source['url'],
                    name=source['name'],
                    source_type=source['type'],
                    credibility_score=credibility
                )
                logger.debug(f"Inserted source into DB with ID: {source_id}")

            # Scrape content
            result = scraper.scrape(source['url'], source['type'])

            if result['success']:
                db.update_source_content(source_id, result['content'], 'success')
                stats['success'] += 1
                logger.info(f"✓ Successfully scraped {source['name']} ({len(result['content'])} characters)")
                print(f"  ✓ Success ({len(result['content'])} characters)")
            else:
                db.update_source_content(source_id, None, 'failed', result['error'])
                stats['failed'] += 1
                logger.warning(f"✗ Failed to scrape {source['name']}: {result['error']}")
                print(f"  ✗ Failed: {result['error']}")

        except Exception as e:
            logger.error(f"Unexpected error processing source {source['name']}: {e}", exc_info=True)
            stats['failed'] += 1
            print(f"  ✗ Unexpected error: {e}")

        # Rate limiting
        time.sleep(1)

    logger.info(f"Scraping complete: {stats['success']} succeeded, {stats['failed']} failed")
    return stats
