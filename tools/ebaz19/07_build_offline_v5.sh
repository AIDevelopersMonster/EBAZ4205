#!/usr/bin/env bash
# Offline candidate only. NEVER writes to board or NAND.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "Usage: sudo bash $0 /path/to/rootfs_clean_export.tar /path/to/new/build-v5" >&2
    exit 2
fi
(( EUID == 0 )) || { echo 'EBAZ19_V5_ABORT: use sudo for owner/device preservation' >&2; exit 3; }
BASE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SRC=$(readlink -f -- "$1")
TARGET=$2
[[ -f "$SRC" ]] || { echo "EBAZ19_V5_ABORT: no original rootfs tar: $SRC" >&2; exit 4; }
for util in mkfs.jffs2 python3 tar sha256sum stat; do
    command -v "$util" >/dev/null || { echo "EBAZ19_V5_ABORT: missing $util; sudo apt install mtd-utils python3 tar coreutils" >&2; exit 5; }
done
mkdir -p -- "$TARGET"
TARGET=$(readlink -f -- "$TARGET")
[[ -n "$TARGET" && "$TARGET" != / && "$TARGET" != /root && "$TARGET" != /var/tmp ]] || exit 6
[[ "$TARGET" != /mnt/c/* ]] || { echo 'EBAZ19_V5_ABORT: output belongs on WSL ext4, not NTFS' >&2; exit 7; }
[[ -z "$(find "$TARGET" -mindepth 1 -maxdepth 1 -print -quit)" ]] || { echo 'EBAZ19_V5_ABORT: use an empty output directory' >&2; exit 8; }
FILTERED="$TARGET/rootfs_firmware_candidate_v5.tar"
REPORT="$TARGET/EBAZ19_V5_CLEANUP_REPORT.txt"
python3 "$BASE/06_filter_clean_tar_v5.py" "$SRC" "$FILTERED" "$REPORT"
python3 "$BASE/05_audit_rootfs_tar.py" "$FILTERED" | tee "$TARGET/EBAZ19_V5_TAR_AUDIT.txt"
STAGING=$(mktemp -d /var/tmp/ebaz19-v5-stage-XXXXXXXX)
cleanup() { rm -rf -- "$STAGING"; }
trap cleanup EXIT
ROOT="$STAGING/rootfs"
mkdir -p "$ROOT"
printf 'EBAZ19_V5_EXTRACT_BEGIN: root-owned staging on WSL ext4\n'
tar -xf "$FILTERED" -C "$ROOT" --numeric-owner --same-owner --preserve-permissions
for path in sbin/init etc/inittab etc/network/interfaces etc/rcS.d/S95cgminer.sh etc/rc5.d/S05eth-autoneg etc/default/dropbear etc/dropbear/dropbear_ecdsa_host_key home/root/.ssh/authorized_keys; do
    [[ -e "$ROOT/$path" || -L "$ROOT/$path" ]] || { echo "EBAZ19_V5_ABORT: missing $path" >&2; exit 9; }
done
for path in dev proc sys run tmp; do
    [[ -d "$ROOT/$path" ]] || { echo "EBAZ19_V5_ABORT: missing /$path mountpoint" >&2; exit 10; }
done
[[ ! -e "$ROOT/var/dwang_btc_miner" && ! -e "$ROOT/var/HKDW.tar.gz" ]] || exit 11
printf 'EBAZ19_V5_REQUIRED_FILES_PASS\n'
# The legacy Linux 4.6 JFFS2 decoder supports none, zero, rtime and zlib; don't emit LZO.
COMPRESS_ARGS=()
if mkfs.jffs2 -L 2>&1 | grep -Eqi '(^|[^[:alnum:]])lzo([^[:alnum:]]|$)'; then
    COMPRESS_ARGS=(-x lzo)
fi
printf 'EBAZ19_V5_JFFS2_BUILD_BEGIN: -l -n -e 0x20000 -s 0x1000\n'
mkfs.jffs2 -l -n -e 0x20000 -s 0x1000 "${COMPRESS_ARGS[@]}" -d "$ROOT" -o "$TARGET/EBAZ4205-rootfs-clean-UNPADDED.jffs2"
python3 "$BASE/pad_jffs2_ff.py" "$TARGET/EBAZ4205-rootfs-clean-UNPADDED.jffs2" "$TARGET/EBAZ4205-rootfs-clean-64MiB-FIXED-DO_NOT_FLASH.img"
[[ $(stat -c '%s' "$TARGET/EBAZ4205-rootfs-clean-64MiB-FIXED-DO_NOT_FLASH.img") == 67108864 ]] || {
    echo 'EBAZ19_V5_ABORT: unexpected image size' >&2; exit 12;
}
python3 "$BASE/04_verify_jffs2.py" --self-test
python3 "$BASE/04_verify_jffs2.py" "$TARGET/EBAZ4205-rootfs-clean-UNPADDED.jffs2" | tee "$TARGET/EBAZ19_V5_CRC_REPORT.txt"
python3 "$BASE/04_verify_jffs2.py" "$TARGET/EBAZ4205-rootfs-clean-64MiB-FIXED-DO_NOT_FLASH.img" | tee -a "$TARGET/EBAZ19_V5_CRC_REPORT.txt"
sha256sum "$TARGET"/EBAZ4205-rootfs-clean-UNPADDED.jffs2 "$TARGET"/EBAZ4205-rootfs-clean-64MiB-FIXED-DO_NOT_FLASH.img > "$TARGET/SHA256.txt"
printf '\nEBAZ19_OFFLINE_IMAGE_BUILD_PASS\n'
printf 'Candidate built, NOT boot tested, NOT proven restorable, DO NOT FLASH!\n'
