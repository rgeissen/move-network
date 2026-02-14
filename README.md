# Ableton Move NFS Sample Sharing

Mount your Ableton sample library from an NFS server to your Ableton Move device via NFS for live network access.

## Overview

This project provides Python scripts to manage NFS mounting between:
- **NFS Server** (e.g., 192.168.0.100) - Source of samples
- **Ableton Move** (move.local) - Target device

**Features:**
- Read-only network access to samples (protects your library)
- Live mounting (no storage used on Move)
- Easy mount/unmount management
- Comprehensive verification and troubleshooting tools

## Quick Start

### 1. Prerequisites

- Python 3.7 or higher
- SSH access to both NFS server and Ableton Move
- Both devices on the same local network
- NFS server with NFS service enabled

### 2. Installation

```bash
# Install Python dependencies
pip install -r requirements.txt

# Create environment file from template
cp .env.example .env

# Edit .env with your credentials
nano .env
```

### 3. Configure NFS Export on Your Server

**Configure your NFS server to export the samples directory:**

1. Access your NFS server's management interface
2. Enable the NFS service if not already enabled
3. Create or configure an NFS export for your samples directory
4. Set the export permissions:
   - **Client**: `move.local` (or specific IP of Move)
   - **Access**: Read only
   - **User mapping**: Map to appropriate user (e.g., admin, nobody)
   - **Security**: sys (or krb5 if using Kerberos)
   - **Options**: Enable asynchronous writes, allow non-privileged ports
5. Apply the configuration

**Note:** Specific steps vary by NFS server implementation (Synology DSM, FreeNAS, Linux /etc/exports, etc.). Consult your server's documentation for details.

### 4. Verify NFS Configuration

```bash
# Check that NFS is running and configured
python scripts/check_nfs_status.py
```

This will verify:
- NFS daemon is running on your NFS server
- Your samples directory is exported
- The directory exists and is accessible

### 5. Mount Samples on Move

```bash
# Mount the samples
python scripts/mount_samples.py
```

This script will:
- Connect to the Move device
- Create the mount point if needed
- Mount the NFS share
- Verify the mount succeeded
- List sample files to confirm access

### 6. Verify Everything Works

```bash
# Run comprehensive verification
python scripts/verify_mount.py
```

This checks:
- ✓ NFS server exports are active
- ✓ Move device is accessible
- ✓ Samples are mounted
- ✓ Files are readable
- ✓ Write protection is enforced
- ✓ Performance is acceptable

## Daily Usage

### Mount Samples

```bash
python scripts/mount_samples.py
```

Your samples will be accessible on the Move at:
```
/data/UserData/UserLibrary/Samples/SamplesExternal
```

### Unmount Samples

```bash
python scripts/unmount_samples.py
```

### Check Status

```bash
# Check NFS server status
python scripts/check_nfs_status.py

# Verify mount on Move
python scripts/verify_mount.py
```

## Configuration

### settings.yaml

Main configuration file at `config/settings.yaml`:

```yaml
nfs_server:
  hostname: "192.168.0.100"      # NFS server IP address
  ssh_port: 22                    # NFS server SSH port
  ssh_user: "admin"               # NFS server username
  share_path: "/volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples"

move:
  hostname: "move.local"          # Move hostname
  username: "ableton"             # Move username
  root_username: "root"           # Move root username
  mount_point: "/data/UserData/UserLibrary/Samples/SamplesExternal"
  ssh_port: 22                    # Move SSH port

nfs:
  version: 3                      # NFS version (3 or 4)
  options: "ro,nolock,soft,timeo=15,retrans=1,nofail"  # Mount options
  read_only: true                 # Enforce read-only
```

### .env

Credentials file (create from `.env.example`):

```bash
# NFS Server credentials
NFS_SERVER_SSH_PASSWORD=your_nfs_server_password

# Move credentials
MOVE_SSH_PASSWORD=your_move_password
MOVE_ROOT_PASSWORD=your_move_root_password

# Or use SSH keys (recommended):
# NFS_SERVER_SSH_KEY_PATH=/path/to/nfs_server/key
# MOVE_SSH_KEY_PATH=/path/to/move/key
```

**Important:** The `.env` file is gitignored to protect your credentials.

## Troubleshooting

### "Permission denied" on mount

**Cause:** NFS export permissions not configured for Move device

**Solution:**
1. Check NFS server export permissions allow the Move's IP or hostname
2. Verify with: `python scripts/check_nfs_status.py`
3. Ensure "Allow connections from non-privileged ports" is enabled on your NFS server

### "No route to host"

**Cause:** Network connectivity issue

**Solution:**
1. Verify both devices are on the same network
2. Test connectivity: `ping <nfs-server-ip>` from your Mac
3. Check NFS server firewall allows NFS (port 2049)

