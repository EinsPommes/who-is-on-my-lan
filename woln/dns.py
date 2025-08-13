"""
DNS and mDNS utilities for extended hostname resolution.
"""

import socket
import subprocess
import platform
from typing import Optional


def resolve_mdns_name(ip: str) -> Optional[str]:
    """
    Attempts to determine mDNS name (Bonjour/Avahi).
    Best-effort, doesn't work everywhere.
    
    Args:
        ip: IP address
        
    Returns:
        mDNS name or None
    """
    try:
        system = platform.system().lower()
        
        if system == "darwin":  # macOS
            # Use dns-sd
            cmd = ["dns-sd", "-q", ip, "PTR"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            
            if result.returncode == 0:
                # Parse output for .local names
                for line in result.stdout.split('\n'):
                    if '.local.' in line and 'PTR' in line:
                        parts = line.split()
                        for part in parts:
                            if part.endswith('.local.'):
                                return part.rstrip('.')
                                
        elif system == "linux":
            # Try avahi-resolve-address
            cmd = ["avahi-resolve-address", ip]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            
            if result.returncode == 0:
                output = result.stdout.strip()
                if output and '.local' in output:
                    # Format: "192.168.1.10    hostname.local"
                    parts = output.split()
                    if len(parts) >= 2:
                        return parts[1]
                        
    except Exception:
        pass
        
    return None


def resolve_netbios_name(ip: str) -> Optional[str]:
    """
    Attempts to determine NetBIOS name (Windows networks).
    
    Args:
        ip: IP address
        
    Returns:
        NetBIOS name or None
    """
    try:
        system = platform.system().lower()
        
        if system == "windows":
            # Use nbtstat
            cmd = ["nbtstat", "-A", ip]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            
            if result.returncode == 0:
                # Parse NetBIOS table
                lines = result.stdout.split('\n')
                for line in lines:
                    if '<00>' in line and 'UNIQUE' in line:
                        # Extract computer name
                        parts = line.split()
                        if parts:
                            name = parts[0].strip()
                            if name and not name.startswith('<'):
                                return name
                                
        else:
            # Try nmblookup (Samba tools)
            cmd = ["nmblookup", "-A", ip]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
            
            if result.returncode == 0:
                # Similar parsing as Windows
                for line in result.stdout.split('\n'):
                    if '<00>' in line and not line.strip().startswith('<'):
                        parts = line.split()
                        if parts:
                            name = parts[0].strip()
                            if name:
                                return name
                                
    except Exception:
        pass
        
    return None


def enhanced_hostname_lookup(ip: str) -> Optional[str]:
    """
    Enhanced hostname resolution with various methods.
    
    Args:
        ip: IP address
        
    Returns:
        Best found hostname or None
    """
    # 1. Standard reverse DNS
    try:
        hostname = socket.gethostbyaddr(ip)[0]
        if hostname and hostname != ip and not hostname.startswith('ip-'):
            return hostname
    except Exception:
        pass
    
    # 2. Try mDNS (.local names)
    mdns_name = resolve_mdns_name(ip)
    if mdns_name:
        return mdns_name
    
    # 3. Try NetBIOS (Windows networks)
    netbios_name = resolve_netbios_name(ip)
    if netbios_name:
        return netbios_name
    
    return None
