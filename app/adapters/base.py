from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Dict


@dataclass
class ScrapedJob:
    """Standardized job data returned by all platform adapters."""
    external_job_id: str
    platform: str
    title: str
    company: str = ""
    description: str = ""
    location: str = ""
    salary: str = ""
    experience_required: str = ""
    job_url: str = ""
    job_type: str = "direct_apply"  # "direct_apply" or "external"
    posted_date: str = ""
    raw_data: Dict = field(default_factory=dict)


class JobPlatform(ABC):
    """
    Abstract base class for job platform adapters.
    Implement this to add support for a new job site.
    """

    platform_name: str = ""

    @abstractmethod
    def login(self, username: str, password: str) -> bool:
        """Authenticate with the platform. Returns True on success."""
        ...

    @abstractmethod
    def search_jobs(
        self,
        keywords: List[str],
        locations: List[str],
        experience_years: int = 0,
        pages: int = 3,
    ) -> List[ScrapedJob]:
        """Search for jobs matching the given filters."""
        ...

    @abstractmethod
    def apply_to_job(self, job: ScrapedJob, resume_path: str) -> bool:
        """Apply to a specific job. Returns True on success."""
        ...

    @abstractmethod
    def close(self):
        """Clean up browser/session resources."""
        ...

    def load_cookies(self, cookies_json: Optional[str]) -> bool:
        """Load saved cookies to restore session. Override if supported."""
        return False

    def save_cookies(self) -> Optional[str]:
        """Save current session cookies. Override if supported."""
        return None

    def setup_profile(self, resume_path: str, parsed_data: Dict) -> Dict[str, str]:
        """
        Auto-fill platform profile from resume data.
        Returns dict mapping section names to 'success' or error message.
        Override in subclasses that support onboarding automation.
        """
        raise NotImplementedError(f"{self.platform_name} does not support profile setup.")
