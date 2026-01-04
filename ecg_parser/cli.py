"""Command-line interface for ECG parser."""

import json
import sys
from pathlib import Path
from typing import Optional

try:
    import typer
    from rich.console import Console
    from rich.table import Table

    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    typer = None

from ecg_parser.parser import ER1Reader


def create_app():
    """Create the Typer application."""
    if typer is None:
        return None

    app = typer.Typer(
        name="ecg-parse",
        help="Parse Wellue ER1-LW ECG recordings and output raw signal data",
        add_completion=False,
    )

    console = Console() if HAS_RICH else None

    @app.command()
    def extract(
        input_file: Path = typer.Argument(
            ...,
            help="Path to ER1-LW ECG file",
            exists=True,
            readable=True,
        ),
        output: Optional[Path] = typer.Option(
            None,
            "--output",
            "-o",
            help="Output JSON file (prints to stdout if not specified)",
        ),
        skip_crc: bool = typer.Option(
            False,
            "--skip-crc",
            help="Skip CRC validation",
        ),
        compact: bool = typer.Option(
            False,
            "--compact",
            help="Output compact JSON (no indentation)",
        ),
        no_millivolts: bool = typer.Option(
            False,
            "--no-millivolts",
            help="Output raw ADC values instead of millivolts",
        ),
    ):
        """
        Extract raw signal data from ECG recording.

        Outputs the ECG samples as JSON with metadata.
        """
        reader = ER1Reader(verify_crc=not skip_crc)
        recording = reader.read(input_file)

        samples = recording.samples.tolist() if no_millivolts else recording.to_millivolts().tolist()

        result = {
            "filename": recording.filename,
            "recording_datetime": (
                recording.recording_datetime.isoformat()
                if recording.recording_datetime
                else None
            ),
            "duration_seconds": recording.duration_seconds,
            "sample_rate": recording.sample_rate,
            "total_samples": len(recording.samples),
            "unit": "ADC" if no_millivolts else "mV",
            "samples": samples,
        }

        indent = None if compact else 2
        json_output = json.dumps(result, indent=indent)

        if output:
            output.write_text(json_output)
            if console:
                console.print(f"[green]Signal written to:[/green] {output}")
        else:
            print(json_output)

    @app.command()
    def validate(
        input_file: Path = typer.Argument(
            ...,
            help="Path to ER1-LW ECG file",
            exists=True,
            readable=True,
        ),
    ):
        """
        Validate ECG file structure.
        """
        reader = ER1Reader(verify_crc=True)
        valid, message = reader.validate_file(input_file)

        if console:
            if valid:
                console.print(f"[green]Valid:[/green] {message}")
            else:
                console.print(f"[red]Invalid:[/red] {message}")
                raise typer.Exit(1)
        else:
            print(f"{'Valid' if valid else 'Invalid'}: {message}")
            if not valid:
                sys.exit(1)

    @app.command()
    def info(
        input_file: Path = typer.Argument(
            ...,
            help="Path to ER1-LW ECG file",
            exists=True,
            readable=True,
        ),
    ):
        """
        Display file information.
        """
        reader = ER1Reader(verify_crc=False)
        recording = reader.read(input_file)

        if console:
            table = Table(title="ECG Recording Information")
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="green")

            table.add_row("Filename", recording.filename)
            if recording.recording_datetime:
                table.add_row(
                    "Recording Date",
                    recording.recording_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                )
            table.add_row("Duration", f"{recording.duration_seconds / 3600:.2f} hours")
            table.add_row("Sample Rate", f"{recording.sample_rate} Hz")
            table.add_row("Total Samples", f"{len(recording.samples):,}")
            table.add_row(
                "Sample Range",
                f"{recording.samples.min()} to {recording.samples.max()}",
            )

            console.print(table)
        else:
            print(f"Filename: {recording.filename}")
            if recording.recording_datetime:
                print(f"Recording Date: {recording.recording_datetime}")
            print(f"Duration: {recording.duration_seconds / 3600:.2f} hours")
            print(f"Sample Rate: {recording.sample_rate} Hz")
            print(f"Total Samples: {len(recording.samples)}")

    return app


# Create the app
app = create_app()


def main():
    """Main entry point."""
    if app is None:
        print("Error: typer and rich packages are required for CLI")
        print("Install with: pip install typer rich")
        sys.exit(1)
    app()


if __name__ == "__main__":
    main()