### "Mount point appears empty"

**Cause:** Wrong path or export not active

**Solution:**
1. Verify NFS export: `ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"`
2. Check the share path in `config/settings.yaml`
3. Ensure NFS service is enabled on your NFS server

### "Connection refused" to Move

**Cause:** SSH credentials or network issue

**Solution:**
1. Test SSH manually: `ssh ableton@move.local`
2. Verify credentials in `.env` file
3. Check Move is powered on and on network

### "Stale file handle"

**Cause:** NFS server restarted while mounted

**Solution:**
```bash
# Force unmount and remount
python scripts/unmount_samples.py
python scripts/mount_samples.py
```

### Slow performance

**Possible causes and solutions:**
1. Network latency - Use wired connection instead of WiFi
2. Try NFS v4 instead of v3 in `config/settings.yaml`
3. Adjust timeout values in NFS options

## Manual Commands

If you prefer manual control:

### Check NFS Server Exports

```bash
ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"
```

### Mount on Move (Manual)

```bash
ssh root@move.local 'mkdir -p /data/UserData/UserLibrary/Samples/SamplesExternal'
ssh root@move.local 'mount -t nfs -o ro,nolock,nfsvers=3 <nfs-server-ip>:"<share-path>" /data/UserData/UserLibrary/Samples/SamplesExternal'
```

### Check Mount Status

```bash
ssh ableton@move.local "mount | grep SamplesExternal"
```

### Unmount

```bash
ssh root@move.local "umount /data/UserData/UserLibrary/Samples/SamplesExternal"
```

## Advanced: Auto-Mount on Boot

**Use the automated installation script:**

```bash
# Install with defaults from config.yaml
python scripts/install_move_nfs.py auto

# Or override with custom parameters
python scripts/install_move_nfs.py auto \
  --nfs-server 192.168.1.100 \
  --nfs-share /volume1/samples \
  --mount-point /data/Music
```

This fully automated script handles:
- Installing NFS tools on Move
- Configuring /etc/fstab for auto-mount
- Testing the configuration
- Graceful offline boot with `nofail` option

**Available Parameters:**
- `--nfs-server` - Override NFS server hostname/IP
- `--nfs-share` - Override NFS share path
- `--mount-point` - Override mount point on Move

See [INSTALLATION.md](INSTALLATION.md) for complete details.

**Caution:** Auto-mount can cause boot delays if NFS server is offline. The script includes the `nofail` option to prevent this.

## Security Notes

- **Read-only enforcement**: Samples are mounted read-only to prevent accidental modification
- **Network restrictions**: NFS export should be limited to Move's IP address
- **Local network only**: Never expose NFS to the internet
- **SSH keys**: Use SSH keys instead of passwords for automation (more secure)
- **Credentials**: `.env` file is gitignored to avoid committing secrets

## Project Structure

```
move-network/
├── README.md                   # This file
├── requirements.txt            # Python dependencies
├── .env.example               # Environment template
├── .env                       # Your credentials (gitignored)
├── .gitignore                 # Git ignore rules
├── config/
│   └── settings.yaml          # Main configuration
├── scripts/
│   ├── install_move_nfs.py    # Automated NFS installation
│   ├── mount_samples.py       # Mount samples on Move
│   ├── unmount_samples.py     # Unmount samples
│   ├── verify_mount.py        # Verify and test mount
│   └── check_nfs_status.py    # Check NFS server status
└── utils/
    ├── ssh_helper.py           # SSH utilities
    └── move_helper.py          # Move-specific functions
```

## Requirements

- **NFS Server** with NFS service enabled (Synology, FreeNAS, Linux, etc.)
- **Ableton Move** with SSH access
- **Python 3.7+** on your Mac
- **Network** connectivity between devices

## FAQ

**Q: Can I modify samples on the Move?**
A: No, the mount is read-only for safety. This prevents accidental deletion or modification of your sample library.

**Q: Will this use storage on the Move?**
A: No, this is a live network mount. Files are streamed from the NFS server as needed.

**Q: What happens if the network connection drops?**
A: With soft mount options, operations will timeout gracefully. You may need to unmount and remount.

**Q: Can I use this with multiple Move devices?**
A: Yes, just add each Move's IP to the NFS server's export permissions.

**Q: Does this work over the internet?**
A: No, this is designed for local network use only. NFS should never be exposed to the internet.

## Support

If you encounter issues:

1. Run `python scripts/verify_mount.py` to diagnose
2. Run `python scripts/check_nfs_status.py` to check NFS server
3. Check the troubleshooting section above
4. Verify both devices are on the same network
5. Check SSH connectivity to both devices

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
