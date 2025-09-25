# Network Reconnaissance & Chart Generator

A Python-based CLI tool to automatically discover network devices across an intranet and generate a visual topology map using Mermaid diagrams.

## Features

-   **Zero-Configuration Auto-Discovery:** Automatically discovers local and remote subnets using interface information and `traceroute`.
-   **Adaptive Scan Profiles:** Uses a fast TCP Connect Scan (`-sT`) by default, and a more efficient SYN Scan (`-sS`) if run with root privileges.
-   **Multiple Scan Depths:** Supports a `fast` profile for quick overviews (top 100 ports) and a `full` profile for deep service version analysis (`-sV`).
-   **Visual Output:** Generates a `Mermaid.js` diagram, perfect for embedding in Markdown files, wikis, or viewing in compatible editors.
-   **Professional Structure:** Built with a modular, service-oriented architecture and managed with Poetry.

## Prerequisites

Before running this tool, you must have the following system dependencies installed and available in your system's PATH:

-   `nmap`: The core network scanning engine.
-   `traceroute` (on Linux/macOS) or `tracert` (on Windows).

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

**Default (fast) scan:**

This runs a fast scan on the top 100 ports and saves the output to `network_topology.md`.

```bash
poetry run start
```

**Full (deep) scan:**

This runs a thorough service version detection scan, which is significantly slower.

```bash
poetry run start --profile full
```

**Custom output file:**

```bash
poetry run start -o my_network.md
```

**Verbose logging:**

For detailed, DEBUG-level logs, use the `-v` or `--verbose` flag. This is useful for debugging.

```bash
poetry run start -v
```

### Running as Root/Administrator

For the most efficient `fast` scan, run the command with `sudo`. The application will automatically detect the elevated privileges and use a faster `-sS` (SYN) scan instead of the default `-sT` (Connect) scan.

```bash
sudo poetry run start
```
