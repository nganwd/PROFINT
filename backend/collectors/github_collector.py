"""
PROFINT — GitHub Collector
Uses the free GitHub REST API to find user profiles, repos, and technical info.
No API key needed for basic lookups (60 req/hr), optional token for 5000 req/hr.
"""

import os
from collectors.base_collector import BaseCollector, CollectorResult, TargetInput
import http_client


GITHUB_API = "https://api.github.com"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")


def _auth_headers() -> dict:
    headers = {"Accept": "application/vnd.github.v3+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"
    return headers


class GitHubCollector(BaseCollector):
    platform_name = "github"

    async def collect(self, target, queries, on_progress=None):
        def progress(msg):
            if on_progress:
                on_progress(msg)

        results = []
        seen_users = set()
        headers = _auth_headers()

        # Build search queries
        search_terms = list(queries)
        if target.full_name and target.full_name not in search_terms:
            search_terms.append(target.full_name)
        for email in target.emails:
            if email not in search_terms:
                search_terms.append(email)
        for username in target.usernames:
            if username not in search_terms:
                search_terms.append(username)

        # Search for users
        for i, term in enumerate(search_terms[:8]):
            progress(f"GitHub user search {i+1}: '{term}'")
            try:
                data = await http_client.fetch_json(
                    f"{GITHUB_API}/search/users",
                    platform="github",
                    params={"q": term, "per_page": 5},
                    headers=headers,
                )

                for user in data.get("items", []):
                    login = user.get("login", "")
                    if login in seen_users:
                        continue
                    seen_users.add(login)

                    # Fetch detailed user profile
                    profile = await self._fetch_user_profile(login, headers, progress)
                    if profile:
                        results.append(profile)

            except Exception as e:
                progress(f"GitHub search error for '{term}': {e}")

        progress(f"GitHub found {len(results)} user profiles")
        return results

    async def _fetch_user_profile(self, login: str, headers: dict, progress) -> CollectorResult | None:
        """Fetch detailed GitHub user profile."""
        try:
            user = await http_client.fetch_json(
                f"{GITHUB_API}/users/{login}",
                platform="github",
                headers=headers,
            )

            # Fetch repos to extract languages/skills
            repos_data = await http_client.fetch_json(
                f"{GITHUB_API}/users/{login}/repos",
                platform="github",
                params={"per_page": 30, "sort": "updated"},
                headers=headers,
            )

            # Extract programming languages from repos
            languages = set()
            repo_names = []
            for repo in repos_data:
                lang = repo.get("language")
                if lang:
                    languages.add(lang)
                repo_names.append({
                    "name": repo.get("name", ""),
                    "description": repo.get("description", ""),
                    "language": lang,
                    "stars": repo.get("stargazers_count", 0),
                    "url": repo.get("html_url", ""),
                })

            result = CollectorResult(
                platform="github",
                profile_url=user.get("html_url", ""),
                display_name=user.get("name", "") or login,
                username=login,
                bio=user.get("bio", "") or "",
                location=user.get("location", "") or "",
                email=user.get("email", "") or "",
                profile_image_url=user.get("avatar_url", ""),
                skills=sorted(languages),
                data={
                    "login": login,
                    "company": user.get("company", "") or "",
                    "blog": user.get("blog", "") or "",
                    "twitter_username": user.get("twitter_username", "") or "",
                    "public_repos": user.get("public_repos", 0),
                    "followers": user.get("followers", 0),
                    "following": user.get("following", 0),
                    "created_at": user.get("created_at", ""),
                    "repos": repo_names[:10],
                },
                images=[user.get("avatar_url", "")] if user.get("avatar_url") else [],
            )

            # Company → work history
            company = user.get("company", "")
            if company:
                result.work_history = [{"company": company.strip("@"), "source": "github"}]

            progress(f"  GitHub profile: {result.display_name} (@{login})")
            return result

        except Exception as e:
            progress(f"  Error fetching GitHub user {login}: {e}")
            return None
