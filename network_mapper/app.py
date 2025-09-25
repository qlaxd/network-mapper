import typer
import logging
from typing_extensions import Annotated

from .services.orchestrator import OrchestratorService
from .utils.helpers import setup_logging

# Create the Typer application
app = typer.Typer(
    name="network-mapper",
    help="An automated network reconnaissance and topology visualization tool.",
    add_completion=False,
)


@app.command(
    "run",
    help="Discover the network and generate a topology map.",
)
def run(
    output_file: Annotated[
        str,
        typer.Option(
            "--output",
            "-o",
            help="The path to save the generated Mermaid diagram.",
        ),
    ] = "network_topology.md",
    profile: Annotated[
        str,
        typer.Option(
            "--profile",
            "-p",
            help="The scan profile to use ('fast' or 'full').",
        ),
    ] = "full",
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose",
            "-v",
            help="Enable verbose (DEBUG) logging.",
        ),
    ] = False,
):
    """
    This command initiates the full network discovery and mapping process.
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    setup_logging(log_level)

    logging.info("--- Network Mapper Initializing ---")

    try:
        # Instantiate and run the orchestrator
        orchestrator = OrchestratorService()
        orchestrator.run(output_file=output_file, profile=profile)

        logging.info("--- Run Complete ---")

    except EnvironmentError as e:
        logging.error(f"A required dependency is missing: {e}")
    except Exception as e:
        logging.exception(f"An unexpected error occurred: {e}")


if __name__ == "__main__":
    app()
