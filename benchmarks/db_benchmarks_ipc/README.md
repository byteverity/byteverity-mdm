# [DRAFT ONLY — SUBMITTED = 0] ByteVerity MDM v6.0 (M4.2) AGPLv3-Safe IPC-Only Adapter for `db-benchmarks/db-benchmarks`

> **Custody Guardrail:** `SUBMITTED = 0` / `PUBLISHED = 0`. Do NOT push or submit upstream without explicit Founder & legal approval.

## Strict AGPLv3 License Isolation Notice

- Upstream `https://github.com/db-benchmarks/db-benchmarks` is licensed under **GNU AGPLv3**.
- Static or dynamic linking (`lib*.so`, `dlopen`, `ctypes`, `cffi`, or in-process FFI) of proprietary ByteVerity binaries with AGPLv3 code is **STRICTLY PROHIBITED**.
- This adapter (`byteverity_mdm_ipc_adapter.py`, MIT License) enforces a **strict OS-process and `AF_UNIX` IPC boundary**:
  - Zero ByteVerity C/C++ headers, source code, static archives, or shared libraries are included or linked.
  - The standalone proprietary binaries (`/opt/byteverity-mdm/bin/{mdm60-compile,mdm60-server,mdm60-client}`) execute in separate OS address spaces invoked exclusively via `execve()` and `AF_UNIX` Unix domain socket IPC.
  - Matches ByteVerity MDM v6.0 `EVALUATION_LICENSE.txt` §2(c) and standard FSF GPLv3/AGPLv3 "aggregate / separate program" isolation boundaries.

## Verified MDM v6.0 (M4.2) Release Artifacts (Fetched Externally)

| Arch | Tarball | SHA-256 |
|---|---|---|
| `linux-x86_64` (`ZMM=0`, `EVEX/k-reg=0`) | `byteverity-mdm-v6.0-linux-x86_64.tar.gz` | `919c94e92320c114051ba4dda598d10b09167ff702c579181e6a3696dd07d684` |
| `linux-arm64` (`ARMv8.2-A`) | `byteverity-mdm-v6.0-linux-arm64.tar.gz` | `39f1482937e3c3b9ab425af6186779e809063df96034419a306ce30f97653178` |
| Signing Root | `BYTEVERITY_RELEASE_PUBKEY.pem` | `c274ef1051cdc5d064141672b4ef4426682c85453bf68e7ee55aa07c210237a5` |

## Smoke Verification

```bash
python3 byteverity_mdm_ipc_adapter.py \
  --mdm-bin-dir /opt/byteverity-mdm/bin \
  --parquet ./sample.parquet \
  --table sample \
  --out ./smoke_receipt.json
```

See [`smoke_receipt.json`](smoke_receipt.json) for the live verified IPC execution receipt (`within_eps = true`, `untracked_mmap_count = 0`, zero linking).

## Out-of-Scope Ecosystem Disqualifications Preserved Honestly
- **`quickwit-oss/search-benchmark-game`:** Out of scope (full-text BM25 IR inverted-index ranking benchmark; MDM v6.0 is an analytical SQL engine).
- **`nexmark/nexmark`:** Out of scope (continuous event-time streaming SQL with watermarks/tumbling windows; MDM v6.0 is a batch/analytical OLAP engine with MVCC WAL).
