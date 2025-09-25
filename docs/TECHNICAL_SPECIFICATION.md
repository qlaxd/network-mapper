# Technical Specification: Automated Network Reconnaissance & Topology Visualizer

## 1. Overview

This document outlines the technical architecture, technology stack, and implementation details for the Automated Network Reconnaissance & Topology Visualizer. The goal is to create a robust, highly modular, and maintainable Python application that follows a service-oriented internal architecture, managed by Poetry.

## 2. Technology Stack

### 2.1. Core Language
-   **Python 3.9+:** Chosen for its strong ecosystem of libraries for network programming and automation, and its overall readability and speed of development.

### 2.2. Dependency Management
-   **Poetry:** Used for robust dependency management, virtual environment handling, and packaging. All dependencies will be managed in the `pyproject.toml` file.

### 2.3. System-Level Dependencies
These tools must be installed on the host system and be available in the system's PATH.
-   **nmap:** The core engine for all network scanning activities.
-   **traceroute (or `tracert` on Windows):** Essential for the zero-configuration discovery logic to map subnets.

### 2.4. Python Libraries
Managed by Poetry in `pyproject.toml`:
-   **`python-nmap3`:** A modern Python wrapper for executing and parsing `nmap` scans.
-   **`netifaces`:** Used to programmatically determine the local machine's network interfaces and gateways, forming the starting point for discovery.
-   **`typer`:** A modern library for creating powerful and elegant command-line interfaces with minimal code, replacing the standard `argparse`.

## 3. Software Architecture

A **Service-Oriented Internal Architecture** will be employed. This is a design pattern applied within a single application, where distinct parts of the application are designed as independent "services" with clear boundaries. This is not a network-based microservice architecture but rather a structural choice to maximize modularity and decoupling.

### 3.1. Core "Internal Services" and Components

-   **Application Entrypoint (`app.py`):**
    -   A minimal entry point that uses `typer` to define the CLI command.
    -   It imports and calls the `OrchestratorService` to run the application.

-   **Orchestrator Service (`services/orchestrator.py`):**
    -   The central coordinator of the application.
    -   It does not contain any business logic itself but instead delegates tasks to the other services.
    -   Workflow: `get network topology -> generate report -> save report`.

-   **Discovery Service (`services/discovery.py`):**
    -   A self-contained service responsible for all network interactions.
    -   It exposes high-level methods like `discover_network_topology()`.
    -   Internally, it handles the logic of finding local interfaces, discovering routers, scanning for hosts, and scanning for services.
    -   It translates raw scan results into the application's internal data models.

-   **Reporting Service (`services/reporting.py`):**
    -   A self-contained service for generating visualizations.
    -   It exposes a method `generate_report(topology)`, which takes the internal data model as input.
    -   It contains the logic to convert the data model into a Mermaid diagram string. It is completely decoupled from the discovery process.

-   **Data Models (`models/`):**
    -   A dedicated package for defining the application's data structures using `dataclasses`.
    -   Example files: `network.py`, `host.py`, `service.py`. This provides a rich, type-safe domain model.

-   **Utilities (`utils/`):**
    -   A package for shared, stateless helper functions (e.g., IP validation, shell command execution wrappers).

### 3.2. Data Flow
1.  **Startup:** User runs `poetry run start`.
2.  **Entrypoint (`app.py`):** `typer` invokes the main command, which calls the `OrchestratorService`.
3.  **Orchestration (`services/orchestrator.py`):**
    -   Calls the `DiscoveryService` to get the network topology.
4.  **Discovery (`services/discovery.py`):**
    -   Performs all network scans.
    -   Builds a graph of data objects using the `models` package.
    -   Returns the final, populated topology object to the Orchestrator.
5.  **Orchestration (`services/orchestrator.py`):**
    -   Passes the topology object to the `ReportingService`.
6.  **Reporting (`services/reporting.py`):**
    -   Generates the Mermaid diagram string and returns it to the Orchestrator.
7.  **Orchestration (`services/orchestrator.py`):**
    -   Saves the string to the specified output file.

## 4. Project Directory Structure

The structure is designed to be compliant with modern Python packaging standards and to reflect the service-oriented architecture.

```
network-reconnaissance-chart-generator/
├── .git/
├── docs/                             # Documentation
│   ├── PRD.md
│   └── TECHNICAL_SPECIFICATION.md
├── network_mapper/                   # Main application package
│   ├── __init__.py
│   ├── app.py                        # CLI Entrypoint (Typer)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── orchestrator.py           # Central coordinator
│   │   ├── discovery.py              # Network discovery service
│   │   └── reporting.py              # Report generation service
│   ├── models/
│   │   ├── __init__.py
│   │   ├── network.py
│   │   ├── host.py
│   │   └── service.py
│   └── utils/
│       ├── __init__.py
│       └── helpers.py
├── tests/                            # Unit and integration tests
│   ├── __init__.py
│   └── services/
│       └── test_discovery.py
├── .gitignore
├── pyproject.toml                    # Poetry configuration and dependencies
└── README.md                         # To be created
```

## 5. Error Handling & Edge Cases
-   **Missing Dependencies:** On startup, the `OrchestratorService` will verify the presence of `nmap` and `traceroute` and exit gracefully if they are missing.
-   **Permissions:** The `DiscoveryService` will wrap scan commands in `try...except` blocks to catch permission errors and provide helpful feedback to the user.
-   **Network Issues:** All network calls will have appropriate timeouts and error handling.

```
