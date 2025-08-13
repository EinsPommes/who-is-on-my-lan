"""
CLI Interface for woln - Who's On My LAN?
"""

import argparse
import sys
import os
from typing import List, Optional

from . import __version__
from .net import get_active_interface, get_default_gateway
from .scan import NetworkScanner
from .output import OutputFormatter
from .oui import update_oui_database
from .const import COMMON_PORTS, DEFAULT_TIMEOUT, DEFAULT_CONCURRENCY


def create_parser() -> argparse.ArgumentParser:
    """
    Creates the argument parser for the CLI.
    """
    parser = argparse.ArgumentParser(
        prog="woln",
        description="Who's On My LAN? - Scans local networks for active devices",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  woln scan                           # Automatic scan of local network
  woln scan --cidr 192.168.1.0/24    # Scan specific subnet
  woln scan --json                    # Output as JSON
  woln scan --ports 22,80,443         # Scan only specific ports
  woln scan --timeout 500 --concurrency 100  # Performance tuning
  woln oui --update                   # Update OUI database
        """
    )
    
    parser.add_argument(
        "--version", 
        action="version", 
        version=f"woln {__version__}"
    )
    
    parser.add_argument(
        "--lang",
        choices=["de", "en"],
        default="en",
        help="Language for output (default: en)"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose output"
    )
    
    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Scan command
    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan network"
    )
    
    scan_parser.add_argument(
        "--cidr",
        help="Network in CIDR notation (e.g. 192.168.1.0/24). If not specified, will be auto-detected."
    )
    
    scan_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON instead of table"
    )
    
    scan_parser.add_argument(
        "--ports",
        help="Comma-separated list of ports to scan (e.g. 22,80,443)"
    )
    
    scan_parser.add_argument(
        "--timeout",
        type=int,
        default=int(DEFAULT_TIMEOUT * 1000),
        help=f"Timeout for port scans in milliseconds (default: {int(DEFAULT_TIMEOUT * 1000)})"
    )
    
    scan_parser.add_argument(
        "--concurrency",
        type=int,
        default=DEFAULT_CONCURRENCY,
        help=f"Number of parallel threads (default: {DEFAULT_CONCURRENCY})"
    )
    
    scan_parser.add_argument(
        "--no-ports",
        action="store_true",
        help="Don't perform port scans (only IP/MAC/hostname)"
    )
    
    # OUI command
    oui_parser = subparsers.add_parser(
        "oui",
        help="Manage OUI database"
    )
    
    oui_parser.add_argument(
        "--update",
        action="store_true",
        help="Update OUI database from IEEE"
    )
    
    return parser


def auto_detect_network() -> Optional[str]:
    """
    Auto-detects the network to scan.
    """
    interface_info = get_active_interface()
    if interface_info:
        interface_name, ip, cidr = interface_info
        return cidr
    return None


def parse_ports(ports_str: str) -> List[int]:
    """
    Parses port list from string.
    """
    ports = []
    try:
        for port_str in ports_str.split(","):
            port_str = port_str.strip()
            if "-" in port_str:
                # Port range (e.g. "80-90")
                start, end = port_str.split("-", 1)
                start_port = int(start.strip())
                end_port = int(end.strip())
                ports.extend(range(start_port, end_port + 1))
            else:
                # Single port
                ports.append(int(port_str))
    except ValueError:
        raise ValueError(f"Invalid port format: {ports_str}")
    
    return sorted(list(set(ports)))  # Remove duplicates and sort


def cmd_scan(args, formatter: OutputFormatter) -> int:
    """
    Executes network scan.
    """
    # Determine network
    if args.cidr:
        cidr = args.cidr
    else:
        cidr = auto_detect_network()
        if not cidr:
            formatter.print_error("No active network interface found")
            formatter.print_hint("Use --cidr to manually specify a network")
            return 1
    
    if args.verbose:
        formatter.print_info(f"Scanning network: {cidr}")
    
    # Determine port list
    scan_ports = not args.no_ports
    port_list = None
    
    if scan_ports and args.ports:
        try:
            port_list = parse_ports(args.ports)
            if args.verbose:
                formatter.print_info(f"Scanning ports: {port_list}")
        except ValueError as e:
            formatter.print_error(str(e))
            return 1
    
    # Configure scanner
    timeout = args.timeout / 1000.0  # ms to seconds
    scanner = NetworkScanner(timeout=timeout, concurrency=args.concurrency)
    
    # Perform scan
    with formatter.show_progress(formatter.strings["scanning"]):
        try:
            devices = scanner.scan_network(
                cidr=cidr,
                scan_ports=scan_ports,
                port_list=port_list
            )
        except KeyboardInterrupt:
            formatter.print_warning("Scan interrupted")
            return 1
        except Exception as e:
            formatter.print_error(f"Scan failed: {e}")
            if args.verbose:
                import traceback
                traceback.print_exc()
            return 1
    
    # Output results
    if args.json:
        formatter.print_json(devices)
    else:
        formatter.print_table(devices, show_ports=scan_ports)
        
        # Hints for better results
        if not devices:
            formatter.print_hint("Try 'sudo woln scan' for better ARP results")
        elif sys.platform != "win32":  # Unix systems
            try:
                if os.geteuid() != 0:  # Not root
                    formatter.print_hint(formatter.strings["hint_sudo"])
            except AttributeError:
                # geteuid() not available
                pass
    
    return 0


def cmd_oui(args, formatter: OutputFormatter) -> int:
    """
    Manages OUI database.
    """
    if args.update:
        with formatter.show_progress(formatter.strings["updating_oui"]):
            try:
                success = update_oui_database()
                if success:
                    formatter.print_success(formatter.strings["oui_updated"])
                else:
                    formatter.print_warning(formatter.strings["oui_failed"])
                    return 1
            except KeyboardInterrupt:
                formatter.print_warning("Update interrupted")
                return 1
            except Exception as e:
                formatter.print_error(f"OUI update failed: {e}")
                return 1
    else:
        formatter.print_info("Use --update to update the OUI database")
    
    return 0


def main():
    """
    Main entry point of the CLI.
    """
    parser = create_parser()
    args = parser.parse_args()
    
    # Initialize output formatter
    formatter = OutputFormatter(language=args.lang)
    
    # Execute command
    if args.command == "scan":
        return cmd_scan(args, formatter)
    elif args.command == "oui":
        return cmd_oui(args, formatter)
    else:
        # No subcommand -> show help
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
