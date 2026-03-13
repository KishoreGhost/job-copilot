from typing import Dict, Type, List
from app.adapters.base import JobPlatform


class PlatformRegistry:
    """Registry of available job platform adapters."""

    _platforms: Dict[str, Type[JobPlatform]] = {}

    @classmethod
    def register(cls, name: str, platform_class: Type[JobPlatform]):
        cls._platforms[name.lower()] = platform_class

    @classmethod
    def get(cls, name: str) -> JobPlatform:
        platform_class = cls._platforms.get(name.lower())
        if not platform_class:
            available = ", ".join(cls._platforms.keys())
            raise ValueError(
                f"Unknown platform '{name}'. Available: {available}"
            )
        return platform_class()

    @classmethod
    def list_platforms(cls) -> List[str]:
        return list(cls._platforms.keys())


def _register_defaults():
    """Register built-in platform adapters."""
    from app.adapters.naukri import NaukriAdapter
    PlatformRegistry.register("naukri", NaukriAdapter)


_register_defaults()
