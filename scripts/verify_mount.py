#!/usr/bin/env python3
"""Verify NFS mount status and test connectivity."""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from utils.ssh_helper import create_connection_from_config
from utils.move_helper import (
    check_mount_status,
    list_samples,
    test_write_protection
)

console = Console()


def load_config():
    """Load configuration from settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main function to verify mount status."""
    console.print("\n[bold cyan]Verifying NFS Mount Status[/bold cyan]\n")

    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        console.print(f"[bold red]Error loading configuration: {e}[/bold red]")
        return 1

    # Load environment variables
    load_dotenv(Path(__file__).parent.parent / ".env")

    # Get credentials
    synology_password = os.getenv('NFS_SERVER_SSH_PASSWORD')
    synology_key_path = os.getenv('NFS_SERVER_SSH_KEY_PATH')
    move_password = os.getenv('MOVE_SSH_PASSWORD')
    move_key_path = os.getenv('MOVE_SSH_KEY_PATH')

    mount_point = config['move']['mount_point']
    synology_host = config['nfs_server']['hostname']
    synology_port = config['nfs_server']['ssh_port']

    # Create results table
    table = Table(title="Verification Results", show_header=True, header_style="bold cyan")
    table.add_column("Check", style="yellow")
    table.add_column("Status", style="white")
    table.add_column("Details", style="dim")

    all_checks_passed = True

    # Check 1: Synology NFS exports
    console.print("[yellow]Checking Synology NFS exports...[/yellow]")
    try:
        with create_connection_from_config(
            config, 'nfs_server',
            password=synology_password,
            key_path=synology_key_path
        ) as ssh:
            stdout, stderr, exit_code = ssh.execute("showmount -e localhost")
            if exit_code == 0:
                # Check if samples path is exported
                samples_path = config['nfs_server']['share_path']
                if samples_path in stdout or "homes" in stdout:
                    table.add_row("NFS Exports", "[green]✓ Active[/green]", stdout.split('\n')[0])
                else:
                    table.add_row("NFS Exports", "[red]✗ Not Found[/red]",
                                  f"Samples path not exported")
                    all_checks_passed = False
            else:
                table.add_row("NFS Exports", "[red]✗ Failed[/red]", stderr)
                all_checks_passed = False
    except Exception as e:
        table.add_row("NFS Exports", "[red]✗ Error[/red]", str(e))
        all_checks_passed = False

    # Check 2: Move network connectivity
    console.print("[yellow]Checking Move connectivity...[/yellow]")
    try:
        with create_connection_from_config(
            config, 'move',
            password=move_password,
            key_path=move_key_path
        ) as ssh:
            table.add_row("Move SSH", "[green]✓ Connected[/green]",
                          f"{config['move']['hostname']}")

            # Check 3: Mount status
            console.print("[yellow]Checking mount status...[/yellow]")
            is_mounted, mount_info = check_mount_status(ssh, mount_point)

            if is_mounted:
                table.add_row("Mount Status", "[green]✓ Mounted[/green]", mount_info)

                # Check 4: Read access
                console.print("[yellow]Testing read access...[/yellow]")
                success, file_list = list_samples(ssh, mount_point, limit=5)
                if success:
                    file_count = len([l for l in file_list.split('\n') if l.strip() and not l.startswith('total')])
                    table.add_row("Read Access", "[green]✓ Working[/green]",
                                  f"{file_count} items accessible")
                else:
                    table.add_row("Read Access", "[red]✗ Failed[/red]", file_list)
                    all_checks_passed = False

                # Check 5: Write protection
                console.print("[yellow]Testing write protection...[/yellow]")
                is_readonly, message = test_write_protection(ssh, mount_point)
                if is_readonly:
                    table.add_row("Write Protection", "[green]✓ Read-Only[/green]", message)
                else:
                    table.add_row("Write Protection", "[red]✗ Writable[/red]", message)
                    all_checks_passed = False

                # Check 6: Performance test
                console.print("[yellow]Testing performance...[/yellow]")
                stdout, stderr, exit_code = ssh.execute(f"time ls {mount_point} > /dev/null 2>&1")
                if exit_code == 0:
                    table.add_row("Performance", "[green]✓ Responsive[/green]", "ls command completed")
                else:
                    table.add_row("Performance", "[yellow]⚠ Slow[/yellow]", "May have latency issues")

            else:
                table.add_row("Mount Status", "[red]✗ Not Mounted[/red]",
                              f"{mount_point} is not mounted")
                all_checks_passed = False

    except Exception as e:
        table.add_row("Move SSH", "[red]✗ Error[/red]", str(e))
        all_checks_passed = False

    # Display results
    console.print()
    console.print(table)
    console.print()

    if all_checks_passed:
        console.print("[bold green]✓ All checks passed! NFS mount is working correctly.[/bold green]\n")
        return 0
    else:
        console.print("[bold yellow]⚠ Some checks failed. Review the table above.[/bold yellow]")
        console.print("[yellow]Run 'python scripts/mount_samples.py' to mount if needed.[/yellow]\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
