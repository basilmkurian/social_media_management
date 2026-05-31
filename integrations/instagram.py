from integrations.base import AccountMetrics, BasePlatformAdapter, PublishResult


class InstagramAdapter(BasePlatformAdapter):
    def publish_post(self, platform_account, post_variant) -> PublishResult:
        raise NotImplementedError('Phase 2')

    def delete_post(self, platform_account, platform_post_id: str) -> bool:
        raise NotImplementedError('Phase 2')

    def fetch_account_metrics(self, platform_account) -> AccountMetrics:
        raise NotImplementedError('Phase 2')

    def refresh_token(self, platform_account):
        raise NotImplementedError('Phase 2')

    def validate_content(self, post_variant) -> list[str]:
        raise NotImplementedError('Phase 2')
