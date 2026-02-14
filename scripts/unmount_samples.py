#!/usr/bin/env python3
"""Unmount Ableton samples from Ableton Move device."""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from dotenv import load_dotenv
from rich.console import Console
from utils.ssh_helper import create_connection_from_config
from utils.move_helper import check_mount_status, unmount_share

console = Console()


def load_config():
    """Load configuration from settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main function to unmount samples from Move device."""
    console.print("\n[bold cyan]Unmounting Samples from Move Device[/bold cyan]\n")

    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        console.print(f"[bold red]Error loading configuration: {e}[/bold red]")
        return 1

    # Load environment variables
    load_dotenv(Path(__file__).parent.parent / ".env")

    # Get credentials (use root for unmounting)
    move_root_password = os.getenv('MOVE_ROOT_PASSWORD')
    move_key_path = os.getenv('MOVE_SSH_KEY_PATH')

    mount_point = config['move']['mount_point']
    move_host = config['move']['hostname']
    move_port = config['move'].get('ssh_port', 22)

    console.print(f"[yellow]Connecting to Move at {move_host} as root...[/yellow]")

    try:
        from utils.ssh_helper import SSHConnection
        ssh = SSHConnection(
            hostname=move_host,
            username='root',
            port=move_port,
            password=move_root_password,
            key_path=move_key_path
        )
        ssh.connect()

        try:
            console.print("[green]✓ Connected to Move device[/green]\n")

            # Check if mounted
            console.print(f"[yellow]Checking mount status...[/yellow]")
            is_mounted, mount_info = check_mount_status(ssh, mount_point)

            if not is_mounted:
                console.print(f"[yellow]⚠ {mount_point} is not currently mounted[/yellow]\n")
                console.print("[cyan]Nothing to unmount. Exiting.[/cyan]\n")
                return 0

            console.print(f"[green]✓ Currently mounted:[/green]")
            console.print(f"[dim]{mount_info}[/dim]\n")

            # Unmount
            console.print(f"[yellow]Unmounting {mount_point}...[/yellow]")
            success, message = unmount_share(ssh, mount_point)

            if success:
                console.print(f"[bold green]✓ {message}[/bold green]\n")

                # Verify unmount
                is_mounted, _ = check_mount_status(ssh, mount_point)
                if not is_mounted:
                    console.print("[green]✓ Unmount verified[/green]\n")
                else:
                    console.print("[yellow]⚠ Mount still appears to be active[/yellow]\n")

                return 0
            else:
                console.print(f"[red]✗ {message}[/red]\n")
                console.print("[yellow]Trying force unmount...[/yellow]")

                success, message = unmount_share(ssh, mount_point, force=True)
                if success:
                    console.print(f"[green]✓ {message}[/green]\n")
                    return 0
                else:
                    console.print(f"[bold red]✗ Force unmount also failed: {message}[/bold red]\n")
                    console.print("[yellow]Troubleshooting:[/yellow]")
                    console.print("  1. Check if any processes are using the mount:")
                    console.print(f"     ssh ableton@move.local 'sudo lsof {mount_point}'")
                    console.print("  2. Kill those processes and try again")
                    console.print("  3. Reboot the Move device if issue persists")
                    return 1

        finally:
            ssh.close()

    except Exception as e:
        console.print(f"[bold red]✗ Error: {e}[/bold red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
