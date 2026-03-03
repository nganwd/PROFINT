"""
PROFINT — Image & Document Scraper
Downloads profile photos, found images, and documents (PDFs, resumes)
to local storage for viewing and analysis.
"""

import asyncio
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from collectors.base_collector import BaseCollector, CollectorResult, TargetInput
import http_client


DATA_DIR = Path(__file__).parent.parent / "data"


class ImageScraper(BaseCollector):
    platform_name = "image_scraper"

    async def collect(self, target, queries, on_progress=None):
        """Not used directly — use download_from_results instead."""
        return []

    async def download_from_results(
        self,
        job_id: str,
        collector_results: list[CollectorResult],
        on_progress=None,
    ) -> dict:
        """
        Download all images and documents found in collector results.

        Returns:
            dict with "images" and "documents" lists of local file paths
        """
        def progress(msg):
            if on_progress:
                on_progress(msg)

        # Create directories
        images_dir = DATA_DIR / job_id / "images"
        docs_dir = DATA_DIR / job_id / "documents"
        images_dir.mkdir(parents=True, exist_ok=True)
        docs_dir.mkdir(parents=True, exist_ok=True)

        # Collect all image and document URLs
        image_urls = set()
        doc_urls = set()

        for result in collector_results:
            for img_url in result.images:
                if img_url and img_url.startswith("http"):
                    image_urls.add(img_url)
            if result.profile_image_url and result.profile_image_url.startswith("http"):
                image_urls.add(result.profile_image_url)
            for doc_url in result.documents:
                if doc_url and doc_url.startswith("http"):
                    doc_urls.add(doc_url)

        progress(f"Downloading {len(image_urls)} images and {len(doc_urls)} documents...")

        downloaded_images = []
        downloaded_docs = []

        # Download images
        for i, url in enumerate(list(image_urls)[:30]):  # Cap at 30 images
            try:
                filename = self._url_to_filename(url, i, "img")
                filepath = images_dir / filename
                success = await self._download_file(url, filepath)
                if success:
                    downloaded_images.append(str(filepath))
                    progress(f"  Image {i+1}: {filename}")
            except Exception as e:
                progress(f"  Image download error: {e}")

        # Download documents
        for i, url in enumerate(list(doc_urls)[:10]):  # Cap at 10 docs
            try:
                filename = self._url_to_filename(url, i, "doc")
                filepath = docs_dir / filename
                success = await self._download_file(url, filepath)
                if success:
                    downloaded_docs.append(str(filepath))
                    progress(f"  Document {i+1}: {filename}")
            except Exception as e:
                progress(f"  Document download error: {e}")

        progress(f"Downloaded {len(downloaded_images)} images, {len(downloaded_docs)} documents")

        return {
            "images": downloaded_images,
            "documents": downloaded_docs,
            "images_dir": str(images_dir),
            "documents_dir": str(docs_dir),
        }

    def _url_to_filename(self, url: str, index: int, prefix: str) -> str:
        """Generate a safe filename from a URL."""
        parsed = urlparse(url)
        path = parsed.path.rstrip("/")
        basename = os.path.basename(path) if path else ""

        # Clean filename
        basename = re.sub(r'[^\w\-_.]', '_', basename)

        if not basename or len(basename) < 3:
            ext = ".jpg" if prefix == "img" else ".pdf"
            basename = f"{prefix}_{index:03d}{ext}"

        # Ensure reasonable length
        if len(basename) > 100:
            ext = os.path.splitext(basename)[1]
            basename = f"{prefix}_{index:03d}{ext}"

        return basename

    async def _download_file(self, url: str, filepath: Path) -> bool:
        """Download a file from URL to local path."""
        try:
            resp = await http_client.fetch(
                url,
                platform="default",
                check_robots=False,
                timeout=15.0,
                max_retries=1,
            )
            if resp.status_code == 200 and len(resp.content) > 100:
                filepath.write_bytes(resp.content)
                return True
            return False
        except Exception:
            return False
