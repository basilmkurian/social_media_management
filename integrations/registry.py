from integrations.instagram import InstagramAdapter
from integrations.linkedin import LinkedInAdapter
from integrations.twitter import TwitterAdapter

ADAPTER_REGISTRY: dict[str, type] = {
    'twitter': TwitterAdapter,
    'instagram': InstagramAdapter,
    'linkedin': LinkedInAdapter,
}


def get_adapter(platform_slug: str):
    cls = ADAPTER_REGISTRY.get(platform_slug)
    if not cls:
        raise ValueError(f'No adapter registered for platform: {platform_slug}')
    return cls()
