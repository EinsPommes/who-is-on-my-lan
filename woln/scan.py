"""
Network scanning: ARP sweep, ping fallback, port scanning
"""

import socket
import subprocess
import platform
import concurrent.futures
import time
from typing import List, Dict, Optional, Set
from dataclasses import dataclass

try:
    from scapy.all import ARP, Ether, srp, conf
    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False

from .net import expand_cidr, is_port_open, resolve_hostname
from .oui import get_vendor
from .const import COMMON_PORTS, DEFAULT_TIMEOUT, DEFAULT_CONCURRENCY, DEFAULT_ARP_TIMEOUT


@dataclass
class Device:
    """
    Represents a discovered network device.
    """
    ip: str
    mac: Optional[str] = None
    hostname: Optional[str] = None
    vendor: Optional[str] = None
    open_ports: List[int] = None
    services: List[str] = None
    
    def __post_init__(self):
        if self.open_ports is None:
            self.open_ports = []
        if self.services is None:
            self.services = []


class NetworkScanner:
    """
    Main class for network scanning.
    """
    
    def __init__(self, timeout: float = DEFAULT_TIMEOUT, 
                 concurrency: int = DEFAULT_CONCURRENCY):
        self.timeout = timeout
        self.concurrency = concurrency
        self.arp_timeout = DEFAULT_ARP_TIMEOUT
        
    def scan_network(self, cidr: str, scan_ports: bool = False, 
                    port_list: Optional[List[int]] = None) -> List[Device]:
        """
        Scans network for active devices.
        
        Args:
            cidr: Network in CIDR notation
            scan_ports: Whether ports should be scanned
            port_list: List of specific ports (default: COMMON_PORTS)
            
        Returns:
            List of discovered devices
        """
        devices = []
        
        # First try ARP scan
        if SCAPY_AVAILABLE:
            try:
                devices = self._arp_scan(cidr)
            except Exception:
                # On errors (e.g. missing permissions) ping fallback
                devices = self._ping_scan(cidr)
        else:
            # Without scapy only ping scan
            devices = self._ping_scan(cidr)
        
        # Additional TCP discovery for devices that don't respond to ARP/ping
        tcp_devices = self._tcp_discovery_scan(cidr)
        
        # Merge results, avoiding duplicates
        for tcp_device in tcp_devices:
            if not any(d.ip == tcp_device.ip for d in devices):
                devices.append(tcp_device)
        
        if not devices:
            return []
        
        # Hostname resolution in parallel
        devices = self._resolve_hostnames(devices)
        
        # Vendor lookup for MACs
        for device in devices:
            if device.mac:
                device.vendor = get_vendor(device.mac)
        
        # Port scanning if requested
        if scan_ports:
            ports = port_list if port_list else list(COMMON_PORTS.keys())
            devices = self._scan_ports(devices, ports)
        
        return sorted(devices, key=lambda d: socket.inet_aton(d.ip))
    
    def _arp_scan(self, cidr: str) -> List[Device]:
        """
        ARP scan with scapy (often requires root privileges).
        """
        devices = []
        
        try:
            # Scapy configuration for better performance
            conf.verb = 0  # No verbose output
            
            # Multiple ARP scan attempts for better coverage
            for attempt in range(2):  # Two attempts
                # ARP request for entire subnet
                arp_request = ARP(pdst=cidr)
                broadcast = Ether(dst="ff:ff:ff:ff:ff:ff")
                arp_request_broadcast = broadcast / arp_request
                
                # Send and collect responses with longer timeout
                timeout = self.arp_timeout * (attempt + 1)  # Increase timeout on retry
                answered_list = srp(arp_request_broadcast, timeout=timeout, verbose=False, retry=2)[0]
                
                for element in answered_list:
                    ip = element[1].psrc
                    mac = element[1].hwsrc.upper()
                    
                    # Avoid duplicates
                    if not any(d.ip == ip for d in devices):
                        device = Device(ip=ip, mac=mac)
                        devices.append(device)
                
                # Small delay between attempts
                if attempt == 0 and len(answered_list) > 0:
                    time.sleep(0.1)
                    
        except Exception:
            # Return empty list on errors
            pass
            
        return devices
    
    def _ping_scan(self, cidr: str) -> List[Device]:
        """
        Ping scan as fallback (works without root privileges).
        """
        ips = expand_cidr(cidr)
        devices = []
        
        # Ping in parallel with higher concurrency for ping
        ping_concurrency = min(self.concurrency * 2, 200)  # More aggressive for ping
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=ping_concurrency) as executor:
            future_to_ip = {executor.submit(self._ping_host, ip): ip for ip in ips}
            
            for future in concurrent.futures.as_completed(future_to_ip):
                ip = future_to_ip[future]
                try:
                    if future.result():
                        # Try to get MAC from ARP cache
                        mac = self._get_mac_from_arp_cache(ip)
                        device = Device(ip=ip, mac=mac)
                        devices.append(device)
                except Exception:
                    pass
        
        return devices
    
    def _tcp_discovery_scan(self, cidr: str) -> List[Device]:
        """
        TCP discovery scan for devices that don't respond to ARP/ping.
        Scans common ports to discover "stealth" devices.
        """
        ips = expand_cidr(cidr)
        devices = []
        
        # Common ports that are likely to be open
        discovery_ports = [22, 23, 53, 80, 135, 139, 443, 445, 993, 995, 3389, 5353, 8080]
        
        # Create IP/port combinations for discovery
        scan_targets = []
        for ip in ips:
            for port in discovery_ports[:5]:  # Only scan first 5 ports for discovery
                scan_targets.append((ip, port))
        
        # Track which IPs respond
        responding_ips = set()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            future_to_target = {
                executor.submit(is_port_open, ip, port, 0.5): (ip, port)
                for ip, port in scan_targets
            }
            
            for future in concurrent.futures.as_completed(future_to_target):
                ip, port = future_to_target[future]
                try:
                    if future.result():
                        responding_ips.add(ip)
                except Exception:
                    pass
        
        # Create devices for responding IPs
        for ip in responding_ips:
            # Try to get MAC from ARP cache
            mac = self._get_mac_from_arp_cache(ip)
            device = Device(ip=ip, mac=mac)
            devices.append(device)
        
        return devices
    
    def _ping_host(self, ip: str) -> bool:
        """
        Pings single host with multiple attempts.
        """
        try:
            system = platform.system().lower()
            
            # Try multiple ping methods for better coverage
            ping_methods = []
            
            if system == "windows":
                ping_methods = [
                    ["ping", "-n", "1", "-w", "500", ip],  # Fast ping
                    ["ping", "-n", "2", "-w", "1000", ip]  # Slower backup
                ]
            else:
                ping_methods = [
                    ["ping", "-c", "1", "-W", "1", ip],     # Fast ping
                    ["ping", "-c", "2", "-W", "2", ip],     # Slower backup
                    ["ping", "-c", "1", "-i", "0.2", ip]   # Rapid ping
                ]
            
            # Try each method until one succeeds
            for cmd in ping_methods:
                try:
                    result = subprocess.run(cmd, capture_output=True, timeout=3)
                    if result.returncode == 0:
                        return True
                except:
                    continue
                    
            return False
            
        except Exception:
            return False
    
    def _get_mac_from_arp_cache(self, ip: str) -> Optional[str]:
        """
        Attempts to get MAC address from ARP cache.
        """
        try:
            system = platform.system().lower()
            
            if system == "windows":
                cmd = ["arp", "-a", ip]
            else:
                cmd = ["arp", "-n", ip]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            
            if result.returncode == 0:
                output = result.stdout
                # Simple MAC extraction (various formats)
                import re
                mac_pattern = r'([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})'
                match = re.search(mac_pattern, output)
                if match:
                    return match.group(0).upper().replace('-', ':')
                    
        except Exception:
            pass
            
        return None
    
    def _resolve_hostnames(self, devices: List[Device]) -> List[Device]:
        """
        Resolves hostnames in parallel.
        """
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            future_to_device = {
                executor.submit(resolve_hostname, device.ip, 1.0): device 
                for device in devices
            }
            
            for future in concurrent.futures.as_completed(future_to_device):
                device = future_to_device[future]
                try:
                    hostname = future.result()
                    if hostname:
                        device.hostname = hostname
                except Exception:
                    pass
        
        return devices
    
    def _scan_ports(self, devices: List[Device], ports: List[int]) -> List[Device]:
        """
        Scans ports for all devices in parallel.
        """
        # Collect all IP/port combinations
        scan_tasks = []
        for device in devices:
            for port in ports:
                scan_tasks.append((device.ip, port))
        
        # Scan in parallel
        open_ports_map = {}  # ip -> [ports]
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            future_to_task = {
                executor.submit(is_port_open, ip, port, self.timeout): (ip, port)
                for ip, port in scan_tasks
            }
            
            for future in concurrent.futures.as_completed(future_to_task):
                ip, port = future_to_task[future]
                try:
                    if future.result():
                        if ip not in open_ports_map:
                            open_ports_map[ip] = []
                        open_ports_map[ip].append(port)
                except Exception:
                    pass
        
        # Add results to devices
        for device in devices:
            if device.ip in open_ports_map:
                device.open_ports = sorted(open_ports_map[device.ip])
                device.services = [
                    COMMON_PORTS.get(port, f"Port {port}")
                    for port in device.open_ports
                ]
        
        return devices
