# Installation Guide

This guide covers installing, uninstalling, and reinstalling NFS sample access on the Ableton Move. Use the **automated script** for normal use, or follow the **manual steps** if you need fine-grained control.

---

## Automated Installation (Recommended)

### Quick Start

```bash
python scripts/install_move_nfs.py auto
```

That's it. No user intervention required.

### Usage Modes

**Auto mode** -- uninstalls previous config if present, then installs fresh:
```bash
python scripts/install_move_nfs.py auto
```

**Install only** -- fails if already installed:
```bash
python scripts/install_move_nfs.py install
```

**Uninstall** -- removes all NFS configuration from Move:
```bash
python scripts/install_move_nfs.py deinstall
```

### Custom Parameters

Override config values from the command line:

```bash
python scripts/install_move_nfs.py auto \
  --nfs-server 192.168.1.100 \
  --nfs-share /volume1/samples \
  --mount-point /data/Music
```

- `--nfs-server` -- NFS server hostname or IP
- `--nfs-share` -- NFS share path
- `--mount-point` -- Mount point on Move

### What the Script Does

1. Downloads and installs `mount.nfs` (nfs-utils 2.6.2 for ARM64) on the Move
2. Backs up `/etc/fstab` with a timestamp
3. Adds an NFS auto-mount entry to `/etc/fstab`
4. Creates the mount point directory
5. Tests the mount and verifies samples are accessible
6. Installs a delayed-mount init script to handle boot race conditions

### What Gets Installed on Move

| Path | Description |
|---|---|
| `/sbin/mount.nfs` | NFS mount helper binary |
| `/etc/fstab` | Auto-mount entry added |
| `/etc/fstab.backup.TIMESTAMP` | Backup of fstab before changes |
| `/etc/init.d/mount-samples-delayed.sh` | Delayed mount script for boot |
| `/etc/rc{2,3,4,5}.d/S99mount-samples-delayed` | Runlevel symlinks |
| `/data/UserData/UserLibrary/Samples/SamplesExternal/` | Mount point directory |

### Example Output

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
     - Imported
     - Processed

═══ INSTALLATION COMPLETE ═══

✓ NFS samples successfully configured!
Access samples at: /data/UserData/UserLibrary/Samples/SamplesExternal
Samples will auto-mount on every boot.
```

### Auto-Mount Behavior

After installation:
- Mounts automatically on every boot via `/etc/fstab`
- Gracefully skips mounting if the network is unavailable (`nofail` option)
- Delayed mount script retries after 10 seconds to handle slow network startup
- Boot continues normally even when offline

---

## Manual Installation

If you prefer to run each step yourself, or the automated script is not available.

### Prerequisites

- SSH access to Move: `ssh root@move.local`
- Network connectivity between Mac, Move, and NFS server
- NFS export already configured on the server (see [NFS Server Export](#nfs-server-export) below)

### Step 1: Install mount.nfs

Download and extract on Mac:
```bash
cd /tmp
curl -L -o nfs-common.deb "http://ftp.us.debian.org/debian/pool/main/n/nfs-utils/nfs-common_2.6.2-4+deb12u1_arm64.deb"
rm -rf nfs-extract && mkdir -p nfs-extract && cd nfs-extract
ar x ../nfs-common.deb
tar -xJf data.tar.xz
```

Transfer to Move:
```bash
scp /tmp/nfs-extract/sbin/mount.nfs root@move.local:/sbin/mount.nfs
ssh root@move.local "chmod +x /sbin/mount.nfs"
```

Verify:
```bash
ssh root@move.local "/sbin/mount.nfs --version"
# Expected: mount.nfs: (linux nfs-utils 2.6.2)
```

### Step 2: Backup fstab

```bash
ssh root@move.local "cp /etc/fstab /etc/fstab.backup.$(date +%Y%m%d_%H%M%S)"
```

### Step 3: Add fstab entry

```bash
ssh root@move.local 'echo "192.168.0.100:/volume2/homes/admin/Drive/10\040-\040ABLETON/User\040Library/Samples /data/UserData/UserLibrary/Samples/SamplesExternal nfs nfsvers=3,ro,nolock,soft,timeo=15,retrans=1,nofail 0 0" >> /etc/fstab'
```

Spaces in the NFS path must be encoded as `\040` (octal).

Verify:
```bash
ssh root@move.local "cat /etc/fstab"
```

### Step 4: Create mount point

```bash
ssh root@move.local "mkdir -p /data/UserData/UserLibrary/Samples/SamplesExternal"
```

### Step 5: Test mount

```bash
ssh root@move.local "mount /data/UserData/UserLibrary/Samples/SamplesExternal"
ssh root@move.local "mount | grep SamplesExternal"
ssh root@move.local "ls /data/UserData/UserLibrary/Samples/SamplesExternal"
```

### Step 6: Test auto-mount

```bash
ssh root@move.local "umount /data/UserData/UserLibrary/Samples/SamplesExternal"
ssh root@move.local "mount -a"
ssh root@move.local "mount | grep SamplesExternal"
```

Optional reboot test:
```bash
ssh root@move.local "reboot"
# Wait ~30 seconds
ssh root@move.local "mount | grep SamplesExternal"
```

### Manual Uninstall

```bash
ssh root@move.local "umount /data/UserData/UserLibrary/Samples/SamplesExternal"
ssh root@move.local "sed -i '\#SamplesExternal#d' /etc/fstab"
ssh root@move.local "rm -f /sbin/mount.nfs"
ssh root@move.local "rm -f /etc/init.d/mount-samples-delayed.sh"
ssh root@move.local "rm -f /etc/rc2.d/S99mount-samples-delayed /etc/rc3.d/S99mount-samples-delayed /etc/rc4.d/S99mount-samples-delayed /etc/rc5.d/S99mount-samples-delayed"
```

---

## fstab Entry Reference

Full entry:
```
192.168.0.100:/volume2/homes/admin/Drive/10\040-\040ABLETON/User\040Library/Samples /data/UserData/UserLibrary/Samples/SamplesExternal nfs nfsvers=3,ro,nolock,soft,timeo=15,retrans=1,nofail 0 0
```

Option breakdown:
- `nfsvers=3` -- NFS version 3
- `ro` -- Read-only
- `nolock` -- No file locking (rpc.statd not available on Move)
- `soft` -- Fail gracefully if server unavailable
- `timeo=15` -- Timeout 1.5 seconds (15 deciseconds)
- `retrans=1` -- 1 retry attempt
- `nofail` -- Continue boot even if mount fails

Original fstab on Move (for reference):
```
/dev/root            /                    auto       defaults              1  1
proc                 /proc                proc       defaults              0  0
devpts               /dev/pts             devpts     mode=0620,gid=5       0  0
tmpfs                /run                 tmpfs      mode=0755,nodev,nosuid,strictatime 0  0
tmpfs                /var/volatile        tmpfs      defaults,user_xattr   0  0

