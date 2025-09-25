from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Service:
    """Represents a single network service on a host."""

    port: int
    protocol: str
    state: str
    name: Optional[str] = None
    product: Optional[str] = None
    version: Optional[str] = None
