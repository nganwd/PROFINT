"""
PROFINT — Username Enumerator
Checks if a username exists across 50+ platforms.
Uses lightweight HEAD/GET requests to check profile URLs.
Inspired by Sherlock/Maigret.
"""

import asyncio

from collectors.base_collector import BaseCollector, CollectorResult, TargetInput
import http_client


# Platform definitions: (name, url_template, error_type)
# error_type: "status" = 404 means not found, "redirect" = redirect means not found
PLATFORMS = [
    ("Twitter/X", "https://x.com/{}", "status"),
    ("Instagram", "https://www.instagram.com/{}/", "status"),
    ("Facebook", "https://www.facebook.com/{}", "status"),
    ("TikTok", "https://www.tiktok.com/@{}", "status"),
    ("Reddit", "https://www.reddit.com/user/{}", "status"),
    ("Pinterest", "https://www.pinterest.com/{}/", "status"),
    ("Medium", "https://medium.com/@{}", "status"),
    ("Dev.to", "https://dev.to/{}", "status"),
    ("YouTube", "https://www.youtube.com/@{}", "status"),
    ("Twitch", "https://www.twitch.tv/{}", "status"),
    ("SoundCloud", "https://soundcloud.com/{}", "status"),
    ("Flickr", "https://www.flickr.com/people/{}/", "status"),
    ("Vimeo", "https://vimeo.com/{}", "status"),
    ("Dribbble", "https://dribbble.com/{}", "status"),
    ("Behance", "https://www.behance.net/{}", "status"),
    ("GitLab", "https://gitlab.com/{}", "status"),
    ("Bitbucket", "https://bitbucket.org/{}/", "status"),
    ("StackOverflow", "https://stackoverflow.com/users/{}?tab=profile", "status"),
    ("HackerNews", "https://news.ycombinator.com/user?id={}", "status"),
    ("Keybase", "https://keybase.io/{}", "status"),
    ("About.me", "https://about.me/{}", "status"),
    ("Gravatar", "https://en.gravatar.com/{}", "status"),
    ("Spotify", "https://open.spotify.com/user/{}", "status"),
    ("Steam", "https://steamcommunity.com/id/{}", "status"),
    ("Telegram", "https://t.me/{}", "status"),
    ("VK", "https://vk.com/{}", "status"),
    ("Tumblr", "https://{}.tumblr.com", "status"),
    ("WordPress", "https://{}.wordpress.com", "status"),
    ("Blogger", "https://{}.blogspot.com", "status"),
    ("SlideShare", "https://www.slideshare.net/{}", "status"),
    ("Quora", "https://www.quora.com/profile/{}", "status"),
    ("HackerRank", "https://www.hackerrank.com/{}", "status"),
    ("LeetCode", "https://leetcode.com/{}/", "status"),
    ("Codeforces", "https://codeforces.com/profile/{}", "status"),
    ("Kaggle", "https://www.kaggle.com/{}", "status"),
    ("Replit", "https://replit.com/@{}", "status"),
    ("CodePen", "https://codepen.io/{}", "status"),
    ("NPM", "https://www.npmjs.com/~{}", "status"),
    ("PyPI", "https://pypi.org/user/{}/", "status"),
    ("DockerHub", "https://hub.docker.com/u/{}", "status"),
    ("Mastodon (social)", "https://mastodon.social/@{}", "status"),
    ("Threads", "https://www.threads.net/@{}", "status"),
    ("Bluesky", "https://bsky.app/profile/{}.bsky.social", "status"),
    ("Discord (bio)", "https://discord.com/users/{}", "status"),
    ("Linktree", "https://linktr.ee/{}", "status"),
    ("Patreon", "https://www.patreon.com/{}", "status"),
    ("BuyMeACoffee", "https://buymeacoffee.com/{}", "status"),
    ("Substack", "https://{}.substack.com", "status"),
    ("Goodreads", "https://www.goodreads.com/{}", "status"),
    ("Last.fm", "https://www.last.fm/user/{}", "status"),
]


class UsernameEnumerator(BaseCollector):
    platform_name = "username_enum"

    def _generate_usernames(self, target: TargetInput, custom_queries: list[str]) -> list[str]:
        """Generate likely usernames from target data."""
        usernames = set(custom_queries)
        usernames.update(target.usernames)

        name = target.full_name.strip()
        if name:
            parts = name.lower().split()
            if len(parts) >= 2:
                first, last = parts[0], parts[-1]
                usernames.update([
                    f"{first}{last}",
                    f"{first}.{last}",
                    f"{first}_{last}",
                    f"{first[0]}{last}",
                    f"{first}{last[0]}",
                    f"{last}{first}",
                    first,
                    last,
                ])
            elif len(parts) == 1:
                usernames.add(parts[0])

        # Add email-derived usernames
        for email in target.emails:
            local = email.split("@")[0]
            usernames.add(local)

        # Remove empty strings
        usernames.discard("")
        return list(usernames)[:10]  # Cap at 10 usernames

    async def collect(self, target, queries, on_progress=None):
        def progress(msg):
            if on_progress:
                on_progress(msg)

        usernames = self._generate_usernames(target, queries)
        if not usernames:
            progress("No usernames to check")
            return []

        progress(f"Checking {len(usernames)} usernames across {len(PLATFORMS)} platforms...")
        all_results = []

        for ui, username in enumerate(usernames):
            progress(f"Username '{username}' ({ui+1}/{len(usernames)}): checking platforms...")

            found_platforms = []

            # Check platforms in batches of 10 for concurrency control
            for batch_start in range(0, len(PLATFORMS), 10):
                batch = PLATFORMS[batch_start:batch_start + 10]
                tasks = [
                    self._check_platform(pname, url_template, username, error_type)
                    for pname, url_template, error_type in batch
                ]
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)

                for (pname, url_template, _), result in zip(batch, batch_results):
                    if isinstance(result, Exception):
                        continue
                    if result:
                        found_platforms.append(result)

            progress(f"  '{username}' found on {len(found_platforms)} platforms")
            all_results.extend(found_platforms)

        progress(f"Username enumeration: {len(all_results)} profiles found")
        return all_results

    async def _check_platform(
        self, platform_name: str, url_template: str, username: str, error_type: str
    ) -> CollectorResult | None:
        """Check if username exists on a specific platform."""
        url = url_template.format(username)
        try:
            resp = await http_client.fetch(
                url,
                platform="username",
                check_robots=False,
                follow_redirects=False,
                timeout=10.0,
                max_retries=0,
            )

            # Determine if profile exists
            exists = False
            if error_type == "status":
                exists = resp.status_code == 200
            elif error_type == "redirect":
                exists = resp.status_code not in (301, 302, 303, 307, 308)

            if exists:
                return CollectorResult(
                    platform="username_enum",
                    profile_url=url,
                    display_name=username,
                    username=username,
                    data={
                        "detected_platform": platform_name.lower().replace("/", "_").replace(" ", "_"),
                        "platform_display": platform_name,
                        "username": username,
                    },
                )

            return None

        except Exception:
            return None
