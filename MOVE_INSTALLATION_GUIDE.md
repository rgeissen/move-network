# Ableton Move Filesystem Changes - Installation Guide

## Overview

This document details all changes made to the Ableton Move filesystem to enable NFS sample mounting. Use this guide to restore functionality after firmware updates or device resets.

---

## Changes Summary

### Files Added
1. **`/sbin/mount.nfs`** - NFS mount helper binary (nfs-utils 2.6.2 for ARM64)

### Files Modified
1. **`/etc/fstab`** - Added NFS auto-mount entry

### Backup Files Created
1. **`/etc/fstab.backup`** - Original fstab before any changes
2. **`/etc/fstab.before_nofail`** - Fstab before adding nofail option

---

## Complete Reinstallation Procedure

### Prerequisites
- SSH access to Move: `ssh root@move.local` (password: `ableton`)
- Network connectivity between Mac, Move, and Synology NAS
- Synology NFS export already configured (see Synology section below)

### Step 1: Install NFS Mount Helper

**Download and extract NFS tools (on Mac):**
```bash
cd /tmp
curl -L -o nfs-common.deb "http://ftp.us.debian.org/debian/pool/main/n/nfs-utils/nfs-common_2.6.2-4+deb12u1_arm64.deb"
rm -rf nfs-extract && mkdir -p nfs-extract && cd nfs-extract
ar x ../nfs-common.deb
tar -xJf data.tar.xz
```

**Transfer to Move:**
```bash
scp /tmp/nfs-extract/sbin/mount.nfs root@move.local:/sbin/mount.nfs
```

**Set permissions:**
```bash
ssh root@move.local "chmod +x /sbin/mount.nfs"
```

**Verify installation:**
```bash
ssh root@move.local "/sbin/mount.nfs --version"
# Expected output: mount.nfs: (linux nfs-utils 2.6.2)
```

### Step 2: Backup Current fstab

```bash
ssh root@move.local "cp /etc/fstab /etc/fstab.backup.$(date +%Y%m%d_%H%M%S)"
```

### Step 3: Add NFS Mount Entry to fstab

**Add the entry:**
```bash
ssh root@move.local 'echo "192.168.0.100:/volume2/homes/admin/Drive/10\040-\040ABLETON/User\040Library/Samples /data/UserData/UserLibrary/Samples/SamplesExternal nfs nfsvers=3,ro,nolock,soft,timeo=15,retrans=1,nofail 0 0" >> /etc/fstab'
```

**Note:** Spaces in the NFS path are encoded as `\040` (octal code for space character)

**Verify fstab:**
```bash
ssh root@move.local "cat /etc/fstab"
```

Expected output should include:
```
192.168.0.100:/volume2/homes/admin/Drive/10\040-\040ABLETON/User\040Library/Samples /data/UserData/UserLibrary/Samples/SamplesExternal nfs nfsvers=3,ro,nolock,soft,timeo=15,retrans=1,nofail 0 0
```

### Step 4: Create Mount Point

```bash
ssh root@move.local "mkdir -p /data/UserData/UserLibrary/Samples/SamplesExternal"
```

### Step 5: Test Mount

**Manual mount test:**
```bash
ssh root@move.local "mount /data/UserData/UserLibrary/Samples/SamplesExternal"
```

**Verify mount:**
```bash
ssh root@move.local "mount | grep SamplesExternal"
```

Expected output:
```
192.168.0.100:/volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples on /data/UserData/UserLibrary/Samples/SamplesExternal type nfs (ro,relatime,vers=3,rsize=131072,wsize=131072,namlen=255,soft,nolock,proto=tcp,timeo=15,retrans=1,sec=sys,mountaddr=192.168.0.100,mountvers=3,mountport=892,mountproto=udp,local_lock=all,addr=192.168.0.100)
```

**List samples:**
```bash
ssh root@move.local "ls -la /data/UserData/UserLibrary/Samples/SamplesExternal"
```

### Step 6: Test Auto-Mount on Boot

**Unmount and test fstab:**
```bash
ssh root@move.local "umount /data/UserData/UserLibrary/Samples/SamplesExternal"
ssh root@move.local "mount -a"
ssh root@move.local "mount | grep SamplesExternal"
```

**Reboot test (optional):**
```bash
ssh root@move.local "reboot"
# Wait 30 seconds for Move to restart
ssh root@move.local "mount | grep SamplesExternal"
```

---

## Detailed File Contents

### /etc/fstab Entry

