#!/usr/bin/env bash
# ============================================================================
# ByteVerity MDM v6.0 (v6.0-m4.5) — Verified Single-Line Installer
# Supports Linux x86_64 & arm64 with automatic SHA-256 + Ed25519 verification
# and air-gapped --from-local mode.
#
# Usage:
#   curl -fsSL https://byteverity.github.io/byteverity-mdm/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/byteverity/byteverity-mdm/main/install.sh | bash
#   bash install.sh --from-local /path/to/tarball.tar.gz --prefix ~/.local/byteverity-mdm
# ============================================================================
set -euo pipefail

PREFIX="${MDM_PREFIX:-$HOME/.byteverity-mdm}"
RELEASE_TAG="${MDM_RELEASE_TAG:-v6.0-m4.5}"
BASE_URL="${MDM_RELEASE_BASE_URL:-https://github.com/byteverity/byteverity-mdm/releases/download/${RELEASE_TAG}}"
LOCAL_TARBALL=""
EXPECTED_SHA256=""
SKIP_SIG="${MDM_SKIP_SIG:-0}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --prefix)       PREFIX="$2"; shift 2 ;;
    --from-local)   LOCAL_TARBALL="$2"; shift 2 ;;
    --sha256)       EXPECTED_SHA256="$2"; shift 2 ;;
    --tag)          RELEASE_TAG="$2"; BASE_URL="https://github.com/byteverity/byteverity-mdm/releases/download/${RELEASE_TAG}"; shift 2 ;;
    -h|--help)
      echo "Usage: install.sh [--prefix DIR] [--from-local TARBALL] [--sha256 HEX] [--tag TAG]"
      exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

ARCH="$(uname -m)"
case "$ARCH" in
  x86_64|amd64)   ARCH_NAME="linux-x86_64" ;;
  aarch64|arm64)  ARCH_NAME="linux-arm64" ;;
  *) echo "Unsupported architecture: $ARCH" >&2; exit 1 ;;
esac

TARBALL="byteverity-mdm-${RELEASE_TAG}-${ARCH_NAME}.tar.gz"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

if [[ -n "$LOCAL_TARBALL" ]]; then
  cp "$LOCAL_TARBALL" "${TMP_DIR}/${TARBALL}"
  if [[ -n "$EXPECTED_SHA256" ]]; then
    (cd "$TMP_DIR" && printf '%s  %s\n' "$EXPECTED_SHA256" "$TARBALL" | sha256sum -c -)
  fi
else
  echo "[mdm-install] Downloading ${TARBALL} from ${BASE_URL}..."
  curl -fsSL "${BASE_URL}/${TARBALL}" -o "${TMP_DIR}/${TARBALL}"
  curl -fsSL "${BASE_URL}/${TARBALL}.sha256" -o "${TMP_DIR}/${TARBALL}.sha256"
  (cd "$TMP_DIR" && sha256sum -c "${TARBALL}.sha256")
  if [[ -n "$EXPECTED_SHA256" ]]; then
    (cd "$TMP_DIR" && printf '%s  %s\n' "$EXPECTED_SHA256" "$TARBALL" | sha256sum -c -)
  fi
  if [[ "$SKIP_SIG" != "1" ]] && command -v openssl >/dev/null 2>&1; then
    curl -fsSL "${BASE_URL}/${TARBALL}.sig" -o "${TMP_DIR}/${TARBALL}.sig"
    curl -fsSL "${BASE_URL}/BYTEVERITY_RELEASE_PUBKEY.pem" -o "${TMP_DIR}/BYTEVERITY_RELEASE_PUBKEY.pem"
    openssl pkeyutl -verify -pubin -inkey "${TMP_DIR}/BYTEVERITY_RELEASE_PUBKEY.pem" \
      -rawin -in "${TMP_DIR}/${TARBALL}" -sigfile "${TMP_DIR}/${TARBALL}.sig"
    echo "[mdm-install] Ed25519 signature verified OK."
  fi
fi

mkdir -p "${PREFIX}"
tar -xzf "${TMP_DIR}/${TARBALL}" -C "${PREFIX}" --strip-components=1
chmod 755 "${PREFIX}/bin/"*

echo "[mdm-install] Installed ByteVerity MDM ${RELEASE_TAG} into ${PREFIX}/bin:"
ls -lh "${PREFIX}/bin" | grep -v '\.sig$'
echo "[mdm-install] Running cryptographic self-test..."
"${PREFIX}/bin/mdm" selftest
echo ""
echo "Add to PATH:  export PATH=\"${PREFIX}/bin:\$PATH\""
echo "Quickstart:   mdm demo --stores 16"
echo "License:      ${PREFIX}/EVALUATION_LICENSE.txt (ByteVerity Software & Evaluation Licence v1.0)"