/dev/mmcblk0p1	/boot	vfat	defaults	0	0
/dev/mmcblk0p4	/data	ext4	defaults	0	0
```

---

## NFS Server Export

Configure your NFS server to export the samples directory. Steps vary by server type.

### Synology DSM

1. Log into DSM web interface
2. Go to: **Control Panel** > **Shared Folder**
3. Select your share (e.g., **homes**)
4. Click: **Edit** > **NFS Permissions** > **Create**
5. Set permissions:
   - **Client**: `move.local` or Move's IP address
   - **Privilege**: Read only
   - **User mapping**: Map to admin
   - **Security**: sys
   - **Options**: async, allow non-privileged ports, allow subfolder access

### Linux /etc/exports

```bash
# Add to /etc/exports
/path/to/samples  move.local(ro,async,insecure,no_subtree_check)

# Apply
exportfs -ra
```

### Verify Export

```bash
ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"
```

Or use the provided script:
```bash
python scripts/check_nfs_status.py
```

---

## Firmware Updates

### What gets preserved
- `/data` partition contents (including the mount point directory)
- User data and settings

### What gets reset
- `/sbin/mount.nfs` -- deleted, needs reinstall
- `/etc/fstab` -- may be reset to defaults
- Init scripts in `/etc/init.d/` and `/etc/rc*.d/`

### After a firmware update

Run one command:
```bash
python scripts/install_move_nfs.py auto
```

---

## Verification

### Using the Python script

```bash
python scripts/verify_mount.py
```

### Manual checklist

- [ ] mount.nfs installed: `ssh root@move.local "/sbin/mount.nfs --version"`
- [ ] fstab backup exists: `ssh root@move.local "ls -la /etc/fstab.backup*"`
- [ ] fstab entry correct: `ssh root@move.local "grep SamplesExternal /etc/fstab"`
- [ ] Mount point exists: `ssh root@move.local "ls -ld /data/UserData/UserLibrary/Samples/SamplesExternal"`
- [ ] NFS export active: `ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"`
- [ ] Mount works: `ssh root@move.local "mount | grep SamplesExternal"`
- [ ] Samples accessible: `ssh root@move.local "ls /data/UserData/UserLibrary/Samples/SamplesExternal"`
- [ ] Auto-mount works: unmount, run `mount -a`, verify
- [ ] Offline boot: boot without network, verify Move boots normally

---

## Troubleshooting

### Script fails to connect to Move

```bash
# Check network
ping move.local

# Test manual SSH
ssh root@move.local

# Check credentials
cat .env | grep MOVE_ROOT_PASSWORD
```

### Download fails

```bash
# Check internet
ping ftp.us.debian.org
```

If the Debian mirror is down, edit the URL in `scripts/install_move_nfs.py` to use an alternative mirror.

### Mount fails after installation

```bash
# Check NFS server export
python scripts/check_nfs_status.py

# Verify network from Move
ssh root@move.local "ping -c 3 192.168.0.100"

# Check export from server
ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"
```

### mount.nfs not found after firmware update

Symptom: `mount: bad option; for several filesystems (e.g. nfs, cifs) you might need a /sbin/mount.<type> helper program`

Solution: Reinstall with `python scripts/install_move_nfs.py auto`

### fstab entry causes boot hang

Cause: Missing `nofail` option or `hard` mount instead of `soft`.

Recovery:
```bash
ssh root@move.local "mount -o remount,rw /"
ssh root@move.local "cp /etc/fstab.backup /etc/fstab"
```

Then re-add the entry with correct options.

### Space encoding issues in fstab

- Wrong: `"10 - ABLETON"` (quotes) or `10\ -\ ABLETON` (backslash-space)
- Correct: `10\040-\040ABLETON` (octal encoding)

---

## Advanced Usage

### Programmatic use

```python
from scripts.install_move_nfs import main

# Auto install with defaults
result = main('auto')

# Custom parameters
result = main(
    mode='auto',
    nfs_server='192.168.1.100',
    nfs_share='/volume1/samples',
    mount_point='/data/Music'
)
```

### Scheduled reinstallation

```bash
# Add to crontab for periodic verification
0 2 * * * cd /path/to/move-network && python scripts/install_move_nfs.py auto >> /tmp/move-nfs-install.log 2>&1
```

---

## Move System Info

- **Architecture**: aarch64 (ARM 64-bit)
- **glibc**: 2.35
- **Shell**: BusyBox v1.35.0
- **Init system**: SysV init (rc.d)
- **NFS tools**: nfs-utils 2.6.2
