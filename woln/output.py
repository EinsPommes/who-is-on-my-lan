"""
Output formatting: Tables with Rich, JSON export
"""

import json
from typing import List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.text import Text

from .scan import Device
from .const import STRINGS


class OutputFormatter:
    """
    Formats scan results for various output formats.
    """
    
    def __init__(self, language: str = "de"):
        self.language = language
        self.strings = STRINGS.get(language, STRINGS["en"])
        self.console = Console()
    
    def show_progress(self, message: str):
        """
        Shows progress spinner for running operations.
        """
        return Progress(
            SpinnerColumn(),
            TextColumn(f"[bold blue]{message}..."),
            console=self.console,
            transient=True
        )
    
    def print_table(self, devices: List[Device], show_ports: bool = False):
        """
        Outputs devices as formatted table.
        
        Args:
            devices: List of discovered devices
            show_ports: Whether port columns should be displayed
        """
        if not devices:
            self.console.print(f"[yellow]{self.strings['no_devices']}[/yellow]")
            return
        
        # Create table
        table = Table(show_header=True, header_style="bold magenta")
        
        # Add columns
        table.add_column(self.strings["columns"]["ip"], style="cyan", width=15)
        table.add_column(self.strings["columns"]["hostname"], style="green", width=20)
        table.add_column(self.strings["columns"]["mac"], style="blue", width=17)
        table.add_column(self.strings["columns"]["vendor"], style="yellow", width=20)
        
        if show_ports:
            table.add_column(self.strings["columns"]["ports"], style="red", width=12)
            table.add_column(self.strings["columns"]["notes"], style="white", width=25)
        
        # Add rows
        for device in devices:
            hostname = device.hostname or "-"
            mac = device.mac or "-"
            vendor = device.vendor or "-"
            
            # Shorten hostname if too long
            if len(hostname) > 18:
                hostname = hostname[:15] + "..."
            
            # Shorten vendor if too long
            if len(vendor) > 18:
                vendor = vendor[:15] + "..."
            
            if show_ports:
                # Format ports
                ports_str = ",".join(map(str, device.open_ports)) if device.open_ports else "-"
                if len(ports_str) > 10:
                    ports_str = ports_str[:7] + "..."
                
                # Format services
                services_str = ", ".join(device.services[:2]) if device.services else "-"
                if len(device.services) > 2:
                    services_str += f" (+{len(device.services)-2})"
                if len(services_str) > 23:
                    services_str = services_str[:20] + "..."
                
                table.add_row(device.ip, hostname, mac, vendor, ports_str, services_str)
            else:
                table.add_row(device.ip, hostname, mac, vendor)
        
        # Header with count
        device_count = len(devices)
        header = f"{self.strings['found_devices']}: {device_count}"
        self.console.print(f"\n[bold green]{header}[/bold green]")
        self.console.print(table)
        self.console.print()
    
    def print_json(self, devices: List[Device]) -> str:
        """
        Outputs devices as JSON.
        
        Args:
            devices: List of discovered devices
            
        Returns:
            JSON string
        """
        data = {
            "scan_results": {
                "device_count": len(devices),
                "devices": []
            }
        }
        
        for device in devices:
            device_data = {
                "ip": device.ip,
                "hostname": device.hostname,
                "mac": device.mac,
                "vendor": device.vendor,
                "open_ports": device.open_ports,
                "services": device.services
            }
            data["scan_results"]["devices"].append(device_data)
        
        json_output = json.dumps(data, indent=2, ensure_ascii=False)
        self.console.print(json_output)
        return json_output
    
    def print_error(self, message: str):
        """
        Outputs error message.
        """
        self.console.print(f"[bold red]Error:[/bold red] {message}")
    
    def print_warning(self, message: str):
        """
        Outputs warning.
        """
        self.console.print(f"[bold yellow]Warning:[/bold yellow] {message}")
    
    def print_info(self, message: str):
        """
        Outputs info message.
        """
        self.console.print(f"[bold blue]Info:[/bold blue] {message}")
    
    def print_success(self, message: str):
        """
        Outputs success message.
        """
        self.console.print(f"[bold green]✓[/bold green] {message}")
    
    def print_hint(self, message: str):
        """
        Outputs hint.
        """
        self.console.print(f"[dim]💡 {message}[/dim]")


def format_devices_compact(devices: List[Device]) -> str:
    """
    Compact text representation for logs/debug.
    """
    if not devices:
        return "No devices found"
    
    lines = []
    for device in devices:
        hostname = f" ({device.hostname})" if device.hostname else ""
        vendor = f" [{device.vendor}]" if device.vendor else ""
        ports = f" Ports: {','.join(map(str, device.open_ports))}" if device.open_ports else ""
        
        line = f"{device.ip}{hostname}{vendor}{ports}"
        lines.append(line)
    
    return "\n".join(lines)
