#!/usr/bin/env python3
"""Configure auto-mount of samples on Move boot."""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from dotenv import load_dotenv
from rich.console import Console
from utils.ssh_helper import SSHConnection

console = Console()


def load_config():
    """Load configuration from settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main function to setup auto-mount."""
    console.print("\n[bold cyan]Setting up Auto-Mount on Move Boot[/bold cyan]\n")

    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        console.print(f"[bold red]Error loading configuration: {e}[/bold red]")
        return 1

    # Load environment variables
    load_dotenv(Path(__file__).parent.parent / ".env")

    # Get credentials (need root)
    move_root_password = os.getenv('MOVE_ROOT_PASSWORD')
    move_key_path = os.getenv('MOVE_SSH_KEY_PATH')

    # Extract configuration
    synology_host = config['nfs_server']['hostname']
    samples_path = config['nfs_server']['share_path']
    move_config = config['move']
    mount_point = move_config['mount_point']
    nfs_config = config['nfs']

    # Create fstab entry
    fstab_entry = f'{synology_host}:"{samples_path}" {mount_point} nfs nfsvers={nfs_config["version"]},{nfs_config["options"]} 0 0'

    console.print("[yellow]Auto-mount configuration:[/yellow]")
    console.print(f"  NFS Server: {synology_host}")
    console.print(f"  NFS Path: {samples_path}")
    console.print(f"  Mount Point: {mount_point}")
    console.print(f"\n[yellow]fstab entry:[/yellow]")
    console.print(f"[dim]{fstab_entry}[/dim]\n")

    # Connect to Move as root
    console.print(f"[yellow]Connecting to Move at {move_config['hostname']} as root...[/yellow]")

    try:
        ssh = SSHConnection(
            hostname=move_config['hostname'],
            username='root',
            port=move_config.get('ssh_port', 22),
            password=move_root_password,
            key_path=move_key_path
        )
        ssh.connect()

        try:
            # Check if entry already exists
            console.print("[yellow]Checking existing /etc/fstab...[/yellow]")
            stdout, stderr, exit_code = ssh.execute("cat /etc/fstab")

            if mount_point in stdout:
                console.print(f"[yellow]⚠ Mount point {mount_point} already in /etc/fstab[/yellow]\n")
                response = input("Remove existing entry and add new one? (y/n): ")
                if response.lower() != 'y':
                    console.print("[cyan]Keeping existing configuration. Exiting.[/cyan]")
                    return 0

                # Remove existing entry
                console.print("[yellow]Removing existing entry...[/yellow]")
                stdout, stderr, exit_code = ssh.execute(
                    f"sed -i '\\#{mount_point}#d' /etc/fstab"
                )

            # Backup fstab
            console.print("[yellow]Backing up /etc/fstab...[/yellow]")
            stdout, stderr, exit_code = ssh.execute("cp /etc/fstab /etc/fstab.backup")
            if exit_code == 0:
                console.print("[green]✓ Backup created at /etc/fstab.backup[/green]\n")

            # Add new entry
            console.print("[yellow]Adding auto-mount entry to /etc/fstab...[/yellow]")
            stdout, stderr, exit_code = ssh.execute(
                f'echo "{fstab_entry}" >> /etc/fstab'
            )

            if exit_code == 0:
                console.print("[green]✓ Entry added successfully[/green]\n")

                # Verify
                console.print("[yellow]Verifying /etc/fstab...[/yellow]")
                stdout, stderr, exit_code = ssh.execute("cat /etc/fstab")
                console.print(f"[dim]{stdout}[/dim]\n")

                # Test mount
                console.print("[yellow]Testing auto-mount (mount -a)...[/yellow]")
                stdout, stderr, exit_code = ssh.execute("mount -a")

                if exit_code == 0:
                    # Check if mounted
                    stdout, stderr, exit_code = ssh.execute(f"mount | grep {mount_point}")
                    if exit_code == 0:
                        console.print("[bold green]✓ Auto-mount configured successfully![/bold green]")
                        console.print(f"[dim]{stdout}[/dim]\n")
                        console.print("[cyan]Samples will now mount automatically on boot.[/cyan]\n")
                        return 0
                    else:
                        console.print("[yellow]⚠ Mount command succeeded but mount not verified[/yellow]")
                        console.print("[yellow]You may need to reboot the Move to test.[/yellow]\n")
                        return 0
                else:
                    console.print(f"[red]✗ Mount test failed: {stderr}[/red]")
                    console.print("[yellow]Entry was added but test mount failed.[/yellow]")
                    console.print("[yellow]Check the configuration and try rebooting the Move.[/yellow]\n")
                    return 1
            else:
                console.print(f"[red]✗ Failed to add entry: {stderr}[/red]")
                return 1

        finally:
            ssh.close()

    except Exception as e:
        console.print(f"[bold red]✗ Error: {e}[/bold red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
