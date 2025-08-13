# Who's On My LAN? 🔍

A lightweight CLI tool for scanning local networks. Shows all active devices with IP, hostname, MAC address, vendor and optionally open ports in a clean overview. Perfect for network admins, homelab enthusiasts and anyone who wants to know what's happening on their network.

<!-- Placeholder for GIF/Screenshot -->
*Screenshot coming after first release*

## Quick Start

### Prerequisites
- Python 3.10 or higher
- For best results: Admin/root privileges (for ARP scanning)
- Works on macOS, Linux and Windows

### Installation

```bash
# Recommended: pipx for isolated installation
pipx install who-is-on-my-lan

# Alternative: pip
pip install who-is-on-my-lan
```

### Get Started Immediately

```bash
# Simple scan of local network
woln scan

# Output as JSON
woln scan --json

# Scan specific ports
woln scan --ports 22,80,443,3389
```

## Examples

### Basic Scan
```bash
$ woln scan

Found devices: 8

IP              Hostname         MAC                Vendor       
192.168.1.1     fritz.box        AA:BB:CC:DD:EE:FF  AVM GmbH         
192.168.1.10    nas              00:11:22:33:44:55  Synology Inc.    
192.168.1.15    macbook-pro      3C:07:54:12:34:56  Apple Inc.       
192.168.1.20    -                B8:27:EB:AB:CD:EF  Raspberry Pi Foundation
```

### With Port Scanning
```bash
$ woln scan --ports 22,80,443,445

IP              Hostname         MAC                Vendor       Ports    Notes
192.168.1.1     fritz.box        AA:BB:CC:DD:EE:FF  AVM GmbH     80,443   HTTP, HTTPS
192.168.1.10    nas              00:11:22:33:44:55  Synology Inc. 22,80,443,445  SSH, HTTP, HTTPS, SMB
```

### Specific Network
```bash
$ woln scan --cidr 10.0.0.0/24 --json
```

### Performance Tuning
```bash
# Faster, but less thorough
woln scan --timeout 100 --concurrency 100

# Slower, but more thorough  
woln scan --timeout 1000 --concurrency 20
```

## How It Works

The tool uses various network techniques to discover devices:

1. **ARP Scanning** (with root privileges): Sends ARP requests to all IPs in subnet - very reliable for local devices
2. **Ping Fallback** (without root): ICMP pings + ARP cache reading - works everywhere, but less complete
3. **Hostname Resolution**: Reverse DNS lookups for readable names
4. **Vendor Lookup**: Local OUI database (IEEE) for MAC address mapping
5. **Port Scanning** (optional): Fast TCP connects to common ports

## Limitations & Privacy

**Fair & transparent:**
- Only scans local network (no internet connections)
- Uses short timeouts (300ms for ports) - not invasive
- No data is collected or transmitted
- Respects network boundaries and rate limits

**Technical limitations:**
- Only finds active devices (that respond to ARP/ping)
- Some devices hide from scans (firewalls, sleep modes)
- Port scanning is intentionally superficial (TCP connect only)

## Tips for Best Results

### Linux/macOS
```bash
# With sudo for full ARP access
sudo woln scan

# Without sudo also works, but less complete
woln scan
```

### Windows
```bash
# Run as Administrator (PowerShell/CMD)
woln scan
```

### Port Scanning
```bash
# Careful: Only common ports
woln scan --ports 22,80,443

# For homelab: More ports, but higher timeouts
woln scan --ports 22,80,135,139,443,445,993,3389 --timeout 500
```

## Troubleshooting

### "No devices found"
- Try `sudo woln scan` (Linux/macOS) or run as Administrator (Windows)
- Check with `woln scan --cidr 192.168.1.0/24` for specific network
- Some networks block ARP/ICMP

### "No active interface found"
```bash
# Manually specify network
woln scan --cidr 192.168.1.0/24
# or
woln scan --cidr 10.0.0.0/24
```

### Windows-specific
- Scapy sometimes needs WinPcap/Npcap
- If problems: `pip install --upgrade scapy`

### Performance Issues
```bash
# Less parallel, longer timeouts
woln scan --concurrency 20 --timeout 1000

# Or skip ports entirely
woln scan --no-ports
```

## Updates

### Update OUI Database
```bash
# Update vendor database from IEEE
woln oui --update
```

The local OUI database ships with common vendors. An update fetches the latest version from the IEEE Registration Authority.

## License & Thanks

MIT License - see LICENSE file.

**Contributions welcome!** Issues and pull requests are appreciated on GitHub.

Uses these great libraries:
- [Rich](https://github.com/Textualize/rich) for beautiful terminal output
- [Scapy](https://scapy.net/) for low-level network access  
- [psutil](https://github.com/giampaolo/psutil) for system information

---

*Built by a human, for humans. No AI marketing fluff, just working code.* 🤝