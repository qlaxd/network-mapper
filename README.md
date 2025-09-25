# Network Reconnaissance & Chart Generator

A Python-based CLI tool to automatically discover network devices across an intranet and generate a visual topology map using Mermaid diagrams.

## Features

-   **Advanced Auto-Discovery:** Automatically discovers subnets using a robust, two-pronged approach:
    1.  **Local Interfaces:** Parses local network interface configurations.
    2.  **Routing Table:** Parses the system's routing table (`ip route`) for all known routes.
-   **Manual Override:** An optional `--targets` flag allows you to specify additional subnets to scan, ensuring complete coverage in complex or non-standard network topologies.
-   **Adaptive Scan Profiles:** Uses a fast TCP Connect Scan (`-sT`) by default, and a more efficient SYN Scan (`-sS`) if run with root privileges.
-   **Multiple Scan Depths:** Supports a `fast` profile for quick overviews (top 100 ports) and a `full` profile for deep service version analysis (`-sV`).
-   **Visual Output:** Generates a `Mermaid.js` diagram, perfect for embedding in Markdown files, wikis, or viewing in compatible editors.
-   **Professional Structure:** Built with a modular, service-oriented architecture and managed with Poetry.

## Prerequisites

Before running this tool, you must have the following system dependencies installed and available in your system's PATH:

-   `nmap`: The core network scanning engine.
-   `iproute2` (for the `ip` command on Linux) or `route` (on Windows).

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd network-reconnaissance-chart-generator
    ```

2.  **Install dependencies using Poetry:**
    This command will create a virtual environment inside the project directory (`.venv`) and install all required Python packages.
    ```bash
    poetry install
    ```

## Usage

All commands should be run via `poetry run`.

**Default auto-discovery scan:**

This runs a fast scan on all automatically discovered subnets.

```bash
poetry run start
```

**Manual & Auto-discovery Combined:**

For complex networks where auto-discovery might not find all subnets, specify them manually. The tool will scan both the auto-discovered and the manually specified targets.

```bash
poetry run start --targets "10.100.10.0/24,10.100.16.0/24"
```

**Full (deep) scan:**

This runs a thorough service version detection scan on all targets, which is significantly slower.

```bash
poetry run start --profile full
```

**Verbose logging:**

For detailed, DEBUG-level logs, use the `-v` or `--verbose` flag.

```bash
poetry run start -v
```

### Running as Root/Administrator

For the most efficient `fast` scan, run the command with `sudo`. The application will automatically detect the elevated privileges and use a faster `-sS` (SYN) scan instead of the default `-sT` (Connect) scan.

```bash
sudo poetry run start -v --targets "10.100.10.0/24,10.100.16.0/24"
```
