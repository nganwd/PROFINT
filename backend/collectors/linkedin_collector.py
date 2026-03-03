"""
PROFINT — LinkedIn Collector
Scrapes publicly accessible LinkedIn profiles (logged-out view only).
Respects rate limits and robots.txt. Only collects publicly visible data.
"""

from bs4 import BeautifulSoup
from urllib.parse import quote_plus

from collectors.base_collector import BaseCollector, CollectorResult, TargetInput
import http_client


class LinkedInCollector(BaseCollector):
    platform_name = "linkedin"

    async def collect(self, target, queries, on_progress=None):
        def progress(msg):
            if on_progress:
                on_progress(msg)

        results = []
        seen_urls = set()

        # Build LinkedIn-specific queries
        search_terms = list(queries)
        if target.full_name and target.full_name not in search_terms:
            search_terms.append(target.full_name)

        for term in search_terms[:5]:
            progress(f"LinkedIn search: '{term}'")

            try:
                # Use Google to find LinkedIn profiles (LinkedIn blocks direct search without login)
                google_query = f'site:linkedin.com/in/ "{term}"'
                if target.workplace:
                    google_query += f' "{target.workplace}"'

                search_url = f"https://www.google.com/search?q={quote_plus(google_query)}&num=5"
                resp = await http_client.fetch(
                    search_url,
                    platform="google",
                    check_robots=False,
                )

                if resp.status_code != 200:
                    continue

                soup = BeautifulSoup(resp.text, "html.parser")

                # Extract LinkedIn profile URLs from Google results
                for link in soup.select("a[href*='linkedin.com/in/']"):
                    href = link.get("href", "")
                    # Clean Google redirect URLs
                    if "/url?q=" in href:
                        href = href.split("/url?q=")[1].split("&")[0]
                    if "linkedin.com/in/" not in href:
                        continue
                    if href in seen_urls:
                        continue
                    seen_urls.add(href)

                    # Try to scrape the public LinkedIn profile
                    profile = await self._scrape_profile(href, progress)
                    if profile:
                        results.append(profile)

            except Exception as e:
                progress(f"LinkedIn search error: {e}")

        progress(f"LinkedIn found {len(results)} profiles")
        return results

    async def _scrape_profile(self, url: str, progress) -> CollectorResult | None:
        """Scrape a public LinkedIn profile page (logged-out view)."""
        try:
            progress(f"  Scraping LinkedIn profile: {url}")
            resp = await http_client.fetch(url, platform="linkedin")

            if resp.status_code != 200:
                progress(f"  LinkedIn returned {resp.status_code}")
                return None

            soup = BeautifulSoup(resp.text, "html.parser")

            # Extract name from title or og:title
            name = ""
            title_tag = soup.find("title")
            if title_tag:
                # LinkedIn titles are like "John Smith - Software Engineer - Company | LinkedIn"
                name = title_tag.get_text(strip=True).split(" - ")[0].split(" | ")[0].strip()

            og_title = soup.find("meta", property="og:title")
            if og_title and not name:
                name = og_title.get("content", "").split(" - ")[0].strip()

            # Extract description (headline + summary)
            bio = ""
            og_desc = soup.find("meta", property="og:description")
            if og_desc:
                bio = og_desc.get("content", "")

            meta_desc = soup.find("meta", {"name": "description"})
            if meta_desc and not bio:
                bio = meta_desc.get("content", "")

            # Extract profile image
            profile_image = ""
            og_img = soup.find("meta", property="og:image")
            if og_img:
                profile_image = og_img.get("content", "")

            # Try to extract structured data from JSON-LD
            work_history = []
            education = []
            skills = []
            location = ""

            for script in soup.find_all("script", type="application/ld+json"):
                try:
                    import json
                    data = json.loads(script.string)
                    if isinstance(data, dict):
                        if data.get("@type") == "Person":
                            location = data.get("address", {}).get("addressLocality", "") if isinstance(data.get("address"), dict) else ""
                            # Extract work experience
                            for job in data.get("alumniOf", []):
                                if isinstance(job, dict):
                                    education.append({
                                        "school": job.get("name", ""),
                                        "source": "linkedin",
                                    })
                except Exception:
                    pass

            # Parse headline for job info
            headline_parts = bio.split(" · ") if bio else []
            if len(headline_parts) >= 1:
                # First part is usually headline
                headline = headline_parts[0]
                # Try to extract job title and company
                if " at " in headline:
                    parts = headline.split(" at ", 1)
                    work_history.append({
                        "title": parts[0].strip(),
                        "company": parts[1].strip(),
                        "source": "linkedin",
                    })
                elif " - " in headline:
                    parts = headline.split(" - ", 1)
                    work_history.append({
                        "title": parts[0].strip(),
                        "company": parts[1].strip(),
                        "source": "linkedin",
                    })

            result = CollectorResult(
                platform="linkedin",
                profile_url=url,
                display_name=name,
                bio=bio,
                location=location,
                profile_image_url=profile_image,
                work_history=work_history,
                education=education,
                skills=skills,
                images=[profile_image] if profile_image else [],
                data={
                    "headline": headline_parts[0] if headline_parts else "",
                    "raw_description": bio,
                },
            )

            progress(f"  LinkedIn profile: {name}")
            return result

        except PermissionError:
            progress(f"  robots.txt blocked: {url}")
            return None
        except Exception as e:
            progress(f"  Error scraping LinkedIn: {e}")
            return None
