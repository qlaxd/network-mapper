import shutil
import nmap3
import netifaces
import logging
import os
from typing import List, Dict, Any

from ..models.host import Host
from ..models.network import Network, Subnet
from ..models.service import Service


class DiscoveryService:
    """A service responsible for all network discovery operations."""

    # -T4 for faster execution, -Pn to treat all hosts as online
    _NMAP_SCAN_TYPE_FULL = "-sV"
    _NMAP_ARGS_FULL = "-T4 -Pn"
    _NMAP_SCAN_TYPE_FAST_ROOT = "-sS"
    _NMAP_SCAN_TYPE_FAST_USER = "-sT"
    _NMAP_ARGS_FAST = "-T4 -Pn --top-ports 100"

    def __init__(self):
        """Initializes the DiscoveryService and checks for dependencies."""
        if not shutil.which("nmap"):
            raise EnvironmentError("nmap is not installed or not in the system's PATH.")
        self._nmap_tech = nmap3.NmapScanTechniques()

    def discover_network_topology(self, profile: str) -> Network:
        """
        Orchestrates the entire network discovery process.

        Args:
            profile: The scan profile ('fast' or 'full').

        Returns:
            A Network object representing the discovered topology.
        """
        network = Network()
        local_subnets = self._get_local_subnets()

        for subnet_cidr in local_subnets:
            subnet_obj = self._scan_subnet(subnet_cidr, profile)
            if subnet_obj:
                network.subnets.append(subnet_obj)

        # TODO: Implement recursive discovery of other subnets via traceroute

        return network

    def _scan_subnet(self, subnet_cidr: str, profile: str) -> Subnet | None:
        """
        Scans a single subnet for hosts and their services based on the chosen profile.

        Args:
            subnet_cidr: The subnet to scan in CIDR notation.
            profile: The scan profile ('fast' or 'full').

        Returns:
            A Subnet object populated with hosts and services, or None on error.
        """
        logging.info(f"Scanning subnet: {subnet_cidr} with '{profile}' profile...")
        subnet_obj = Subnet(cidr=subnet_cidr)
        
        if profile == 'full':
            scan_type = self._NMAP_SCAN_TYPE_FULL
            scan_args = self._NMAP_ARGS_FULL
        else:
            # Adapt scan type based on user privileges
            if os.geteuid() == 0:
                scan_type = self._NMAP_SCAN_TYPE_FAST_ROOT
            else:
                scan_type = self._NMAP_SCAN_TYPE_FAST_USER
                logging.info(f"Not running as root. Falling back to slower TCP Connect scan ({scan_type}).")
            scan_args = self._NMAP_ARGS_FAST

        try:
            logging.debug(f"Executing nmap with: scan_type='{scan_type}', args='{scan_args}'")
            results = self._nmap_tech.scan_command(scan_type=scan_type, target=subnet_cidr, args=scan_args)

            for ip, data in results.items():
                if not isinstance(data, dict) or 'state' not in data or data['state'] != 'up':
                    continue

                host = self._parse_host_data(ip, data)
                if host.services:
                    subnet_obj.hosts.append(host)

            logging.info(f"Scan complete. Found {len(subnet_obj.hosts)} live hosts with open ports in {subnet_cidr}.")
            return subnet_obj
        except Exception:
            logging.exception(f"An error occurred while scanning subnet {subnet_cidr}.")
            return None

    def _parse_host_data(self, ip: str, data: Dict[str, Any]) -> Host:
        """
        Parses the nmap result dictionary for a single host into a Host object.
        """
        mac_address = data.get('macaddress', {}).get('addr') if data.get('macaddress') else None
        vendor = data.get('macaddress', {}).get('vendor') if data.get('macaddress') else None
        hostname = (data.get('hostname') or [{}])[0].get('name')

        host = Host(
            ip_address=ip,
            hostname=hostname,
            mac_address=mac_address,
            vendor=vendor
        )

        for port_data in data.get('ports', []):
            if port_data.get('state') == 'open':
                service_info = port_data.get('service', {})
                service = Service(
                    port=int(port_data.get('portid', -1)),
                    protocol=port_data.get('protocol'),
                    state=port_data.get('state'),
                    name=service_info.get('name'),
                    product=service_info.get('product'),
                    version=service_info.get('version')
                )
                host.services.append(service)
        
        return host

    def _get_local_subnets(self) -> List[str]:
        """
        Identifies the local subnets of the machine running the script.
        """
        logging.info("Discovering local subnets...")
        subnets = set()
        for interface in netifaces.interfaces():
            try:
                addr_info = netifaces.ifaddresses(interface).get(netifaces.AF_INET, [])
                for addr in addr_info:
                    if 'netmask' in addr and 'addr' in addr and not addr['addr'].startswith("127."):
                        ip = addr['addr']
                        netmask = addr['netmask']
                        prefix = sum(bin(int(x)).count('1') for x in netmask.split('.'))
                        ip_parts = [int(p) for p in ip.split('.')]
                        mask_parts = [int(p) for p in netmask.split('.')]
                        net_parts = [str(ip_parts[i] & mask_parts[i]) for i in range(4)]
                        network_addr = ".".join(net_parts)
                        subnets.add(f"{network_addr}/{prefix}")
            except (ValueError, KeyError):
                logging.debug(f"Could not process interface {interface}, likely no IPv4 address.")
                continue
        logging.info(f"Found local subnets: {list(subnets)}")
        return list(subnets)
