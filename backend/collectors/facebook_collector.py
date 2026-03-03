"""
PROFINT — Facebook Collector
Scrapes publicly accessible Facebook pages/profiles (logged-off only).
Only collects data visible without authentication (Meta v. Bright Data, 2024).
"""

from bs4 import BeautifulSoup
from urllib.parse import quote_plus

from collectors.base_collector import BaseCollector, CollectorResult, TargetInput
import http_client


class FacebookCollector(BaseCollector):
    platform_name = "facebook"

    async def collect(self, target, queries, on_progress=None):
        def progress(msg):
            if on_progress:
                on_progress(msg)

        results = []
        seen_urls = set()

        # Build search queries
        search_terms = list(queries)
        if target.full_name and target.full_name not in search_terms:
            search_terms.append(target.full_name)

        for term in search_terms[:5]:
            progress(f"Facebook search via Google: '{term}'")

            try:
                # Use Google to find Facebook profiles
                google_query = f'site:facebook.com "{term}"'
                if target.location:
                    google_query += f' "{target.location}"'

                search_url = f"https://www.google.com/search?q={quote_plus(google_query)}&num=5"
                resp = await http_client.fetch(
                    search_url,
                    platform="google",
                    check_robots=False,
                )

                if resp.status_code != 200:
                    continue

                soup = BeautifulSoup(resp.text, "html.parser")

                for link in soup.select("a[href*='facebook.com']"):
                    href = link.get("href", "")
                    if "/url?q=" in href:
                        href = href.split("/url?q=")[1].split("&")[0]
                    if "facebook.com" not in href:
                        continue
                    # Skip non-profile pages
                    if any(skip in href for skip in ["/policies", "/help", "/login", "/groups"]):
                        continue
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)

                    profile = await self._scrape_profile(href, progress)
                    if profile:
                        results.append(profile)

            except Exception as e:
                progress(f"Facebook search error: {e}")

        progress(f"Facebook found {len(results)} profiles/pages")
        return results

    async def _scrape_profile(self, url: str, progress) -> CollectorResult | None:
        """Scrape a public Facebook page (logged-off view)."""
        try:
            progress(f"  Scraping Facebook: {url}")
            resp = await http_client.fetch(url, platform="facebook")

            if resp.status_code != 200:
                progress(f"  Facebook returned {resp.status_code}")
                return None

            soup = BeautifulSoup(resp.text, "html.parser")

            # Extract available metadata from meta tags
            name = ""
            og_title = soup.find("meta", property="og:title")
            if og_title:
                name = og_title.get("content", "").strip()

            bio = ""
            og_desc = soup.find("meta", property="og:description")
            if og_desc:
                bio = og_desc.get("content", "")

            profile_image = ""
            og_img = soup.find("meta", property="og:image")
            if og_img:
                profile_image = og_img.get("content", "")

            # Facebook pages often have structured data
            page_type = ""
            og_type = soup.find("meta", property="og:type")
            if og_type:
                page_type = og_type.get("content", "")

            result = CollectorResult(
                platform="facebook",
                profile_url=url,
                display_name=name,
                bio=bio,
                profile_image_url=profile_image,
                images=[profile_image] if profile_image else [],
                data={
                    "page_type": page_type,
                    "raw_description": bio,
                },
            )

            progress(f"  Facebook profile: {name}")
            return result

        except PermissionError:
            progress(f"  robots.txt blocked: {url}")
            return None
        except Exception as e:
            progress(f"  Error scraping Facebook: {e}")
            return None
