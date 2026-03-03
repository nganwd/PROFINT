"""
PROFINT — Google Collector
Performs Google dorking queries to find target information across the web.
Scrapes search result snippets and linked pages.
"""

from bs4 import BeautifulSoup
from urllib.parse import quote_plus, urljoin, urlparse

from collectors.base_collector import BaseCollector, CollectorResult, TargetInput
import http_client


class GoogleCollector(BaseCollector):
    platform_name = "google"

    def _build_dork_queries(self, target: TargetInput, custom_queries: list[str]) -> list[str]:
        """Build Google dork queries from target data and custom queries."""
        queries = list(custom_queries)
        name = target.full_name

        if name:
            # LinkedIn profiles
            queries.append(f'"{name}" site:linkedin.com')
            # Facebook profiles
            queries.append(f'"{name}" site:facebook.com')
            # Instagram
            queries.append(f'"{name}" site:instagram.com')
            # PDFs (resumes, letters)
            queries.append(f'"{name}" filetype:pdf')

            # If workplace known, add targeted queries
            if target.workplace:
                queries.append(f'"{name}" "{target.workplace}"')
                queries.append(f'"{name}" "{target.workplace}" filetype:pdf')

            # If school known
            if target.school:
                queries.append(f'"{name}" "{target.school}"')

            # If location known
            if target.location:
                queries.append(f'"{name}" "{target.location}"')

        # Search by email
        for email in target.emails:
            queries.append(f'"{email}"')

        # Search by phone
        for phone in target.phones:
            queries.append(f'"{phone}"')

        # Search by username
        for username in target.usernames:
            queries.append(f'"{username}"')

        return queries[:15]  # Cap at 15 queries to avoid excessive requests

    async def collect(self, target, queries, on_progress=None):
        """Search Google and parse results."""
        def progress(msg):
            if on_progress:
                on_progress(msg)

        all_queries = self._build_dork_queries(target, queries)
        results = []
        all_urls = set()
        all_documents = []
        all_images = []

        for i, query in enumerate(all_queries):
            progress(f"Google search {i+1}/{len(all_queries)}: {query[:60]}...")

            try:
                # Use Google search URL
                search_url = f"https://www.google.com/search?q={quote_plus(query)}&num=10"
                resp = await http_client.fetch(
                    search_url,
                    platform="google",
                    check_robots=False,  # Google blocks robots for search
                )

                if resp.status_code != 200:
                    progress(f"Google returned {resp.status_code}, skipping")
                    continue

                soup = BeautifulSoup(resp.text, "html.parser")

                # Extract search result links and snippets
                for item in soup.select("div.g, div[data-sokoban-container]"):
                    link_el = item.select_one("a[href]")
                    if not link_el:
                        continue
                    href = link_el.get("href", "")
                    if not href.startswith("http"):
                        continue
                    if href in all_urls:
                        continue
                    all_urls.add(href)

                    # Extract title and snippet
                    title_el = item.select_one("h3")
                    title = title_el.get_text(strip=True) if title_el else ""
                    snippet_el = item.select_one("div.VwiC3b, span.aCOpRe")
                    snippet = snippet_el.get_text(strip=True) if snippet_el else ""

                    # Classify the result
                    parsed_url = urlparse(href)
                    domain = parsed_url.netloc.lower()

                    # Check for documents
                    if any(href.lower().endswith(ext) for ext in [".pdf", ".doc", ".docx"]):
                        all_documents.append(href)

                    # Check for images
                    if any(href.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png"]):
                        all_images.append(href)

                    result = CollectorResult(
                        platform="google",
                        profile_url=href,
                        display_name=title,
                        bio=snippet,
                        data={
                            "query": query,
                            "domain": domain,
                            "title": title,
                            "snippet": snippet,
                        },
                    )

                    # Tag results by platform
                    if "linkedin.com" in domain:
                        result.data["detected_platform"] = "linkedin"
                    elif "facebook.com" in domain:
                        result.data["detected_platform"] = "facebook"
                    elif "instagram.com" in domain:
                        result.data["detected_platform"] = "instagram"
                    elif "github.com" in domain:
                        result.data["detected_platform"] = "github"
                    elif "twitter.com" in domain or "x.com" in domain:
                        result.data["detected_platform"] = "twitter"

                    results.append(result)

            except PermissionError:
                progress(f"robots.txt blocked Google search, skipping")
            except Exception as e:
                progress(f"Error on Google search: {e}")

        # Aggregate document and image URLs into results
        if results:
            results[0].documents = all_documents
            results[0].images = all_images

        progress(f"Google found {len(results)} results, {len(all_documents)} documents, {len(all_images)} images")
        return results
