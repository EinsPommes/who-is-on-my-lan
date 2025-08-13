"""
Constants and configuration for woln
"""

# Standard ports for quick service check
COMMON_PORTS = {
    22: "SSH",
    23: "Telnet", 
    53: "DNS",
    80: "HTTP",
    135: "RPC",
    139: "NetBIOS",
    443: "HTTPS",
    445: "SMB",
    993: "IMAPS",
    995: "POP3S",
    3389: "RDP",
    5353: "mDNS",
    8080: "HTTP-Alt",
    8443: "HTTPS-Alt"
}

# Default values
DEFAULT_TIMEOUT = 0.3  # 300ms for port scans
DEFAULT_CONCURRENCY = 100  # More aggressive for comprehensive scanning
DEFAULT_ARP_TIMEOUT = 2.0  # ARP-Request Timeout
DEFAULT_DNS_TIMEOUT = 1.0  # DNS-Lookup Timeout

# UI strings (German/English)
STRINGS = {
    "en": {
        "scanning": "Scanning network",
        "found_devices": "Found devices",
        "no_devices": "No devices found",
        "error_no_interface": "No active network interface found",
        "error_permission": "Missing permission for ARP scan. Trying ping fallback",
        "updating_oui": "Updating OUI database",
        "oui_updated": "OUI database updated",
        "oui_failed": "OUI update failed, using local database",
        "hint_sudo": "Hint: Run with 'sudo' for better results",
        "columns": {
            "ip": "IP",
            "hostname": "Hostname", 
            "mac": "MAC",
            "vendor": "Vendor",
            "ports": "Ports",
            "notes": "Notes"
        }
    },
    "de": {
        "scanning": "Scanne Netzwerk",
        "found_devices": "Gefundene Geräte",
        "no_devices": "Keine Geräte gefunden",
        "error_no_interface": "Kein aktives Netzwerk-Interface gefunden",
        "error_permission": "Fehlende Berechtigung für ARP-Scan. Versuche Ping-Fallback",
        "updating_oui": "Aktualisiere OUI-Datenbank",
        "oui_updated": "OUI-Datenbank aktualisiert",
        "oui_failed": "OUI-Update fehlgeschlagen, verwende lokale Datenbank",
        "hint_sudo": "Tipp: Für bessere Ergebnisse mit 'sudo' ausführen",
        "columns": {
            "ip": "IP",
            "hostname": "Hostname", 
            "mac": "MAC",
            "vendor": "Hersteller",
            "ports": "Ports",
            "notes": "Hinweise"
        }
    }
}

# OUI-Update URL (IEEE Registration Authority)
OUI_UPDATE_URL = "http://standards-oui.ieee.org/oui/oui.csv"
