# Umbrella Key Provisioning Runbook

**Status:** Draft
**Last updated:** 2026-09-02
**Scope:** Key distribution to air-gapped edge nodes via USB bundle

## Overview

This runbook documents the key ceremony for provisioning HUMMBL Umbrella
mesh nodes that lack network connectivity (air-gapped). Keys are generated
on the hub, bundled onto USB media, transported physically, and verified
on the target node.

**No actual keys appear in this document.** This is a procedure, not a key store.

## 1. Key Generation

### 1.1 HMAC-SHA256 signing key

Generate a 32-byte random key for bus message authentication:

```bash
# On the hub (Delta or Anvil)
openssl rand -bytes 32 > /tmp/umbrella-hmac.key
chmod 600 /tmp/umbrella-hmac.key
```

### 1.2 Ed25519 signing keypair (future)

For future message signing (not yet implemented):

```bash
# Generate Ed25519 keypair
openssl genpkey -algorithm ed25519 -out /tmp/umbrella-ed25519-private.pem
openssl pkey -in /tmp/umbrella-ed25519-private.pem -pubout -out /tmp/umbrella-ed25519-public.pem
```

### 1.3 Key identifiers

Each key gets a deterministic ID for tracking:

```bash
KEY_ID="umbrella-$(date +%Y%m%d)-$(openssl rand -hex 4)"
echo "Key ID: $KEY_ID"
```

Record the key ID in the hub's key registry at `~/.config/hummbl/umbrella-key-registry.toml`.

## 2. USB Bundle Format

### 2.1 Bundle structure

```
usb-bundle/
├── manifest.toml          # Key metadata (ID, type, node target, expiry)
├── umbrella-hmac.key      # HMAC-SHA256 key (32 bytes)
├── umbrella-ed25519-private.pem  # Ed25519 private key (future)
├── umbrella-ed25519-public.pem   # Ed25519 public key (future)
└── manifest.sig           # GPG signature of manifest.toml
```

### 2.2 Manifest format

```toml
# umbrella-key-manifest.toml
key_id = "umbrella-20260902-a1b2c3d4"
key_type = "hmac-sha256"
node_target = "edge-node-01"
generated_at = "2026-09-02T06:00:00Z"
generated_by = "devin@delta"
expires_at = "2027-09-02T00:00:00Z"
hub_fingerprint = "EE2202593FD3C403D8CFF8F4DEC9B1BC4B5F5407"
```

### 2.3 Bundle creation

```bash
BUNDLE_DIR="/tmp/usb-bundle"
mkdir -p "$BUNDLE_DIR"

# Copy keys
cp /tmp/umbrella-hmac.key "$BUNDLE_DIR/"

# Create manifest
cat > "$BUNDLE_DIR/manifest.toml" << EOF
key_id = "$KEY_ID"
key_type = "hmac-sha256"
node_target = "$NODE_NAME"
generated_at = "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
generated_by = "$(whoami)@$(hostname)"
expires_at = "2027-09-02T00:00:00Z"
hub_fingerprint = "EE2202593FD3C403D8CFF8F4DEC9B1BC4B5F5407"
EOF

# Sign manifest with hub GPG key
gpg --detach-sign --armor "$BUNDLE_DIR/manifest.toml"
mv "$BUNDLE_DIR/manifest.toml.asc" "$BUNDLE_DIR/manifest.sig"

# Copy to USB
cp -r "$BUNDLE_DIR" /media/usb/
```

## 3. Verification Protocol

### 3.1 On the target node

```bash
# 1. Mount USB
mount /dev/sdb1 /mnt/usb

# 2. Verify GPG signature
gpg --verify /mnt/usb/usb-bundle/manifest.sig /mnt/usb/usb-bundle/manifest.toml

# 3. Check fingerprint matches expected hub key
EXPECTED_FP="EE2202593FD3C403D8CFF8F4DEC9B1BC4B5F5407"
ACTUAL_FP=$(gpg --verify /mnt/usb/usb-bundle/manifest.sig 2>&1 | grep "Primary key fingerprint" | awk '{print $NF}')
if [ "$EXPECTED_FP" != "$ACTUAL_FP" ]; then
    echo "FINGERPRINT MISMATCH — do not install keys"
    exit 1
fi

# 4. Check expiry
EXPIRES=$(grep expires_at /mnt/usb/usb-bundle/manifest.toml | cut -d'"' -f2)
if [ "$(date -d "$EXPIRES" +%s)" -lt "$(date +%s)" ]; then
    echo "KEY EXPIRED — do not install"
    exit 1
fi

# 5. Install keys
cp /mnt/usb/usb-bundle/umbrella-hmac.key ~/.config/hummbl/umbrella-keys.toml
chmod 600 ~/.config/hummbl/umbrella-keys.toml
```

### 3.2 Out-of-band verification

After installation, verify key integrity via a separate channel:

1. Hub operator reads the key ID from the manifest
2. Hub operator calls the target node operator (phone, Signal, in-person)
3. Target node operator reads back the key ID from the installed keys
4. If IDs match, provisioning is confirmed
5. If IDs do not match, keys may have been substituted — revoke and re-provision

## 4. Interception Detection

### 4.1 Tamper evidence

- GPG signature on manifest detects any modification to the bundle metadata
- Key file hash should be verified out-of-band (hub reads hash, node reads hash, compare)
- USB media should be labeled with the key ID at provisioning time

### 4.2 Hash verification

```bash
# On hub
sha256sum /tmp/umbrella-hmac.key

# On target node (after install)
sha256sum ~/.config/hummbl/umbrella-keys.toml

# Compare out-of-band (phone call, Signal message)
```

If hashes do not match, the key was modified in transit. Revoke and re-provision.

## 5. Revocation Procedure

### 5.1 When to revoke

- Key compromise suspected
- Node lost or captured
- Key expired
- Node decommissioned

### 5.2 Revocation steps

1. **Hub side:** Remove the key ID from `umbrella-key-registry.toml`, add to `revoked-keys.toml`
2. **Node side:** Delete the key file: `rm ~/.config/hummbl/umbrella-keys.toml`
3. **Bus side:** Post a REVOCATION message: `python ~/bin/bus-global.py post devin all STATUS "host=delta UMBRELLA KEY REVOKED: key_id=<ID> node=<name> reason=<reason>"`
4. **Mesh side:** All nodes should reject messages signed with revoked keys

### 5.3 Key rotation

Keys should be rotated annually or upon compromise. Generate a new key
using Section 1, provision using Section 2-3, and revoke the old key
using Section 5.2.

## Security Notes

- **Never store keys in git.** The key registry tracks IDs and metadata, not key material.
- **Never transmit keys over the network.** USB-only for air-gapped nodes.
- **Always verify GPG signature and fingerprint** before installing keys.
- **Always perform out-of-band verification** after installation.
- **Destroy USB media** after successful provisioning (or securely erase).
