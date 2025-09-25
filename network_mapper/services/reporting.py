import logging
from ..models.network import Network


class ReportingService:
    """A service responsible for generating reports from network data."""

    def generate_mermaid_diagram(self, network: Network) -> str:
        """
        Generates a Mermaid diagram string from a Network object.

        Args:
            network: The Network object containing the topology data.

        Returns:
            A string containing the Mermaid diagram syntax.
        """
        logging.info("Generating Mermaid diagram...")
        if not network or not network.subnets:
            return "graph TD\n    A[No network data to display]"

        lines = ["graph TD"]

        # Sanitize IP for use as a node ID
        def sanitize_id(text: str) -> str:
            return text.replace('.', '_').replace('/', '_')

        for subnet in network.subnets:
            subnet_id = sanitize_id(subnet.cidr)
            lines.append(f'    subgraph "Subnet: {subnet.cidr}"')
            lines.append("        direction LR")

            if not subnet.hosts:
                lines.append(f"        {subnet_id}_empty[No hosts with open ports found]")
            else:
                for host in subnet.hosts:
                    host_id = sanitize_id(host.ip_address)
                    hostname_label = f"<br/><i>{host.hostname}</i>" if host.hostname else ""
                    lines.append(f'        {host_id}["{host.ip_address}{hostname_label}"]')

            lines.append("    end")

        for subnet in network.subnets:
            for host in subnet.hosts:
                if host.services:
                    host_id = sanitize_id(host.ip_address)
                    service_subgraph_id = f"services_for_{host_id}"
                    lines.append(f'    subgraph "Services on {host.ip_address}"')
                    for service in host.services:
                        service_id = f"{host_id}_p{service.port}"
                        service_details = f"<br/>{service.product or ''} {service.version or ''}".strip()
                        service_label = f"{service.port}/{service.protocol} ({service.name or 'unknown'}){service_details}"
                        lines.append(f'        {service_id}["{service_label}"]')
                        lines.append(f"    {host_id} --> {service_id}")
                    lines.append("    end")

        logging.info("Mermaid diagram generated successfully.")
        return "\n".join(lines)
