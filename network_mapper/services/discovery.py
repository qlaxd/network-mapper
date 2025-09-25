import shutil
import nmap3
import netifaces
import logging
import os
import re
import subprocess
import platform
from typing import List, Dict, Any, Set

from ..models.host import Host
from ..models.network import Network, Subnet
from ..models.service import Service
from ..utils.helpers import is_private_ip


class DiscoveryService:
    """A service responsible for all network discovery operations."""

    _NMAP_SCAN_TYPE_FULL = "-sV"
    _NMAP_ARGS_FULL = "-T4 -Pn"
    _NMAP_SCAN_TYPE_FAST_ROOT = "-sS"
    _NMAP_SCAN_TYPE_FAST_USER = "-sT"
    _NMAP_ARGS_FAST = "-T4 -Pn --top-ports 100"
    _IP_REGEX = re.compile(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b")

    def __init__(self):
        """Initializes the DiscoveryService and checks for dependencies."""
        if not shutil.which("nmap"):
            raise EnvironmentError("nmap is not installed or not in the system's PATH.")
        
        self._traceroute_cmd = "tracert" if platform.system() == "Windows" else "traceroute"
        if not shutil.which(self._traceroute_cmd):
            raise EnvironmentError(f"{self._traceroute_cmd} is not installed or not in the system's PATH.")

        self._nmap_tech = nmap3.NmapScanTechniques()

    def discover_network_topology(self, profile: str) -> Network:
        """
        Orchestrates the entire network discovery process.
        """
        network = Network()
        
        # 1. Discover local and remote subnets
        local_subnets = self._get_local_subnets()
        remote_subnets = self._find_remote_subnets()
        
        all_subnets = local_subnets.union(remote_subnets)
        logging.info(f"Combined list of subnets to scan: {list(all_subnets)}")

        # 2. Scan all discovered subnets
        for subnet_cidr in all_subnets:
            subnet_obj = self._scan_subnet(subnet_cidr, profile)
            if subnet_obj:
                network.subnets.append(subnet_obj)

        return network

    def _find_remote_subnets(self) -> Set[str]:
        """
        Uses traceroute to discover routers and infer remote subnets.
        """
        logging.info(f"Running {self._traceroute_cmd} to find remote subnets...")
        remote_subnets = set()
        try:
            # Using a common public DNS server as the target
            process = subprocess.run([self._traceroute_cmd, "8.8.8.8"], capture_output=True, text=True, timeout=60)
            output = process.stdout
            logging.debug(f"{self._traceroute_cmd} output:\n{output}")

            # Find all IP addresses in the output
            found_ips = self._IP_REGEX.findall(output)
            for ip in found_ips:
                if is_private_ip(ip):
                    # Heuristic: assume a /24 subnet for any private IP found
                    subnet_parts = ip.split('.')
                    remote_subnet = f"{subnet_parts[0]}.{subnet_parts[1]}.{subnet_parts[2]}.0/24"
                    if remote_subnet not in remote_subnets:
                        logging.info(f"Discovered potential remote subnet from router {ip}: {remote_subnet}")
                        remote_subnets.add(remote_subnet)
        except FileNotFoundError:
            logging.error(f"{self._traceroute_cmd} command not found.")
        except subprocess.TimeoutExpired:
            logging.warning(f"{self._traceroute_cmd} timed out. Could not discover remote subnets.")
        except Exception:
            logging.exception(f"An error occurred during {self._traceroute_cmd}.")
        
        return remote_subnets

    def _scan_subnet(self, subnet_cidr: str, profile: str) -> Subnet | None:
        """Scans a single subnet for hosts and their services."""
        # ... (rest of the method is unchanged)
        logging.info(f"Scanning subnet: {subnet_cidr} with '{profile}' profile...")
        subnet_obj = Subnet(cidr=subnet_cidr)
        
        if profile == 'full':
            scan_type = self._NMAP_SCAN_TYPE_FULL
            scan_args = self._NMAP_ARGS_FULL
        else:
            if os.geteuid() == 0:
                scan_type = self._NMAP_SCAN_TYPE_FAST_ROOT
            else:
                scan_type = self._NMAP_SCAN_TYPE_FAST_USER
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
        # ... (method is unchanged)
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

    def _get_local_subnets(self) -> Set[str]:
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
        return subnets
