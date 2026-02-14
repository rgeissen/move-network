#!/usr/bin/env python3
"""Check NFS status on NFS server."""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from utils.ssh_helper import create_connection_from_config

console = Console()


def load_config():
    """Load configuration from settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def main():
    """Main function to check NFS status on NFS server."""
    console.print("\n[bold cyan]Checking NFS Server Status[/bold cyan]\n")

    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        console.print(f"[bold red]Error loading configuration: {e}[/bold red]")
        return 1

    # Load environment variables
    load_dotenv(Path(__file__).parent.parent / ".env")

    # Get credentials
    server_password = os.getenv('NFS_SERVER_SSH_PASSWORD')
    server_key_path = os.getenv('NFS_SERVER_SSH_KEY_PATH')

    nfs_host = config['nfs_server']['hostname']
    nfs_port = config['nfs_server']['ssh_port']
    share_path = config['nfs_server']['share_path']

    console.print(f"[yellow]Connecting to NFS server at {nfs_host}:{nfs_port}...[/yellow]")

    try:
        with create_connection_from_config(
            config, 'nfs_server',
            password=server_password,
            key_path=server_key_path
        ) as ssh:
            console.print("[green]✓ Connected to NFS server[/green]\n")

            # Check if NFS daemon is running
            console.print("[yellow]Checking NFS daemon status...[/yellow]")
            stdout, stderr, exit_code = ssh.execute("ps aux | grep nfsd | grep -v grep | wc -l")
            if exit_code == 0 and int(stdout.strip()) > 0:
                console.print(f"[green]✓ NFS daemon is running ({stdout.strip()} processes)[/green]\n")
            else:
                console.print("[red]✗ NFS daemon is not running[/red]\n")
                console.print("[yellow]Please enable NFS on your NFS server.[/yellow]")
                console.print("  Consult your NFS server documentation to enable NFS service.\n")
                return 1

            # Check current NFS exports
            console.print("[yellow]Checking NFS exports...[/yellow]")
            stdout, stderr, exit_code = ssh.execute("showmount -e localhost")

            if exit_code == 0:
                console.print(Panel(stdout, title="Current NFS Exports", border_style="green"))

                # Check if share path is exported
                if share_path in stdout:
                    console.print(f"\n[green]✓ Share path appears to be exported[/green]")
                else:
                    console.print(f"\n[yellow]⚠ Share path '{share_path}' not found in exports[/yellow]")
                    console.print("\n[yellow]To add NFS export on your NFS server:[/yellow]")
                    console.print("  1. Access your NFS server's management interface")
                    console.print(f"  2. Create or configure an NFS export for: {share_path}")
                    console.print(f"  3. Configure NFS export permissions:")
                    console.print(f"     - Client: move.local or specific IP")
                    console.print(f"     - Access: Read only")
                    console.print(f"     - User mapping: Map to appropriate user")
                    console.print(f"     - Security: sys (or krb5 if using Kerberos)")
                    console.print(f"  4. Apply the configuration\n")
                    console.print("  Consult your NFS server documentation for specific steps.\n")
                    return 1

            else:
                console.print(Panel(stderr, title="Error Getting Exports", border_style="red"))
                return 1

            # Verify share directory exists
            console.print(f"\n[yellow]Verifying share directory exists...[/yellow]")
            stdout, stderr, exit_code = ssh.execute(f'ls -ld "{share_path}"')

            if exit_code == 0:
                console.print(f"[green]✓ Share directory exists:[/green]")
                console.print(f"[dim]{stdout}[/dim]\n")

                # Count items
                stdout, stderr, exit_code = ssh.execute(f'ls "{share_path}" | wc -l')
                if exit_code == 0:
                    count = stdout.strip()
                    console.print(f"[cyan]📁 Contains {count} items[/cyan]\n")

            else:
                console.print(f"[red]✗ Share directory not found: {share_path}[/red]")
                console.print(f"[dim]{stderr}[/dim]\n")
                return 1

            console.print("[bold green]✓ NFS server configuration looks good![/bold green]")
            console.print("[cyan]You can now mount the share on the Move device.[/cyan]\n")
            return 0

    except Exception as e:
        console.print(f"[bold red]✗ Error: {e}[/bold red]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
