"""
PROFINT — Base Collector
Abstract base class and data models for all platform collectors.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CollectorResult:
    """Standardized result from any platform collector."""
    platform: str                       # "github", "linkedin", "google", etc.
    profile_url: str = ""               # URL to the profile/page
    display_name: str = ""              # Display name found
    username: str = ""                  # Username on the platform
    bio: str = ""                       # Bio/about text
    location: str = ""                  # Location if found
    email: str = ""                     # Email if found
    phone: str = ""                     # Phone if found
    profile_image_url: str = ""         # Profile picture URL
    data: dict = field(default_factory=dict)        # Platform-specific raw data
    images: list[str] = field(default_factory=list)  # URLs of found images
    documents: list[str] = field(default_factory=list)  # URLs of found documents (PDFs, etc.)
    connections: list[dict] = field(default_factory=list)  # Related people/entities
    skills: list[str] = field(default_factory=list)  # Skills/technologies
    work_history: list[dict] = field(default_factory=list)  # Job history
    education: list[dict] = field(default_factory=list)  # Education history
    confidence: float = 0.0             # 0.0–1.0 match confidence (set by correlator)

    def to_dict(self) -> dict:
        return {
            "platform": self.platform,
            "profile_url": self.profile_url,
            "display_name": self.display_name,
            "username": self.username,
            "bio": self.bio,
            "location": self.location,
            "email": self.email,
            "phone": self.phone,
            "profile_image_url": self.profile_image_url,
            "data": self.data,
            "images": self.images,
            "documents": self.documents,
            "connections": self.connections,
            "skills": self.skills,
            "work_history": self.work_history,
            "education": self.education,
            "confidence": self.confidence,
        }


@dataclass
class TargetInput:
    """
    Seed data provided by the user about the target.
    All fields are optional — the more data provided, the better the results.
    """
    full_name: str = ""
    aliases: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    usernames: list[str] = field(default_factory=list)
    workplace: str = ""
    job_title: str = ""
    school: str = ""
    location: str = ""
    age: Optional[int] = None
    keywords: list[str] = field(default_factory=list)
    friends: list[str] = field(default_factory=list)
    photo_path: Optional[str] = None  # Path to uploaded photo

    def to_dict(self) -> dict:
        return {
            "full_name": self.full_name,
            "aliases": self.aliases,
            "emails": self.emails,
            "phones": self.phones,
            "usernames": self.usernames,
            "workplace": self.workplace,
            "job_title": self.job_title,
            "school": self.school,
            "location": self.location,
            "age": self.age,
            "keywords": self.keywords,
            "friends": self.friends,
            "photo_path": self.photo_path,
        }

    def summary(self) -> str:
        """Human-readable summary of known target info."""
        parts = []
        if self.full_name:
            parts.append(f"Name: {self.full_name}")
        if self.aliases:
            parts.append(f"Aliases: {', '.join(self.aliases)}")
        if self.emails:
            parts.append(f"Emails: {', '.join(self.emails)}")
        if self.phones:
            parts.append(f"Phones: {', '.join(self.phones)}")
        if self.usernames:
            parts.append(f"Usernames: {', '.join(self.usernames)}")
        if self.workplace:
            parts.append(f"Workplace: {self.workplace}")
        if self.job_title:
            parts.append(f"Job Title: {self.job_title}")
        if self.school:
            parts.append(f"School: {self.school}")
        if self.location:
            parts.append(f"Location: {self.location}")
        if self.age:
            parts.append(f"Age: {self.age}")
        if self.keywords:
            parts.append(f"Keywords: {', '.join(self.keywords)}")
        if self.friends:
            parts.append(f"Known associates: {', '.join(self.friends)}")
        return "\n".join(parts) if parts else "No information provided"


class BaseCollector(ABC):
    """Abstract base class for all platform collectors."""

    platform_name: str = "unknown"

    @abstractmethod
    async def collect(
        self,
        target: TargetInput,
        queries: list[str],
        on_progress: Any = None,
    ) -> list[CollectorResult]:
        """
        Search the platform for the target using provided queries.

        Args:
            target: Target information from user
            queries: Search queries generated by the LLM strategist
            on_progress: Callback(message: str) for progress updates

        Returns:
            List of CollectorResult from this platform
        """
        ...
