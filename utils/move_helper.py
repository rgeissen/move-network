"""Ableton Move device helper functions."""

from typing import Tuple, Optional
from utils.ssh_helper import SSHConnection


def create_mount_point(ssh: SSHConnection, mount_point: str) -> Tuple[bool, str]:
    """
    Create mount point directory on Move device.

    Args:
        ssh: SSH connection to Move (should be root for permissions)
        mount_point: Path to mount point

    Returns:
        Tuple of (success, message)
    """
    command = f"mkdir -p {mount_point}"
    stdout, stderr, exit_code = ssh.execute(command)

    if exit_code == 0:
        return True, f"Mount point {mount_point} created successfully"
    else:
        return False, f"Failed to create mount point: {stderr}"


def mount_nfs_share(ssh: SSHConnection, nfs_server: str, nfs_path: str,
                    mount_point: str, nfs_version: int = 3,
                    options: str = "ro,soft,timeo=30,retrans=2") -> Tuple[bool, str]:
    """
    Mount NFS share on Move device.

    Args:
        ssh: SSH connection to Move
        nfs_server: NFS server IP/hostname
        nfs_path: Path on NFS server to mount
        mount_point: Local mount point on Move
        nfs_version: NFS version (default 3)
        options: Mount options (default read-only with soft mount)

    Returns:
        Tuple of (success, message)
    """
    # Mount NFS share (no sudo needed, should be run as root)
    command = f'mount -t nfs -o nfsvers={nfs_version},{options} {nfs_server}:"{nfs_path}" {mount_point}'
    stdout, stderr, exit_code = ssh.execute(command)

    if exit_code == 0:
        return True, f"Successfully mounted {nfs_server}:{nfs_path} to {mount_point}"
    else:
        return False, f"Failed to mount NFS share: {stderr if stderr else stdout}"


def unmount_share(ssh: SSHConnection, mount_point: str, force: bool = False) -> Tuple[bool, str]:
    """
    Unmount share from Move device.

    Args:
        ssh: SSH connection to Move
        mount_point: Path to mount point
        force: Force unmount if True

    Returns:
        Tuple of (success, message)
    """
    force_flag = "-f " if force else ""
    command = f"umount {force_flag}{mount_point}"
    stdout, stderr, exit_code = ssh.execute(command)

    if exit_code == 0:
        return True, f"Successfully unmounted {mount_point}"
    else:
        return False, f"Failed to unmount: {stderr if stderr else stdout}"


def check_mount_status(ssh: SSHConnection, mount_point: str) -> Tuple[bool, Optional[str]]:
    """
    Check if mount point is currently mounted.

    Args:
        ssh: SSH connection to Move
        mount_point: Path to mount point

    Returns:
        Tuple of (is_mounted, mount_info)
    """
    command = f"mount | grep {mount_point}"
    stdout, stderr, exit_code = ssh.execute(command)

    if exit_code == 0 and stdout:
        return True, stdout
    else:
        return False, None


def list_samples(ssh: SSHConnection, mount_point: str, limit: int = 20) -> Tuple[bool, str]:
    """
    List sample files in mounted directory.

    Args:
        ssh: SSH connection to Move
        mount_point: Path to mounted samples
        limit: Maximum number of files to list

    Returns:
        Tuple of (success, file_list or error_message)
    """
    # Note: BusyBox ls doesn't support all standard ls options
    command = f"ls -la {mount_point}"
    stdout, stderr, exit_code = ssh.execute(command)

    if exit_code == 0:
        lines = stdout.split('\n')
        # Take first 'limit' lines
        limited_output = '\n'.join(lines[:limit + 3])  # +3 for total line and ..
        if len(lines) > limit + 3:
            limited_output += f"\n... ({len(lines) - limit - 3} more items)"
        return True, limited_output
    else:
        return False, f"Failed to list samples: {stderr if stderr else 'Mount point may not be accessible'}"


def test_write_protection(ssh: SSHConnection, mount_point: str) -> Tuple[bool, str]:
    """
    Test that mount is read-only by attempting to create a file.

    Args:
        ssh: SSH connection to Move
        mount_point: Path to mounted samples

    Returns:
        Tuple of (is_read_only, message)
    """
    test_file = f"{mount_point}/.test_write_{os.getpid()}"
    command = f"touch {test_file} 2>&1"
    stdout, stderr, exit_code = ssh.execute(command)

    if exit_code != 0:
        # Write failed - this is expected for read-only mount
        if "Read-only file system" in stdout or "Read-only file system" in stderr:
            return True, "Mount is correctly configured as read-only"
        else:
            return True, f"Write failed (read-only confirmed): {stderr if stderr else stdout}"
    else:
        # Write succeeded - this is BAD, mount is writable
        # Clean up the test file
        ssh.execute(f"rm {test_file}")
        return False, "WARNING: Mount is WRITABLE (should be read-only)"


import os  # for getpid in test_write_protection
