from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class PublishResult:
    success: bool
    platform_post_id: str
    url: str = ''
    raw_response: dict = field(default_factory=dict)


@dataclass
class AccountMetrics:
    followers: int
    following: int
    posts_count: int
    avg_engagement_rate: float
    raw_response: dict = field(default_factory=dict)


class BasePlatformAdapter(ABC):
    """All platform adapters must implement this interface."""

    @abstractmethod
    def publish_post(self, platform_account, post_variant) -> PublishResult:
        """Publish a PostVariant to the platform."""

    @abstractmethod
    def delete_post(self, platform_account, platform_post_id: str) -> bool:
        """Delete a published post."""

    @abstractmethod
    def fetch_account_metrics(self, platform_account) -> AccountMetrics:
        """Fetch current metrics for the connected account."""

    @abstractmethod
    def refresh_token(self, platform_account):
        """Refresh the OAuth token."""

    @abstractmethod
    def validate_content(self, post_variant) -> list[str]:
        """Validate content against platform rules."""