**Full entry to add:**
```
192.168.0.100:/volume2/homes/admin/Drive/10\040-\040ABLETON/User\040Library/Samples /data/UserData/UserLibrary/Samples/SamplesExternal nfs nfsvers=3,ro,nolock,soft,timeo=15,retrans=1,nofail 0 0
```

**Breakdown:**
- **NFS Server:** `192.168.0.100`
- **NFS Path:** `/volume2/homes/admin/Drive/10 - ABLETON/User Library/Samples` (spaces as `\040`)
- **Mount Point:** `/data/UserData/UserLibrary/Samples/SamplesExternal`
- **Filesystem:** `nfs`
- **Options:**
  - `nfsvers=3` - Use NFS version 3
  - `ro` - Read-only
  - `nolock` - No file locking (rpc.statd not available on Move)
  - `soft` - Fail gracefully if server unavailable
  - `timeo=15` - Timeout 1.5 seconds (15 deciseconds)
  - `retrans=1` - 1 retry attempt
  - `nofail` - Continue boot even if mount fails (offline-friendly)
- **Dump:** `0` - No backup
- **fsck:** `0` - No filesystem check

### Original fstab (for reference)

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

## NFS Server Export Configuration

### Configuration Steps

Configure your NFS server to export the samples directory. The specific steps vary by server:

**For Synology DSM:**
1. Log into DSM web interface
2. Go to: **Control Panel** → **Shared Folder**
3. Select your share (e.g., **homes**)
4. Click: **Edit** → **NFS Permissions** → **Create**
5. Configure permissions as described below

**For Linux /etc/exports:**
1. Edit `/etc/exports`
2. Add export line (see format below)
3. Run `exportfs -ra` to apply

**Required Export Settings:**
- **Client:** `move.local` or Move's IP address (or `*` for any client)
- **Privilege:** Read only
- **User mapping:** Map to admin or appropriate user
- **Security:** sys (or krb5 if using Kerberos)
- **Options:** async, allow non-privileged ports, allow subfolder access

### Verify NFS Export

From Mac (adjust port and credentials for your server):
```bash
ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"
```

Expected output should include your export path.

---

## Verification Checklist

After reinstallation, verify each step:

- [ ] **mount.nfs installed:** `ssh root@move.local "/sbin/mount.nfs --version"`
- [ ] **fstab backup exists:** `ssh root@move.local "ls -la /etc/fstab.backup*"`
- [ ] **fstab entry correct:** `ssh root@move.local "grep SamplesExternal /etc/fstab"`
- [ ] **Mount point exists:** `ssh root@move.local "ls -ld /data/UserData/UserLibrary/Samples/SamplesExternal"`
- [ ] **NFS server export active:** `ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"`
- [ ] **Manual mount works:** `ssh root@move.local "mount | grep SamplesExternal"`
- [ ] **Samples accessible:** `ssh root@move.local "ls /data/UserData/UserLibrary/Samples/SamplesExternal"`
- [ ] **Auto-mount works:** Unmount, run `mount -a`, verify
- [ ] **Boot test (optional):** Reboot Move, verify samples mount automatically
- [ ] **Offline boot test:** Boot without network, verify Move boots normally

---

## Python Scripts for Management

Once Move is configured, use these scripts from Mac:

### Check Status
```bash
python scripts/check_nfs_status.py    # Verify NFS server status
python scripts/verify_mount.py         # Comprehensive verification
```

### Manual Mount/Unmount
```bash
python scripts/mount_samples.py        # Mount samples
python scripts/unmount_samples.py      # Unmount samples
```

---

## Troubleshooting

### mount.nfs not found after firmware update

**Symptom:** `mount: bad option; for several filesystems (e.g. nfs, cifs) you might need a /sbin/mount.<type> helper program`

**Solution:** Reinstall mount.nfs (see Step 1)

### fstab entry causes boot hang

**Symptom:** Move hangs during boot

**Cause:** Missing `nofail` option or `hard` mount instead of `soft`

**Solution:**
```bash
# Boot into recovery or SSH from another session
ssh root@move.local "mount -o remount,rw /"
ssh root@move.local "cp /etc/fstab.backup /etc/fstab"
# Re-add entry with correct options
```

### Samples not mounting after reboot

**Check network:**
```bash
ssh root@move.local "ping -c 3 192.168.0.100"
```

**Check NFS server exports:**
```bash
ssh -p <port> <user>@<nfs-server-ip> "showmount -e localhost"
```

**Manual mount:**
```bash
ssh root@move.local "mount /data/UserData/UserLibrary/Samples/SamplesExternal"
```

