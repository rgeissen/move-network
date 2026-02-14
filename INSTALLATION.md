# Automated Installation for Ableton Move NFS

## Quick Start - Fully Automated

**After firmware update or factory reset, run this single command:**

```bash
python scripts/install_move_nfs.py auto
```

That's it! No user intervention required.

---

## What the Script Does

The automated installation script (`install_move_nfs.py`) handles:

✅ **Detection** - Checks if NFS is already installed
✅ **Deinstallation** - Removes old installation if present
✅ **Download** - Downloads NFS tools for ARM64
✅ **Installation** - Installs mount.nfs binary
✅ **Configuration** - Adds fstab entry with proper formatting
✅ **Testing** - Verifies mount works correctly
✅ **Verification** - Confirms everything is working

**Zero user prompts - fully automated!**

---

## Usage Modes

### Auto Mode (Recommended)
Deinstalls if needed, then installs fresh:
```bash
python scripts/install_move_nfs.py auto
```

### Install Only
Only install (fails if already installed):
```bash
python scripts/install_move_nfs.py install
```

### Deinstall Only
Remove NFS configuration:
```bash
python scripts/install_move_nfs.py deinstall
```

---

## What Gets Installed on Move

1. **`/sbin/mount.nfs`** - NFS mount helper (nfs-utils 2.6.2)
2. **`/etc/fstab`** - Auto-mount entry added
3. **`/etc/fstab.backup.TIMESTAMP`** - Backup of fstab before changes
4. **`/data/UserData/UserLibrary/Samples/SamplesExternal/`** - Mount point directory

---

## After Installation

### Samples Location on Move
```
/data/UserData/UserLibrary/Samples/SamplesExternal
```

### Verify Installation
```bash
# Check mount status
ssh root@move.local "mount | grep SamplesExternal"

# List samples
ssh root@move.local "ls /data/UserData/UserLibrary/Samples/SamplesExternal"

# Or use Python script
python scripts/verify_mount.py
```

### Auto-Mount Behavior
- ✅ Mounts automatically on every boot
- ✅ Gracefully fails if network unavailable (`nofail` option)
- ✅ Boot continues normally even offline
- ✅ ~1-2 second boot delay if network down

---

## When to Reinstall

Run the installation script after:

- ✅ **Firmware updates** - May reset /sbin and /etc
- ✅ **Factory reset** - Wipes all configuration
- ✅ **Manual changes** - If you modified fstab or removed mount.nfs
- ✅ **Troubleshooting** - Quick way to reset to known-good state

---

## Manual Deinstallation

If the automated script fails, you can manually deinstall:

```bash
# Unmount
ssh root@move.local "umount /data/UserData/UserLibrary/Samples/SamplesExternal"

# Remove fstab entry
ssh root@move.local "sed -i '\#SamplesExternal#d' /etc/fstab"

# Remove binary
ssh root@move.local "rm -f /sbin/mount.nfs"
```

---

## Configuration

The script uses settings from:

### `config/settings.yaml`
```yaml
nfs_server:
  hostname: "192.168.0.100"
  ssh_port: 22
  ssh_user: "admin"
  share_path: "/volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples"

move:
  hostname: "move.local"
  root_username: "root"
  mount_point: "/data/UserData/UserLibrary/Samples/SamplesExternal"

nfs:
  version: 3
  options: "ro,nolock,soft,timeo=15,retrans=1,nofail"
```

### `.env`
```bash
NFS_SERVER_SSH_PASSWORD=your_nfs_server_password
MOVE_SSH_PASSWORD=ableton
MOVE_ROOT_PASSWORD=ableton
```

---

## Installation Output Example

