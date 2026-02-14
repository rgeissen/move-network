"""SSH connection utilities for remote command execution."""

import paramiko
from typing import Optional, Tuple
import os


class SSHConnection:
    """Helper class for SSH connections to remote devices."""

    def __init__(self, hostname: str, username: str, port: int = 22,
                 password: Optional[str] = None, key_path: Optional[str] = None):
        """
        Initialize SSH connection parameters.

        Args:
            hostname: Remote host address
            username: SSH username
            port: SSH port (default 22)
            password: SSH password (optional)
            key_path: Path to SSH private key (optional)
        """
        self.hostname = hostname
        self.username = username
        self.port = port
        self.password = password
        self.key_path = key_path
        self.client: Optional[paramiko.SSHClient] = None

    def connect(self) -> None:
        """Establish SSH connection."""
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            if self.key_path and os.path.exists(self.key_path):
                # Connect using SSH key
                self.client.connect(
                    hostname=self.hostname,
                    port=self.port,
                    username=self.username,
                    key_filename=self.key_path,
                    timeout=10
                )
            elif self.password:
                # Connect using password
                self.client.connect(
                    hostname=self.hostname,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                    timeout=10
                )
            else:
                # Try passwordless connection (existing SSH keys)
                self.client.connect(
                    hostname=self.hostname,
                    port=self.port,
                    username=self.username,
                    timeout=10
                )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to {self.hostname}: {e}")

    def execute(self, command: str) -> Tuple[str, str, int]:
        """
        Execute command via SSH.

        Args:
            command: Command to execute

        Returns:
            Tuple of (stdout, stderr, exit_code)
        """
        if not self.client:
            self.connect()

        try:
            stdin, stdout, stderr = self.client.exec_command(command)
            exit_code = stdout.channel.recv_exit_status()
            stdout_text = stdout.read().decode('utf-8').strip()
            stderr_text = stderr.read().decode('utf-8').strip()
            return stdout_text, stderr_text, exit_code
        except Exception as e:
            raise RuntimeError(f"Failed to execute command '{command}': {e}")

    def close(self) -> None:
        """Close SSH connection."""
        if self.client:
            self.client.close()
            self.client = None

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()


def create_connection_from_config(config: dict, device_key: str,
                                   password: Optional[str] = None,
                                   key_path: Optional[str] = None) -> SSHConnection:
    """
    Create SSH connection from configuration.

    Args:
        config: Configuration dictionary
        device_key: Device configuration key ('nfs_server' or 'move')
        password: Optional password override
        key_path: Optional SSH key path override

    Returns:
        SSHConnection instance
    """
    device_config = config.get(device_key, {})

    # Determine username field name based on device
    if device_key == 'nfs_server':
        username = device_config.get('ssh_user')
    elif device_key == 'move':
        username = device_config.get('root_username') or device_config.get('username')
    else:
        username = device_config.get('username')

    return SSHConnection(
        hostname=device_config.get('hostname'),
        username=username,
        port=device_config.get('ssh_port', 22),
        password=password,
        key_path=key_path
    )
