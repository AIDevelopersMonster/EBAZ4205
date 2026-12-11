#!/usr/bin/env bash
# EBAZ-19 v4: source-side BusyBox tar stream, filter in WSL RAM before writing.
# NO NAND writes. No unfiltered tar saved on disk.
set -euo pipefail
BASE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
HOST=${EBAZ19_HOST:?Set EBAZ19_HOST to the verified board address}
EXPECTED=${EBAZ19_HOST_FP:?Set EBAZ19_HOST_FP to the independently verified ECDSA SHA256 fingerprint}
KEY=${EBAZ19_SSH_KEY:-"$HOME/.ssh/ebaz4205_ecdsa"}
KNOWN=${EBAZ19_KNOWN_HOSTS:-"$HOME/.ssh/known_hosts"}
OUT=${EBAZ19_OUTPUT_DIR:-"$HOME/EBAZ4205_EBAZ19"}
TARGET="$OUT/rootfs_clean_export.tar"

for tool in ssh ssh-keygen python3 sha256sum; do
  command -v "$tool" >/dev/null || { echo "EBAZ19_ABORT: missing $tool" >&2; exit 11; }
done
[[ -f "$KEY" && -r "$KEY" ]] || { echo "EBAZ19_ABORT: key missing: $KEY" >&2; exit 12; }
[[ -f "$KNOWN" ]] || { echo "EBAZ19_ABORT: missing known_hosts: $KNOWN" >&2; exit 13; }
MATCHED=$(ssh-keygen -F "$HOST" -f "$KNOWN" 2>/dev/null | awk '$2=="ecdsa-sha2-nistp256" {print $2" "$3; exit}')
[[ -n "$MATCHED" ]] || { echo 'EBAZ19_ABORT: ECDSA host key not found in WSL known_hosts' >&2; exit 14; }
FOUND=$(printf '%s\n' "$MATCHED" | ssh-keygen -lf - -E sha256 2>/dev/null | awk '{print $2}')
[[ "$FOUND" == "$EXPECTED" ]] || { echo "EBAZ19_ABORT: unexpected host key fingerprint $FOUND" >&2; exit 15; }
echo "EBAZ19_SSH_HOST_IDENTITY_PASS: $FOUND"
mkdir -p "$OUT"
[[ ! -e "$TARGET" ]] || { echo "EBAZ19_ABORT: output already exists; won't overwrite: $TARGET" >&2; exit 16; }
TEMP=$(mktemp "$OUT/rootfs_clean_export.partial.XXXXXXXX.tar")
cleanup() { rm -f -- "$TEMP"; }
trap cleanup EXIT INT TERM
printf '%s\n' 'EBAZ19_CLEAN_STREAM_BEGIN: raw TAR goes via SSH to WSL memory filter; excluded payloads are NOT saved.'
ssh -T -i "$KEY" \
  -o IdentitiesOnly=yes \
  -o StrictHostKeyChecking=yes \
  -o HostKeyAlgorithms=ecdsa-sha2-nistp256 \
  -o UpdateHostKeys=no \
  -o UserKnownHostsFile="$KNOWN" \
  -o PreferredAuthentications=publickey \
  -o PasswordAuthentication=no \
  "root@$HOST" sh -s \
  < "$BASE/01_export_rootfs_readonly.sh" \
  | python3 "$BASE/02_stream_filter.py" "$TEMP"
# The filter has already reopened and verified the TAR after streaming.
if [[ -f "$BASE/05_audit_rootfs_tar.py" ]]; then
  python3 "$BASE/05_audit_rootfs_tar.py" "$TEMP" | tee "$OUT/ROOTFS_TAR_AUDIT.txt"
fi
mv -- "$TEMP" "$TARGET"
sha256sum "$TARGET" > "$OUT/rootfs_clean_export_sha256.txt"
ls -lh "$TARGET"
echo "EBAZ19_CLEAN_EXPORT_PASS: $TARGET"
echo 'DO NOT FLASH: offline checks and independent recovery still required.'