```
Ableton Move NFS Configuration
Automated installation/deinstallation script

Connecting to Move at move.local...
✓ Connected to Move
Checking current installation status...

╭─────────────────── Current Status ───────────────────╮
│ mount.nfs installed: ✗                               │
│ fstab entry exists: ✗                                │
│ Currently mounted: ✗                                 │
╰──────────────────────────────────────────────────────╯

═══ INSTALLATION ═══

1. Installing mount.nfs binary...
   Downloading nfs-utils package...
   Extracting package...
   Transferring to Move...
   ✓ mount.nfs installed: mount.nfs: (linux nfs-utils 2.6.2)

2. Backing up fstab...
   ✓ Backup created: /etc/fstab.backup.20260214_193442

3. Adding NFS mount to fstab...
   ✓ fstab entry added

4. Creating mount point...
   ✓ Mount point created

5. Testing mount...
   ✓ Mount successful
   ✓ Samples accessible:
     - Alternative
     - Alternative_LC
     - Imported
     - Processed
     - Splice

═══ INSTALLATION COMPLETE ═══

╭────────────────── Final Status ──────────────────╮
│ mount.nfs installed: ✓                           │
│ fstab entry exists: ✓                            │
│ Currently mounted: ✓                             │
╰──────────────────────────────────────────────────╯

✓ NFS samples successfully configured!
Access samples at: /data/UserData/UserLibrary/Samples/SamplesExternal
Samples will auto-mount on every boot.
```

---

## Troubleshooting

### Script fails to connect to Move

**Check network:**
```bash
ping move.local
```

**Check credentials in `.env`:**
```bash
cat .env | grep MOVE_ROOT_PASSWORD
```

**Test manual SSH:**
```bash
ssh root@move.local
# Password: ableton
```

### Download fails

**Check internet connection:**
```bash
ping ftp.us.debian.org
```

**Use alternative mirror:**
Edit `scripts/install_move_nfs.py` and change the download URL

### Mount fails after installation

**Check Synology NFS export:**
```bash
python scripts/check_nfs_status.py
```

**Verify network:**
```bash
ssh root@move.local "ping -c 3 192.168.0.100"
```

**Check Synology export:**
```bash
ssh -p 11111 admin@192.168.0.100 "showmount -e localhost | grep homes"
```

---

## Advanced Usage

### Custom NFS Server or Mount Point

You can override the configuration with command-line parameters:

```bash
# Use different NFS server
python scripts/install_move_nfs.py auto --nfs-server 192.168.1.100

# Use different share path
python scripts/install_move_nfs.py auto --nfs-share /volume1/music/samples

# Use different mount point on Move
python scripts/install_move_nfs.py auto --mount-point /data/Music

# Combine multiple parameters
python scripts/install_move_nfs.py auto \
  --nfs-server 192.168.1.50 \
  --nfs-share "/volume1/samples" \
  --mount-point "/data/Samples"
```

**Available Parameters:**
- `--nfs-server <hostname>` - NFS server hostname or IP (overrides config.yaml)
- `--nfs-share <path>` - NFS share path (overrides config.yaml)
- `--mount-point <path>` - Mount point on Move (overrides config.yaml)

### Run from Python
```python
from scripts.install_move_nfs import main

# Auto install/reinstall with defaults
result = main('auto')

# Install with custom parameters
result = main(
    mode='auto',
    nfs_server='192.168.1.100',
    nfs_share='/volume1/samples',
    mount_point='/data/Music'
)

# Install only
result = main('install')

# Deinstall only
result = main('deinstall')
```

### Scheduled Reinstallation
Add to cron for periodic verification:
```bash
0 2 * * * cd /Users/livin2rave/my_private_code/move-network && python scripts/install_move_nfs.py auto >> /tmp/move-nfs-install.log 2>&1
```

---

## Files Created

### On Mac
- `scripts/install_move_nfs.py` - Automated installation script
- `INSTALLATION.md` - This file
- `MOVE_INSTALLATION_GUIDE.md` - Detailed manual installation guide

### On Move
- `/sbin/mount.nfs` - NFS mount binary
- `/etc/fstab` - Modified with NFS entry
- `/etc/fstab.backup.*` - Backups of original fstab
- `/data/UserData/UserLibrary/Samples/SamplesExternal/` - Mount point

---

## Security Notes

- Script uses root password from `.env` (ensure `.env` is in `.gitignore`)
- NFS mount is read-only (samples cannot be modified from Move)
- Network access only (never exposed to internet)
- No authentication on NFS (relies on network isolation)

---

## Support

If installation fails:

1. Check the output for specific error messages
2. Run verification: `python scripts/verify_mount.py`
3. Check Synology: `python scripts/check_nfs_status.py`
4. Review logs and fstab: `ssh root@move.local "cat /etc/fstab"`
5. See manual installation guide: `MOVE_INSTALLATION_GUIDE.md`

---

*Last updated: February 14, 2026*
*Compatible with: Ableton Move (current firmware)*
*NFS tools: nfs-utils 2.6.2 for ARM64 (glibc 2.35)*
