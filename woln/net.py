"""
Network utilities: Interface detection, subnet determination
"""

import ipaddress
import socket
import platform
from typing import Optional, List, Tuple
import psutil


def get_active_interface() -> Optional[Tuple[str, str, str]]:
    """
    Finds the active network interface with default route.
    
    Returns:
        Tuple[interface_name, ip_address, subnet_cidr] or None
    """
    try:
        # Iterate through all network interfaces
        interfaces = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        
        for interface_name, addresses in interfaces.items():
            # Interface must be active
            if interface_name not in stats or not stats[interface_name].isup:
                continue
                
            # Skip loopback and virtual interfaces
            if interface_name.startswith(('lo', 'docker', 'veth', 'br-')):
                continue
                
            # Find IPv4 address
            for addr in addresses:
                if addr.family == socket.AF_INET:
                    ip = addr.address
                    netmask = addr.netmask
                    
                    # Prefer private IP ranges
                    if _is_private_ip(ip):
                        network = ipaddress.IPv4Network(f"{ip}/{netmask}", strict=False)
                        return interface_name, ip, str(network)
        
        return None
        
    except Exception:
        return None


def get_default_gateway() -> Optional[str]:
    """
    Determines the default gateway IP.
    """
    try:
        # Platform-specific gateway detection
        if platform.system() == "Windows":
            import subprocess
            result = subprocess.run(['route', 'print', '0.0.0.0'], 
                                  capture_output=True, text=True)
            # Windows route parsing would be implemented here
            
        else:  # Linux/macOS
            import subprocess
            result = subprocess.run(['ip', 'route', 'show', 'default'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if 'default via' in line:
                        parts = line.split()
                        if len(parts) >= 3:
                            return parts[2]
                            
    except Exception:
        pass
        
    return None


def _is_private_ip(ip: str) -> bool:
    """
    Checks if IP address is in private range.
    """
    try:
        ip_obj = ipaddress.IPv4Address(ip)
        return ip_obj.is_private
    except Exception:
        return False


def expand_cidr(cidr: str) -> List[str]:
    """
    Expands CIDR notation to list of IP addresses.
    
    Args:
        cidr: Network in CIDR notation (e.g. "192.168.1.0/24")
        
    Returns:
        List of IP addresses as strings
    """
    try:
        network = ipaddress.IPv4Network(cidr, strict=False)
        
        # For very large networks (>/16) limit to reasonable size
        if network.num_addresses > 65536:  # Larger than /16
            # Only scan first 4096 addresses for performance
            all_ips = list(network)[:4096]
        else:
            # Scan ALL addresses in network (including network and broadcast)
            all_ips = list(network)
            
        return [str(ip) for ip in all_ips]
        
    except Exception:
        return []


def is_port_open(ip: str, port: int, timeout: float = 0.3) -> bool:
    """
    Checks if port on IP is reachable (TCP Connect).
    
    Args:
        ip: Target IP address
        port: Port number
        timeout: Timeout in seconds
        
    Returns:
        True if port is open, False otherwise
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
        
    except Exception:
        return False


def resolve_hostname(ip: str, timeout: float = 1.0) -> Optional[str]:
    """
    Resolves IP to hostname (reverse DNS).
    
    Args:
        ip: IP address
        timeout: DNS timeout in seconds
        
    Returns:
        Hostname or None
    """
    try:
        # Set socket timeout
        old_timeout = socket.getdefaulttimeout()
        socket.setdefaulttimeout(timeout)
        
        hostname = socket.gethostbyaddr(ip)[0]
        
        # Reset timeout
        socket.setdefaulttimeout(old_timeout)
        
        # Only return meaningful hostnames
        if hostname and hostname != ip and not hostname.startswith('ip-'):
            return hostname
            
    except Exception:
        pass
    finally:
        socket.setdefaulttimeout(None)
        
    return None
