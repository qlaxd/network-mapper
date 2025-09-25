import typer
from typing_extensions import Annotated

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
):
    """
    This command initiates the full network discovery and mapping process.
    """
    typer.secho("Starting Network Mapper...", fg=typer.colors.BLUE)
    typer.echo(f"- Output file: {output_file}")
    typer.echo(f"- Scan profile: {profile}")

    # TODO: Initialize and call the OrchestratorService here
    typer.secho("\n[Placeholder] Network discovery would run here.", fg=typer.colors.YELLOW)

    typer.secho("\nProcess finished successfully.", fg=typer.colors.GREEN)


if __name__ == "__main__":
    app()
