"""
OUI (Organizationally Unique Identifier) Lookup for MAC addresses.
Determines vendor based on the first 3 bytes of the MAC address.
"""

import csv
import os
import urllib.request
from pathlib import Path
from typing import Optional, Dict
import tempfile

from .const import OUI_UPDATE_URL


class OUILookup:
    """
    OUI database for MAC address vendor lookup.
    """
    
    def __init__(self):
        self.oui_data: Dict[str, str] = {}
        self._load_local_database()
    
    def _load_local_database(self):
        """
        Loads the embedded OUI database.
        """
        try:
            # Path to local OUI file
            data_dir = Path(__file__).parent.parent / "data"
            oui_file = data_dir / "oui-mini.csv"
            
            if oui_file.exists():
                with open(oui_file, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    next(reader)  # Skip header
                    
                    for row in reader:
                        if len(row) >= 2:
                            # Normalize MAC prefix (uppercase, no separators)
                            mac_prefix = row[0].upper().replace(':', '').replace('-', '')
                            vendor = row[1].strip()
                            self.oui_data[mac_prefix] = vendor
                            
        except Exception:
            # Fallback: Some known vendors hardcoded
            self.oui_data = {
                "001122": "Apple Inc.",
                "AABBCC": "AVM GmbH",
                "001B63": "Apple Inc.",
                "3C0754": "Apple Inc.",
                "001EC2": "Apple Inc.",
                "0050E4": "ASUS",
                "001A92": "ASUS",
                "B827EB": "Raspberry Pi Foundation",
                "DC4A3E": "Raspberry Pi Foundation",
                "E45F01": "Raspberry Pi Foundation",
                "001D60": "Synology Inc.",
                "0011D8": "Synology Inc.",
                "00D04B": "Microsoft Corp.",
                "001DD8": "Microsoft Corp.",
                "7C1E52": "Intel Corp.",
                "001B21": "Intel Corp.",
                "D85D4C": "Samsung Electronics",
                "001632": "Samsung Electronics"
            }
    
    def lookup(self, mac_address: str) -> Optional[str]:
        """
        Looks up vendor for MAC address.
        
        Args:
            mac_address: MAC address (various formats supported)
            
        Returns:
            Vendor name or None
        """
        if not mac_address:
            return None
            
        try:
            # Normalize MAC: only first 6 characters (3 bytes)
            mac_clean = mac_address.upper().replace(':', '').replace('-', '').replace('.', '')
            if len(mac_clean) >= 6:
                prefix = mac_clean[:6]
                return self.oui_data.get(prefix)
                
        except Exception:
            pass
            
        return None
    
    def update_database(self) -> bool:
        """
        Updates OUI database from IEEE.
        
        Returns:
            True on success, False on error
        """
        try:
            # Temporary file for download
            with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.csv') as tmp_file:
                tmp_path = tmp_file.name
            
            # Download OUI data
            urllib.request.urlretrieve(OUI_UPDATE_URL, tmp_path)
            
            # Parse new data
            new_oui_data = {}
            with open(tmp_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                
                for row in reader:
                    if len(row) >= 2:
                        mac_prefix = row[1].upper().replace(':', '').replace('-', '')
                        vendor = row[2].strip() if len(row) > 2 else row[1].strip()
                        
                        # Only meaningful entries
                        if len(mac_prefix) == 6 and vendor:
                            new_oui_data[mac_prefix] = vendor
            
            # Update local file
            data_dir = Path(__file__).parent.parent / "data"
            data_dir.mkdir(exist_ok=True)
            oui_file = data_dir / "oui-mini.csv"
            
            with open(oui_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['MAC_PREFIX', 'VENDOR'])
                
                for mac_prefix, vendor in sorted(new_oui_data.items()):
                    writer.writerow([mac_prefix, vendor])
            
            # Load new data into memory
            self.oui_data = new_oui_data
            
            # Delete temp file
            os.unlink(tmp_path)
            
            return True
            
        except Exception:
            # Clean up temp file
            try:
                os.unlink(tmp_path)
            except:
                pass
            return False


# Global instance
_oui_lookup = None

def get_vendor(mac_address: str) -> Optional[str]:
    """
    Convenience function for vendor lookup.
    """
    global _oui_lookup
    if _oui_lookup is None:
        _oui_lookup = OUILookup()
    return _oui_lookup.lookup(mac_address)


def update_oui_database() -> bool:
    """
    Convenience function for OUI update.
    """
    global _oui_lookup
    if _oui_lookup is None:
        _oui_lookup = OUILookup()
    return _oui_lookup.update_database()
