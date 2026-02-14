# ✅ Setup Complete: NFS Samples on Ableton Move

## 🎉 Success Summary

Your Ableton sample library is now accessible on your Move device via NFS, with automatic mounting on boot!

### Current Status

**✓ Samples are mounted and accessible at:**
```
/data/UserData/UserLibrary/Samples/SamplesExternal
```

**✓ Auto-mount configured:**
- Startup script installed: `/etc/init.d/mount-samples.sh`
- Samples will automatically mount when Move boots
- No manual intervention needed

**✓ Python scripts updated:**
- All scripts now use root access for mounting
- Compatible with Move's BusyBox environment
- Include proper error handling

## What Was Accomplished

### 1. NFS Server Export (✅ Complete)
- Configured NFS export for samples directory
- Read-only access enforced
- Accessible to Move device

### 2. NFS Tools Installation on Move (✅ Complete)
- Downloaded and installed `mount.nfs` (nfs-utils 2.6.2) for ARM64
- Binary installed at: `/sbin/mount.nfs`
- Compatible with Move's glibc 2.35

### 3. NFS Mount Configuration (✅ Complete)
- Mount options: `ro,nolock,nfsvers=3,soft,timeo=30,retrans=2`
- `nolock` required (Move doesn't have rpc.statd)
- Read-only enforced for safety

### 4. Auto-Mount on Boot (✅ Complete)
- Startup script: `/etc/init.d/mount-samples.sh`
- Runs automatically in runlevels 2, 3, 4, 5
- Graceful handling if network not ready

### 5. Python Scripts Updated (✅ Complete)
- Use root credentials for mounting
- No sudo/su complications
- Proper SSH connection management

## Sample Library Contents

Your mounted samples include:
- **Alternative** - Alternative samples
- **Alternative_LC** - Large collection (88 items)
- **Imported** - Imported samples (40,960 items!)
- **Processed** - Processed samples
- **Splice** - Splice samples

## Usage

### Check Status
```bash
# Using startup script
ssh root@move.local '/etc/init.d/mount-samples.sh status'

# Using Python script
python scripts/verify_mount.py

# Manual check
ssh root@move.local 'mount | grep SamplesExternal'
```

### Mount Manually (if needed)
```bash
# Using startup script
ssh root@move.local '/etc/init.d/mount-samples.sh start'

# Using Python script
python scripts/mount_samples.py

# Direct command
ssh root@move.local 'mount -t nfs -o ro,nolock,nfsvers=3,soft,timeo=30,retrans=2 192.168.0.100:"/volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples" /data/UserData/UserLibrary/Samples/SamplesExternal'
```

### Unmount (if needed)
```bash
# Using startup script
ssh root@move.local '/etc/init.d/mount-samples.sh stop'

# Using Python script
python scripts/unmount_samples.py

# Direct command
ssh root@move.local 'umount /data/UserData/UserLibrary/Samples/SamplesExternal'
```

### Restart Mount
```bash
ssh root@move.local '/etc/init.d/mount-samples.sh restart'
```

## Python Scripts Available

All scripts have been updated and tested:

- **`scripts/mount_samples.py`** - Mount samples on Move (uses root)
- **`scripts/unmount_samples.py`** - Unmount samples (uses root)
- **`scripts/verify_mount.py`** - Comprehensive verification tests
- **`scripts/check_nfs_status.py`** - Check Synology NFS status
- **`scripts/setup_automount.py`** - Configure auto-mount (already done)

## Configuration Files

### `config/settings.yaml`
```yaml
nfs_server:
  hostname: "192.168.0.100"
  ssh_port: 22
  ssh_user: "admin"
  share_path: "/volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples"

move:
  hostname: "move.local"
  username: "ableton"
  root_username: "root"
  mount_point: "/data/UserData/UserLibrary/Samples/SamplesExternal"
  ssh_port: 22

nfs:
  version: 3
  options: "ro,nolock,soft,timeo=30,retrans=2"
  read_only: true
```

### `.env`
```bash
NFS_SERVER_SSH_PASSWORD=your_nfs_server_password
MOVE_SSH_PASSWORD=ableton
MOVE_ROOT_PASSWORD=ableton
```

## Technical Details

### NFS Mount Details
- **Protocol**: NFSv3
- **Server**: 192.168.0.100 (NFS Server)
- **Export**: /volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples
- **Mount Point**: /data/UserData/UserLibrary/Samples/SamplesExternal
- **Options**: ro,nolock,soft,timeo=30,retrans=2
- **Access**: Read-only

### Move System Info
- **Architecture**: aarch64 (ARM 64-bit)
- **glibc**: 2.35
- **Shell**: BusyBox v1.35.0
- **Root Password**: ableton
- **NFS Tools**: nfs-utils 2.6.2

### Startup Script Locations
- **Init script**: `/etc/init.d/mount-samples.sh`
- **Runlevel 2**: `/etc/rc2.d/S99mount-samples`
- **Runlevel 3**: `/etc/rc3.d/S99mount-samples`
- **Runlevel 4**: `/etc/rc4.d/S99mount-samples`
- **Runlevel 5**: `/etc/rc5.d/S99mount-samples`
- **Shutdown**: `/etc/rc0.d/K01mount-samples`, `/etc/rc1.d/K01mount-samples`, `/etc/rc6.d/K01mount-samples`

## Troubleshooting

### If samples aren't mounted after reboot:
```bash
# Check if startup script ran
ssh root@move.local '/etc/init.d/mount-samples.sh status'

# Manually start if needed
ssh root@move.local '/etc/init.d/mount-samples.sh start'
```

### If mount fails:
```bash
# Check NFS server status
python scripts/check_nfs_status.py

# Check network connectivity
ping 192.168.0.100
ssh ableton@move.local 'ping -c 3 192.168.0.100'

# Check NFS export on server
ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"

# Run comprehensive verification
python scripts/verify_mount.py
```

### If you need to rebuild mount.nfs:
The binary is currently at `/sbin/mount.nfs` on the Move. If it gets deleted:
```bash
# Re-download and install (from Mac)
cd /tmp && curl -L -o nfs-common.deb "http://ftp.us.debian.org/debian/pool/main/n/nfs-utils/nfs-common_2.6.2-4+deb12u1_arm64.deb"
mkdir -p nfs-extract && cd nfs-extract
ar x ../nfs-common.deb && tar -xJf data.tar.xz
scp sbin/mount.nfs root@move.local:/sbin/mount.nfs
ssh root@move.local "chmod +x /sbin/mount.nfs"
```

## Security Notes

- ✅ **Read-only mount** - Samples cannot be modified from Move
- ✅ **Local network only** - NFS not exposed to internet
- ✅ **No file locking** - `nolock` option (safe for read-only)
- ⚠️  **Root password in .env** - Keep `.env` secure (already in `.gitignore`)

## Performance

- **Network**: Local 1Gbps ethernet (or WiFi)
- **Latency**: Minimal for local network
- **Read speed**: Limited by network, not NFS
- **Storage**: Zero storage used on Move (network streaming)

## Next Steps (Optional)

### Add More Sample Libraries
Edit `/etc/init.d/mount-samples.sh` to add additional mounts

### Use SSH Keys Instead of Passwords
```bash
# Generate key
ssh-keygen -t ed25519 -f ~/.ssh/move_rsa

# Copy to Move
ssh-copy-id -i ~/.ssh/move_rsa root@move.local

# Update .env
MOVE_SSH_KEY_PATH=/Users/yourname/.ssh/move_rsa
```

### Monitor Mount Status
Create a cron job to check and auto-remount if disconnected

## Files Modified/Created

### On Move Device
- `/sbin/mount.nfs` - NFS mount helper binary (NEW)
- `/etc/init.d/mount-samples.sh` - Startup script (NEW)
- `/etc/rc*.d/S99mount-samples` - Runlevel symlinks (NEW)
- `/etc/fstab.backup` - Backup of original fstab (NEW)

### On Mac
- `config/settings.yaml` - Updated with root_username and nolock
- `.env` - Updated with all passwords
- `scripts/*.py` - All scripts updated for root access
- `utils/move_helper.py` - Removed sudo commands
- `scripts/setup_automount.py` - New script (created)
- `SETUP_COMPLETE.md` - This file (NEW)

## Summary

✅ **Everything is working!**
- Samples are mounted
- Auto-mount configured for boot
- Python scripts ready to use
- All documentation complete

**Your Ableton Move now has seamless access to your entire sample library over the network!** 🎵

---

*Setup completed: February 14, 2026*
*NFS mount persists across reboots via startup script*
