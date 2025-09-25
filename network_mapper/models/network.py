from dataclasses import dataclass, field
from typing import List

from .host import Host


@dataclass
class Subnet:
    """Represents a single subnet."""

    cidr: str
    hosts: List[Host] = field(default_factory=list)


@dataclass
class Network:
    """Represents the entire discovered network topology."""

    subnets: List[Subnet] = field(default_factory=list)
