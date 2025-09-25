import logging
from typing import Optional
from .discovery import DiscoveryService
from .reporting import ReportingService


class OrchestratorService:
    """
    Orchestrates the entire workflow by coordinating the different services.
    """

    def __init__(self):
        """Initializes all necessary services."""
        logging.info("Orchestrator: Initializing services...")
        self._discovery_service = DiscoveryService()
        self._reporting_service = ReportingService()
        logging.info("Orchestrator: Services initialized.")

    def run(self, output_file: str, profile: str, targets: Optional[str] = None):
        """
        Executes the main application logic.

        Args:
            output_file: The path to save the generated report.
            profile: The scan profile to use ('fast' or 'full').
            targets: An optional comma-separated string of target subnets.
        """
        logging.info("Orchestrator: Starting main workflow.")

        # 1. Discover the network topology
        logging.info("Orchestrator: Delegating to DiscoveryService.")
        network_topology = self._discovery_service.discover_network_topology(
            profile=profile, user_targets=targets
        )
        logging.info("Orchestrator: Received topology data from DiscoveryService.")

        # --- For debugging: Print the discovered data ---
        if logging.getLogger().isEnabledFor(logging.DEBUG):
            logging.debug("--- Discovered Topology (Debug) ---")
            if not network_topology.subnets:
                logging.debug("No subnets discovered.")
            else:
                for subnet in network_topology.subnets:
                    logging.debug(f"Subnet: {subnet.cidr} ({len(subnet.hosts)} hosts)")
                    for host in subnet.hosts:
                        logging.debug(f"  - Host: {host.ip_address} ({host.hostname or 'N/A'}) MAC: {host.mac_address or 'N/A'}")
                        for service in host.services:
                            service_details = f"{service.product or ''} {service.version or ''}".strip()
                            logging.debug(f"    - Service: {service.port}/{service.protocol} ({service.name or 'unknown'}) - {service_details}")
            logging.debug("------------------------------------")

        # 2. Generate the report from the topology
        logging.info("Orchestrator: Delegating to ReportingService.")
        report_content = self._reporting_service.generate_mermaid_diagram(network_topology)

        # 3. Save the report to a file
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(report_content)
            logging.info(f"Orchestrator: Report successfully saved to {output_file}")
        except IOError as e:
            logging.exception(f"Failed to write report to file {output_file}: {e}")

        logging.info("Orchestrator: Workflow finished.")
