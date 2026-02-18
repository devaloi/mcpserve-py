"""Resource provider interface and registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class ResourceProvider(Protocol):
    """Protocol for resource providers."""

    def list_resources(self) -> list[dict[str, Any]]: ...
    def read_resource(self, uri: str) -> dict[str, Any] | None: ...


@dataclass(frozen=True, slots=True)
class ResourceDefinition:
    """A single resource entry."""

    uri: str
    name: str
    description: str
    mime_type: str = "text/plain"

    def to_dict(self) -> dict[str, Any]:
        return {
            "uri": self.uri,
            "name": self.name,
            "description": self.description,
            "mimeType": self.mime_type,
        }


class ResourceRegistry:
    """Registry of resource providers."""

    def __init__(self) -> None:
        self._providers: list[ResourceProvider] = []

    def add_provider(self, provider: ResourceProvider) -> None:
        """Add a resource provider."""
        self._providers.append(provider)

    def list_resources(self) -> list[dict[str, Any]]:
        """List all resources from all providers."""
        resources: list[dict[str, Any]] = []
        for provider in self._providers:
            resources.extend(provider.list_resources())
        return resources

    def read_resource(self, uri: str) -> dict[str, Any] | None:
        """Read a resource by URI, trying each provider."""
        for provider in self._providers:
            result = provider.read_resource(uri)
            if result is not None:
                return result
        return None