### Space encoding issues in fstab

**Wrong:** Using quotes `"10 - ABLETON"` or backslash-space `10\ -\ ABLETON`

**Correct:** Octal encoding `10\040-\040ABLETON`

---

## Quick Reinstall Script

Save this as `reinstall_move_nfs.sh`:

```bash
#!/bin/bash
# Quick reinstall script for Move NFS configuration

echo "=== Ableton Move NFS Reinstallation ==="
echo ""

# Step 1: Download and install mount.nfs
echo "Step 1: Installing mount.nfs..."
cd /tmp
curl -sL -o nfs-common.deb "http://ftp.us.debian.org/debian/pool/main/n/nfs-utils/nfs-common_2.6.2-4+deb12u1_arm64.deb"
rm -rf nfs-extract && mkdir -p nfs-extract && cd nfs-extract
ar x ../nfs-common.deb && tar -xJf data.tar.xz
scp sbin/mount.nfs root@move.local:/sbin/mount.nfs
ssh root@move.local "chmod +x /sbin/mount.nfs"
echo "✓ mount.nfs installed"
echo ""

# Step 2: Backup fstab
echo "Step 2: Backing up fstab..."
ssh root@move.local "cp /etc/fstab /etc/fstab.backup.$(date +%Y%m%d_%H%M%S)"
echo "✓ fstab backed up"
echo ""

# Step 3: Add fstab entry
echo "Step 3: Adding NFS mount to fstab..."
ssh root@move.local 'echo "192.168.0.100:/volume2/homes/admin/Drive/10\040-\040ABLETON/User\040Library/Samples /data/UserData/UserLibrary/Samples/SamplesExternal nfs nfsvers=3,ro,nolock,soft,timeo=15,retrans=1,nofail 0 0" >> /etc/fstab'
echo "✓ fstab updated"
echo ""

# Step 4: Create mount point
echo "Step 4: Creating mount point..."
ssh root@move.local "mkdir -p /data/UserData/UserLibrary/Samples/SamplesExternal"
echo "✓ Mount point created"
echo ""

# Step 5: Test mount
echo "Step 5: Testing mount..."
ssh root@move.local "mount /data/UserData/UserLibrary/Samples/SamplesExternal"
if ssh root@move.local "mount | grep -q SamplesExternal"; then
    echo "✓ Mount successful!"
    ssh root@move.local "ls /data/UserData/UserLibrary/Samples/SamplesExternal | head -5"
else
    echo "✗ Mount failed - check Synology NFS export"
    exit 1
fi

echo ""
echo "=== Installation Complete ==="
echo "Samples are mounted and will auto-mount on boot."
```

**Usage:**
```bash
chmod +x reinstall_move_nfs.sh
./reinstall_move_nfs.sh
```

---

## Firmware Update Impact

### What Gets Preserved
- `/data` partition contents (including `/data/UserData/UserLibrary/Samples/SamplesExternal` directory)
- User data and settings

### What Gets Reset
- **`/sbin/mount.nfs`** - Will be deleted (needs reinstall)
- **`/etc/fstab`** - May be reset to defaults (needs re-adding entry)
- System binaries and configuration

### After Firmware Update
1. Reinstall `/sbin/mount.nfs` (Step 1)
2. Re-add fstab entry (Step 3)
3. Test mount (Step 5)

**Or simply run the quick reinstall script**

---

## Files to Archive

Keep these files backed up on your Mac for easy reinstallation:

1. **NFS binary:** `/tmp/nfs-extract/sbin/mount.nfs`
2. **This guide:** `MOVE_INSTALLATION_GUIDE.md`
3. **Reinstall script:** `reinstall_move_nfs.sh`
4. **fstab entry:** (documented in this file)

---

## Security Notes

- Root password: `ableton` (default on Move)
- NFS mount is read-only (samples cannot be modified from Move)
- Network access restricted to local network only
- No authentication on NFS (relies on network isolation)

---

## Summary

**Files Modified on Move:**
- ✅ `/sbin/mount.nfs` - Added
- ✅ `/etc/fstab` - Modified (one line added)
- ✅ `/etc/fstab.backup*` - Created
- ✅ `/data/UserData/UserLibrary/Samples/SamplesExternal/` - Created

**Reinstall Time:** ~2-3 minutes

**Persistence:** Auto-mounts on every boot via fstab

---

*Last updated: February 14, 2026*
*Compatible with: Ableton Move firmware (current version)*
*NFS tools version: nfs-utils 2.6.2 for ARM64*
