import shutil
import nmap3
import netifaces
import logging
import os
import re
import subprocess
import platform
from typing import List, Dict, Any, Set, Optional

from ..models.host import Host
from ..models.network import Network, Subnet
from ..models.service import Service


class DiscoveryService:
    """A service responsible for all network discovery operations."""

    _NMAP_SCAN_TYPE_FULL = "-sV"
    _NMAP_ARGS_FULL = "-T4 -Pn"
    _NMAP_SCAN_TYPE_FAST_ROOT = "-sS"
    _NMAP_SCAN_TYPE_FAST_USER = "-sT"
    _NMAP_ARGS_FAST = "-T4 -Pn --top-ports 100"
    _CIDR_REGEX = re.compile(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}/[0-9]{1,2}\b")

    def __init__(self):
        """Initializes the DiscoveryService and checks for dependencies."""
        if not shutil.which("nmap"):
            raise EnvironmentError("nmap is not installed or not in the system's PATH.")
        
        self._route_cmd = ["ip", "route"] if platform.system() == "Linux" else ["route", "print"]
        if not shutil.which(self._route_cmd[0]):
            logging.warning(f"Routing command '{self._route_cmd[0]}' not found. Subnet discovery will be limited.")

        self._nmap_tech = nmap3.NmapScanTechniques()

    def discover_network_topology(self, profile: str, user_targets: Optional[str] = None) -> Network:
        """
        Orchestrates the entire network discovery process.
        """
        network = Network()
        
        # 1. Get initial subnets from all automatic and manual sources
        local_subnets = self._get_local_subnets()
        routed_subnets = self._find_routed_subnets()
        user_provided_subnets = self._parse_user_targets(user_targets)

        # 2. Combine all sources
        all_subnets = local_subnets.union(routed_subnets).union(user_provided_subnets)
        logging.info(f"Final combined list of subnets to scan: {list(all_subnets)}")

        # 3. Scan all discovered subnets
        for subnet_cidr in all_subnets:
            subnet_obj = self._scan_subnet(subnet_cidr, profile)
            if subnet_obj:
                network.subnets.append(subnet_obj)

        return network

    def _parse_user_targets(self, user_targets: Optional[str]) -> Set[str]:
        if not user_targets:
            return set()
        
        targets = {t.strip() for t in user_targets.split(',')}
        logging.info(f"User provided {len(targets)} target(s): {targets}")
        return targets

    def _find_potential_subnets_by_probing(self, known_ips: Set[str]) -> Set[str]:
        """Probes for gateways in parent subnets to find more networks."""
        logging.info("Probing for potential gateways in parent subnets...")
        potential_gateways = set()
        probed_subnets = set()

        for ip in known_ips:
            try:
                ip_obj = ipaddress.ip_address(ip)
                if not ip_obj.is_private:
                    continue
                
                parent_net = ipaddress.ip_network(f"{ip}/16", strict=False)
                for i in range(256):
                    potential_gateways.add(str(parent_net.network_address + (i * 256) + 1))

            except ValueError:
                continue

        if not potential_gateways:
            return set()

        logging.info(f"Pinging {len(potential_gateways)} potential gateways...")
        try:
            # Use the working scan_command for a simple ping scan (-sn)
            results = self._nmap_tech.scan_command(scan_type="-sn", target=list(potential_gateways), args="-T4")
            for ip, data in results.items():
                if isinstance(data, dict) and data.get('state') == 'up':
                    subnet = f"{ip.rsplit('.', 1)[0]}.0/24"
                    logging.info(f"Found active gateway {ip}, adding subnet {subnet} to scan list.")
                    probed_subnets.add(subnet)
        except Exception:
            logging.exception("An error occurred during gateway probing.")

        return probed_subnets

    def _find_routed_subnets(self) -> Set[str]:
        """Discovers subnets from the system's routing table."""
        logging.info(f"Parsing routing table with '{' '.join(self._route_cmd)}'...")
        routed_subnets = set()
        try:
            process = subprocess.run(self._route_cmd, capture_output=True, text=True, timeout=10)
            output = process.stdout
            logging.debug(f"Routing table output:\n{output}")
            found_cidrs = self._CIDR_REGEX.findall(output)
            for cidr in found_cidrs:
                if cidr != "0.0.0.0/0":
                    routed_subnets.add(cidr)
            logging.info(f"Discovered {len(routed_subnets)} subnets from routing table.")
        except Exception:
            logging.exception("An error occurred while parsing the routing table.")
        return routed_subnets

    def _scan_subnet(self, subnet_cidr: str, profile: str) -> Subnet | None:
        logging.info(f"Scanning subnet: {subnet_cidr} with '{profile}' profile...")
        subnet_obj = Subnet(cidr=subnet_cidr)
        if profile == 'full':
            scan_type = self._NMAP_SCAN_TYPE_FULL
            scan_args = self._NMAP_ARGS_FULL
        else:
            if hasattr(os, 'geteuid') and os.geteuid() == 0:
                scan_type = self._NMAP_SCAN_TYPE_FAST_ROOT
            else:
                scan_type = self._NMAP_SCAN_TYPE_FAST_USER
                if hasattr(os, 'geteuid'):
                    logging.info(f"Not running as root. Falling back to slower TCP Connect scan ({scan_type}) for {subnet_cidr}.")
            scan_args = self._NMAP_ARGS_FAST
        try:
            logging.debug(f"Executing nmap with: scan_type='{scan_type}', args='{scan_args}' on target '{subnet_cidr}'")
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
        mac_address = data.get('macaddress', {}).get('addr') if data.get('macaddress') else None
        vendor = data.get('macaddress', {}).get('vendor') if data.get('macaddress') else None
        hostname = (data.get('hostname') or [{}])[0].get('name')
        host = Host(ip_address=ip, hostname=hostname, mac_address=mac_address, vendor=vendor)
        for port_data in data.get('ports', []):
            if port_data.get('state') == 'open':
                service_info = port_data.get('service', {})
                service = Service(port=int(port_data.get('portid', -1)), protocol=port_data.get('protocol'), state=port_data.get('state'), name=service_info.get('name'), product=service_info.get('product'), version=service_info.get('version'))
                host.services.append(service)
        return host

    def _get_local_subnets(self) -> Set[str]:
        """Identifies local subnets from network interfaces."""
        logging.info("Discovering local subnets from network interfaces...")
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
        logging.info(f"Found {len(subnets)} subnets from interfaces: {list(subnets)}")
        return subnets

