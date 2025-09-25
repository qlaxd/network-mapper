from dataclasses import dataclass, field
from typing import List, Optional

from .service import Service


@dataclass
class Host:
    """Represents a single host on the network."""

    ip_address: str
    hostname: Optional[str] = None
    mac_address: Optional[str] = None
    vendor: Optional[str] = None
    os_info: Optional[str] = None
    services: List[Service] = field(default_factory=list)
