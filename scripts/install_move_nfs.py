#!/usr/bin/env python3
"""
Fully automated NFS installation/deinstallation for Ableton Move.
Handles installation, deinstallation, and reinstallation without user intervention.
"""

import sys
import os
from pathlib import Path
import subprocess
import tempfile

sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from utils.ssh_helper import SSHConnection

console = Console()


def load_config():
    """Load configuration from settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)


def check_installation(ssh: SSHConnection) -> dict:
    """
    Check what's currently installed on Move.

    Returns dict with:
        - mount_nfs_installed: bool
        - fstab_entry_exists: bool
        - currently_mounted: bool
    """
    status = {
        'mount_nfs_installed': False,
        'fstab_entry_exists': False,
        'currently_mounted': False
    }

    # Check mount.nfs
    stdout, stderr, exit_code = ssh.execute("test -f /sbin/mount.nfs && echo 'exists'")
    status['mount_nfs_installed'] = 'exists' in stdout

    # Check fstab entry
    stdout, stderr, exit_code = ssh.execute("grep -q SamplesExternal /etc/fstab 2>/dev/null && echo 'exists'")
    status['fstab_entry_exists'] = 'exists' in stdout

    # Check if mounted
    stdout, stderr, exit_code = ssh.execute("mount | grep -q SamplesExternal && echo 'mounted'")
    status['currently_mounted'] = 'mounted' in stdout

    return status


def deinstall(ssh: SSHConnection, config: dict) -> bool:
    """
    Remove all NFS configuration from Move.

    Returns True if successful.
    """
    console.print("\n[bold yellow]═══ DEINSTALLATION ═══[/bold yellow]\n")

    mount_point = config['move']['mount_point']

    # Step 1: Unmount if mounted
    console.print("[yellow]1. Unmounting NFS share...[/yellow]")
    stdout, stderr, exit_code = ssh.execute(f"umount {mount_point} 2>/dev/null")
    console.print("[green]   ✓ Unmounted (or was not mounted)[/green]")

    # Step 2: Remove fstab entry
    console.print("[yellow]2. Removing fstab entry...[/yellow]")
    stdout, stderr, exit_code = ssh.execute(
        f"sed -i '\\#{mount_point}#d' /etc/fstab"
    )
    if exit_code == 0:
        console.print("[green]   ✓ fstab entry removed[/green]")
    else:
        console.print(f"[yellow]   ⚠ fstab entry not found or already removed[/yellow]")

    # Step 3: Remove mount.nfs (optional - leave it for now)
    console.print("[yellow]3. Removing mount.nfs binary...[/yellow]")
    stdout, stderr, exit_code = ssh.execute("rm -f /sbin/mount.nfs")
    console.print("[green]   ✓ mount.nfs removed[/green]")

    # Step 3b: Remove delayed mount script
    console.print("[yellow]3b. Removing delayed mount script...[/yellow]")
    ssh.execute("rm -f /etc/rc2.d/S99mount-samples-delayed")
    ssh.execute("rm -f /etc/rc3.d/S99mount-samples-delayed")
    ssh.execute("rm -f /etc/rc4.d/S99mount-samples-delayed")
    ssh.execute("rm -f /etc/rc5.d/S99mount-samples-delayed")
    ssh.execute("rm -f /etc/init.d/mount-samples-delayed.sh")
    console.print("[green]   ✓ Delayed mount script removed[/green]")

    # Step 4: Verify cleanup
    console.print("[yellow]4. Verifying cleanup...[/yellow]")
    status = check_installation(ssh)

    if not status['fstab_entry_exists'] and not status['currently_mounted']:
        console.print("[bold green]   ✓ Deinstallation complete![/bold green]\n")
        return True
    else:
        console.print("[bold red]   ✗ Deinstallation incomplete[/bold red]\n")
        return False


def install(ssh: SSHConnection, config: dict) -> bool:
    """
    Install NFS configuration on Move.

    Returns True if successful.
    """
    console.print("\n[bold cyan]═══ INSTALLATION ═══[/bold cyan]\n")

    nfs_host = config['nfs_server']['hostname']
    share_path = config['nfs_server']['share_path']
    mount_point = config['move']['mount_point']
    nfs_config = config['nfs']

    # Step 1: Download and install mount.nfs
    console.print("[yellow]1. Installing mount.nfs binary...[/yellow]")

    with tempfile.TemporaryDirectory() as tmpdir:
        deb_file = f"{tmpdir}/nfs-common.deb"
        extract_dir = f"{tmpdir}/nfs-extract"

        # Download
        console.print("   Downloading nfs-utils package...")
        result = subprocess.run([
            'curl', '-sL', '-o', deb_file,
            'http://ftp.us.debian.org/debian/pool/main/n/nfs-utils/nfs-common_2.6.2-4+deb12u1_arm64.deb'
        ], capture_output=True)

        if result.returncode != 0:
            console.print(f"[red]   ✗ Download failed[/red]")
            return False

        # Extract
        console.print("   Extracting package...")
        os.makedirs(extract_dir, exist_ok=True)
        subprocess.run(['ar', 'x', deb_file], cwd=extract_dir, capture_output=True)
        subprocess.run(['tar', '-xJf', 'data.tar.xz'], cwd=extract_dir, capture_output=True)

        binary_path = f"{extract_dir}/sbin/mount.nfs"
        if not os.path.exists(binary_path):
            console.print(f"[red]   ✗ Binary not found after extraction[/red]")
            return False

        # Transfer to Move
        console.print("   Transferring to Move...")
        result = subprocess.run([
            'scp', '-q', binary_path, f'root@{config["move"]["hostname"]}:/sbin/mount.nfs'
        ], capture_output=True)

        if result.returncode != 0:
            console.print(f"[red]   ✗ Transfer failed[/red]")
            return False

    # Set permissions
    stdout, stderr, exit_code = ssh.execute("chmod +x /sbin/mount.nfs")

    # Verify
    stdout, stderr, exit_code = ssh.execute("/sbin/mount.nfs --version")
    if exit_code == 0 and 'nfs-utils' in stdout:
        console.print(f"[green]   ✓ mount.nfs installed: {stdout.strip()}[/green]")
    else:
        console.print(f"[red]   ✗ mount.nfs installation failed[/red]")
        return False

    # Step 2: Backup fstab
    console.print("[yellow]2. Backing up fstab...[/yellow]")
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    stdout, stderr, exit_code = ssh.execute(f"cp /etc/fstab /etc/fstab.backup.{timestamp}")
    console.print(f"[green]   ✓ Backup created: /etc/fstab.backup.{timestamp}[/green]")

    # Step 3: Add fstab entry
    console.print("[yellow]3. Adding NFS mount to fstab...[/yellow]")

    # Convert spaces to \040 for fstab
    nfs_path_encoded = share_path.replace(' ', '\\040')
    fstab_entry = f'{nfs_host}:{nfs_path_encoded} {mount_point} nfs nfsvers={nfs_config["version"]},{nfs_config["options"]} 0 0'

    stdout, stderr, exit_code = ssh.execute(f'echo "{fstab_entry}" >> /etc/fstab')
    if exit_code == 0:
        console.print(f"[green]   ✓ fstab entry added[/green]")
        console.print(f"[dim]   {fstab_entry}[/dim]")
    else:
        console.print(f"[red]   ✗ Failed to add fstab entry[/red]")
        return False

    # Step 4: Create mount point
    console.print("[yellow]4. Creating mount point...[/yellow]")
    stdout, stderr, exit_code = ssh.execute(f"mkdir -p {mount_point}")
    console.print(f"[green]   ✓ Mount point created: {mount_point}[/green]")

    # Step 5: Test mount
    console.print("[yellow]5. Testing mount...[/yellow]")
    stdout, stderr, exit_code = ssh.execute(f"mount {mount_point}")

    if exit_code == 0:
        console.print("[green]   ✓ Mount successful[/green]")

        # Verify samples are accessible
        stdout, stderr, exit_code = ssh.execute(f"ls {mount_point} | head -5")
        if exit_code == 0 and stdout.strip():
            console.print("[green]   ✓ Samples accessible:[/green]")
            for line in stdout.strip().split('\n')[:5]:
                console.print(f"[dim]     - {line}[/dim]")
        else:
            console.print("[yellow]   ⚠ Mount succeeded but directory appears empty[/yellow]")
    else:
        console.print(f"[red]   ✗ Mount failed: {stderr}[/red]")
        console.print("[yellow]   Check NFS server export configuration[/yellow]")
        return False

    # Step 6: Create delayed mount script for boot race condition fix
    console.print("[[yellow]6. Creating delayed mount script (boot race condition fix)...[/yellow]")

    delayed_mount_script = f'''#!/bin/sh
# Delayed NFS mount to handle boot race conditions
# Wait for network to stabilize before mounting

sleep 10

# Try to mount NFS share
mount {mount_point} 2>/dev/null

exit 0
'''

    # Create the script
    stdout, stderr, exit_code = ssh.execute(
        f"cat > /etc/init.d/mount-samples-delayed.sh << 'EOFSCRIPT'\n{delayed_mount_script}EOFSCRIPT"
    )

    if exit_code == 0:
        # Make it executable
        ssh.execute("chmod +x /etc/init.d/mount-samples-delayed.sh")

        # Add to runlevels (S99 = late boot)
        ssh.execute("ln -sf /etc/init.d/mount-samples-delayed.sh /etc/rc2.d/S99mount-samples-delayed")
        ssh.execute("ln -sf /etc/init.d/mount-samples-delayed.sh /etc/rc3.d/S99mount-samples-delayed")
        ssh.execute("ln -sf /etc/init.d/mount-samples-delayed.sh /etc/rc4.d/S99mount-samples-delayed")
        ssh.execute("ln -sf /etc/init.d/mount-samples-delayed.sh /etc/rc5.d/S99mount-samples-delayed")

        console.print("[green]   ✓ Delayed mount script created and enabled[/green]")
        console.print("[dim]   This ensures NFS mounts even if network is slow during boot[/dim]")
    else:
        console.print(f"[yellow]   ⚠ Could not create delayed mount script[/yellow]")

    console.print("\n[bold green]═══ INSTALLATION COMPLETE ═══[/bold green]\n")
    return True


def main(mode='auto', nfs_server=None, nfs_share=None, mount_point=None):
    """
    Main installation/deinstallation function.

    Args:
        mode: 'install', 'deinstall', or 'auto' (default)
              'auto' = deinstall first if installed, then install
        nfs_server: NFS server hostname/IP (overrides config)
        nfs_share: NFS share path (overrides config)
        mount_point: Local mount point on Move (overrides config)
    """
    console.print("\n[bold cyan]Ableton Move NFS Configuration[/bold cyan]")
    console.print("[dim]Automated installation/deinstallation script[/dim]\n")

    # Load configuration
    try:
        config = load_config()
    except Exception as e:
        console.print(f"[bold red]✗ Error loading configuration: {e}[/bold red]")
        return 1

    # Override config with command-line parameters
    if nfs_server:
        config.setdefault('nfs_server', {})['hostname'] = nfs_server
        console.print(f"[yellow]Using NFS server: {nfs_server}[/yellow]")

    if nfs_share:
        config.setdefault('nfs_server', {})['share_path'] = nfs_share
        console.print(f"[yellow]Using NFS share: {nfs_share}[/yellow]")

    if mount_point:
        config['move']['mount_point'] = mount_point
        console.print(f"[yellow]Using mount point: {mount_point}[/yellow]")

    # Load environment variables
    load_dotenv(Path(__file__).parent.parent / ".env")

    # Get credentials
    move_root_password = os.getenv('MOVE_ROOT_PASSWORD')

    if not move_root_password:
        console.print("[bold red]✗ MOVE_ROOT_PASSWORD not set in .env[/bold red]")
        return 1

    # Connect to Move
    console.print(f"[yellow]Connecting to Move at {config['move']['hostname']}...[/yellow]")

    try:
        ssh = SSHConnection(
            hostname=config['move']['hostname'],
            username='root',
            port=config['move'].get('ssh_port', 22),
            password=move_root_password
        )
        ssh.connect()
        console.print("[green]✓ Connected to Move[/green]")

        try:
            # Check current status
            console.print("[yellow]Checking current installation status...[/yellow]")
            status = check_installation(ssh)

            console.print(Panel(
                f"mount.nfs installed: {'✓' if status['mount_nfs_installed'] else '✗'}\n"
                f"fstab entry exists: {'✓' if status['fstab_entry_exists'] else '✗'}\n"
                f"Currently mounted: {'✓' if status['currently_mounted'] else '✗'}",
                title="Current Status",
                border_style="cyan"
            ))

            # Determine action
            if mode == 'auto':
                # Auto mode: deinstall if needed, then install
                if status['fstab_entry_exists'] or status['currently_mounted']:
                    console.print("[yellow]Previous installation detected - deinstalling first...[/yellow]")
                    if not deinstall(ssh, config):
                        console.print("[bold red]✗ Deinstallation failed[/bold red]")
                        return 1

                # Now install
                if not install(ssh, config):
                    console.print("[bold red]✗ Installation failed[/bold red]")
                    return 1

            elif mode == 'install':
                if status['fstab_entry_exists']:
                    console.print("[yellow]Already installed - run with 'deinstall' first to reinstall[/yellow]")
                    return 1

                if not install(ssh, config):
                    console.print("[bold red]✗ Installation failed[/bold red]")
                    return 1

            elif mode == 'deinstall':
                if not (status['fstab_entry_exists'] or status['currently_mounted']):
                    console.print("[yellow]Nothing to deinstall[/yellow]")
                    return 0

                if not deinstall(ssh, config):
                    console.print("[bold red]✗ Deinstallation failed[/bold red]")
                    return 1

            # Final status check
            console.print("[yellow]Verifying final status...[/yellow]")
            final_status = check_installation(ssh)

            console.print(Panel(
                f"mount.nfs installed: {'✓' if final_status['mount_nfs_installed'] else '✗'}\n"
                f"fstab entry exists: {'✓' if final_status['fstab_entry_exists'] else '✗'}\n"
                f"Currently mounted: {'✓' if final_status['currently_mounted'] else '✗'}",
                title="Final Status",
                border_style="green"
            ))

            if mode != 'deinstall' and final_status['currently_mounted']:
                console.print("\n[bold green]✓ NFS samples successfully configured![/bold green]")
                console.print(f"[cyan]Access samples at: {config['move']['mount_point']}[/cyan]")
                console.print("[cyan]Samples will auto-mount on every boot.[/cyan]\n")
            elif mode == 'deinstall' and not final_status['fstab_entry_exists']:
                console.print("\n[bold green]✓ NFS configuration removed successfully![/bold green]\n")

            return 0

        finally:
            ssh.close()

    except Exception as e:
        console.print(f"[bold red]✗ Error: {e}[/bold red]")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")
        return 1


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description='Automated NFS installation/deinstallation for Ableton Move',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Auto install with defaults from config
  python install_move_nfs.py auto

  # Install with custom NFS share
  python install_move_nfs.py auto --nfs-server 192.168.1.100 --nfs-share /volume1/music

  # Install with custom mount point
  python install_move_nfs.py auto --mount-point /data/Music

  # Deinstall
  python install_move_nfs.py deinstall
        '''
    )
    parser.add_argument(
        'mode',
        nargs='?',
        default='auto',
        choices=['auto', 'install', 'deinstall'],
        help='Operation mode: auto (default), install, or deinstall'
    )
    parser.add_argument(
        '--nfs-server',
        dest='nfs_server',
        help='NFS server hostname or IP (default: from config.yaml)'
    )
    parser.add_argument(
        '--nfs-share',
        dest='nfs_share',
        help='NFS share path (default: from config.yaml)'
    )
    parser.add_argument(
        '--mount-point',
        dest='mount_point',
        help='Mount point on Move (default: from config.yaml)'
    )

    args = parser.parse_args()
    sys.exit(main(args.mode, args.nfs_server, args.nfs_share, args.mount_point))
