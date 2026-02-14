#!/usr/bin/env python3
"""Mount Ableton samples from Synology NAS to Ableton Move device."""

import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from utils.ssh_helper import create_connection_from_config
from utils.move_helper import (
    create_mount_point,
    mount_nfs_share,
    check_mount_status,
    list_samples
)

console = Console()


def load_config():
    """Load configuration from settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main function to mount samples on Move device."""
    console.print("\n[bold cyan]Mounting Ableton Samples on Move Device[/bold cyan]\n")

    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        console.print(f"[bold red]Error loading configuration: {e}[/bold red]")
        return 1

    # Load environment variables
    load_dotenv(Path(__file__).parent.parent / ".env")

    # Get credentials (use root for mounting)
    move_root_password = os.getenv('MOVE_ROOT_PASSWORD')
    move_key_path = os.getenv('MOVE_SSH_KEY_PATH')

    # Extract configuration
    synology_host = config['nfs_server']['hostname']
    samples_path = config['nfs_server']['share_path']
    move_config = config['move']
    mount_point = move_config['mount_point']
    nfs_config = config['nfs']

    console.print(f"[yellow]Configuration:[/yellow]")
    console.print(f"  NFS Server: {synology_host}")
    console.print(f"  NFS Path: {samples_path}")
    console.print(f"  Mount Point: {mount_point}")
    console.print(f"  NFS Version: {nfs_config['version']}")
    console.print(f"  Options: {nfs_config['options']}\n")

    # Connect to Move device as root (required for mounting)
    console.print(f"[yellow]Connecting to Move at {move_config['hostname']} as root...[/yellow]")

    try:
        # Create root connection manually
        from utils.ssh_helper import SSHConnection
        ssh = SSHConnection(
            hostname=move_config['hostname'],
            username='root',
            port=move_config.get('ssh_port', 22),
            password=move_root_password,
            key_path=move_key_path
        )
        ssh.connect()

        try:
            console.print("[green]✓ Connected to Move device[/green]\n")

            # Check if already mounted
            console.print(f"[yellow]Checking mount status...[/yellow]")
            is_mounted, mount_info = check_mount_status(ssh, mount_point)

            if is_mounted:
                console.print(f"[bold green]✓ Samples are already mounted![/bold green]")
                console.print(f"[dim]{mount_info}[/dim]\n")
                console.print("[cyan]Samples are accessible and working. No action needed.[/cyan]\n")
                return 0

                # Optionally unmount and remount
                try:
                    response = console.input("[yellow]Unmount and remount anyway? (y/n): [/yellow]")
                except (EOFError, KeyboardInterrupt):
                    response = 'n'

                if response.lower() != 'y':
                    console.print("[cyan]Keeping existing mount. Exiting.[/cyan]")
                    return 0

                # Unmount
                from utils.move_helper import unmount_share
                console.print(f"[yellow]Unmounting {mount_point}...[/yellow]")
                success, message = unmount_share(ssh, mount_point)
                if success:
                    console.print(f"[green]✓ {message}[/green]\n")
                else:
                    console.print(f"[red]✗ {message}[/red]")
                    return 1

            # Create mount point
            console.print(f"[yellow]Creating mount point {mount_point}...[/yellow]")
            success, message = create_mount_point(ssh, mount_point)
            if success:
                console.print(f"[green]✓ {message}[/green]")
            else:
                # Not critical if directory already exists
                console.print(f"[dim]{message}[/dim]")

            # Mount NFS share
            console.print(f"\n[yellow]Mounting NFS share...[/yellow]")
            success, message = mount_nfs_share(
                ssh,
                synology_host,
                samples_path,
                mount_point,
                nfs_version=nfs_config['version'],
                options=nfs_config['options']
            )

            if not success:
                console.print(f"[bold red]✗ {message}[/bold red]")
                console.print("\n[yellow]Troubleshooting tips:[/yellow]")
                console.print("  1. Ensure Synology NFS export is configured for this path")
                console.print(f"  2. Run: python scripts/check_nfs_status.py")
                console.print("  3. Verify Move device has permission to mount NFS shares")
                console.print("  4. Check network connectivity between devices")
                return 1

            console.print(f"[bold green]✓ {message}[/bold green]\n")

            # Verify mount and list samples
            console.print("[yellow]Verifying mount...[/yellow]")
            is_mounted, mount_info = check_mount_status(ssh, mount_point)

            if is_mounted:
                console.print(f"[green]✓ Mount verified[/green]")
                console.print(f"[dim]{mount_info}[/dim]\n")

                # List samples
                console.print("[yellow]Sample directory contents (first 20 items):[/yellow]")
                success, file_list = list_samples(ssh, mount_point, limit=20)
                if success:
                    console.print(Panel(file_list, title="Samples", border_style="green"))
                else:
                    console.print(f"[yellow]⚠ {file_list}[/yellow]")

                console.print(f"\n[bold green]✓ Samples successfully mounted on Move device![/bold green]")
                console.print(f"[cyan]Access them at: {mount_point}[/cyan]\n")
                return 0
            else:
                console.print("[red]✗ Mount verification failed[/red]")
                return 1

        finally:
            ssh.close()

    except ConnectionError as e:
        console.print(f"[bold red]✗ Connection error: {e}[/bold red]")
        console.print("\n[yellow]Troubleshooting:[/yellow]")
        console.print("  1. Verify Move device is powered on and connected to network")
        console.print("  2. Check SSH credentials in .env file")
        console.print("  3. Try: ssh ableton@move.local manually")
        return 1
    except Exception as e:
        console.print(f"[bold red]✗ Unexpected error: {e}[/bold red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
