# ByteVerity MDM v6.0 (`v6.0-m4.5`)

**Bounded-memory analytical SQL engine, native S3/Parquet/Iceberg v2 Lakehouse, and autonomous encrypted Edge-to-HQ WAN reconciliation — in one ~4 MB C++20 binary suite for Linux `x86_64` (`x86-64-v3`, `ZMM=0`) and `ARM64` (`Graviton` / `ARMv8.2-A`).**

- **Product Website & Docs:** [https://byteverity.github.io/byteverity-mdm/](https://byteverity.github.io/byteverity-mdm/)
- **SQL & Lakehouse Reference:** [https://byteverity.github.io/byteverity-mdm/docs/](https://byteverity.github.io/byteverity-mdm/docs/) · [sql-reference.md](https://byteverity.github.io/byteverity-mdm/docs/sql-reference.md)
- **Benchmarks & AWS Qualification Receipts:** [https://byteverity.github.io/byteverity-mdm/benchmarks/](https://byteverity.github.io/byteverity-mdm/benchmarks/)
- **Latest Signed Release (`v6.0-m4.5`):** [GitHub Releases](https://github.com/byteverity/byteverity-mdm/releases/tag/v6.0-m4.5)
- **Full Multi-Engine Benchmarks Hub:** [https://byteverity.github.io/byteverity-benchmarks/](https://byteverity.github.io/byteverity-benchmarks/)

---

## One-Line Install (SHA-256 + Ed25519 Verified)

```bash
curl -fsSL https://byteverity.github.io/byteverity-mdm/install.sh | bash
export PATH="$HOME/.byteverity-mdm/bin:$PATH"
```

Auto-detects Linux `x86_64` / `arm64`, downloads the signed `v6.0-m4.5` bundle (`4.10 MB` x86_64 / `3.62 MB` arm64), verifies both `SHA-256` and ByteVerity's `Ed25519` detached signature against [`BYTEVERITY_RELEASE_PUBKEY.pem`](BYTEVERITY_RELEASE_PUBKEY.pem), and runs `mdm selftest`. Air-gapped installs are supported via `bash install.sh --from-local <tarball> --sha256 <hex>`.

---

## What ByteVerity MDM v6.0 (`v6.0-m4.5`) Is Today

MDM v6.0 unifies three capabilities that enterprises typically assemble from 4–6 separate systems (an operational/analytical SQL engine, a cloud lakehouse query engine, CDC/replication tooling, and cryptographic audit verification) inside a single dependency-free native C++20 footprint (`libc` / `libm` / `libstdc++` only — zero JVM, zero Python, zero linked OpenSSL/libcurl/Arrow `.so` dependencies):

1. **Bounded-Memory Analytical SQL & Storage Engine (`mdm60-server`, `mdm60-compile`, `mdm60-client`):**
   - Runs from **`2 GiB` edge VMs** (`t3a.small`, zero OOM, zero swap) up to **1B-row multi-worker analytical workloads** (`c6a.4xlarge`) governed by kernel-reconciled `MemoryLedger` (`PRAGMA MEMORY_RECONCILE`, `0` untracked mmaps).
   - `11.4×` order-preserving columnar compression (`.mdm50`), WAL/MVCC durability, multi-table joins, window functions, CTEs, and formally verified **`0.0-ULP`** permutation-invariant parallel floating-point aggregation.
2. **Native Apache Parquet & Iceberg v2 Lakehouse over Local Disk, `s3://` & `https://`:**
   - Directly queries and exports **Apache Parquet** (Snappy / ZSTD) and **Apache Iceberg v2** (snapshot lineage, time-travel, position & equality deletes) with **column projection**, **row-group min/max pruning**, and a **constant-memory streaming row-group aggregator**.
   - Built-in AWS SigV4 + runtime `dlopen` **TLS 1.3 keep-alive connection pool** (`99.9988%` connection reuse measured on ARM64 Graviton), **parallel coalesced S3 Range-GET prefetch**, paginated `ListObjectsV2` wildcard globs (`s3://bucket/prefix/*.parquet`), and **parallel S3 Multipart Upload with automatic abort on failure**.
3. **Autonomous Reconciled Edge-to-HQ WAN Mesh (`mdm serve`, `mdm-hq-iceberg-export`, `mdm-conv-verify`):**
   - Edge stores run fully autonomously through multi-day WAN blackouts (no distributed consensus required per local transaction) and continuously reconcile through regional hubs to Global HQ using compact, authenticated algebraic **Z-set delta capsules** wrapped in **`X25519 + ChaCha20-Poly1305 + Ed25519`** envelopes.
   - Reports **4-valued epistemic status** (`EXACT_COMPLETE`, `PROVISIONAL_INCOMPLETE`, `CONFLICT_BLOCKED`, `GAP_OR_TAMPER_REJECTED`), detects stale-catalog conflicts, verifies exact **`0-ULP`** oracle parity, emits independently verifiable cryptographic receipts (`.mdmrec` & MIT `.bvcert`), and publishes Global HQ's durable WAL straight into **Apache Iceberg v2 snapshots**.

---

## 30-Second Quickstarts

### 1. Autonomous Edge-to-HQ WAN Demo (Encrypted Z-Set Sync + Conflict Resolution + Receipts)
```bash
mdm selftest
mdm demo --stores 16
```

### 2. Query Live Public AWS S3 Parquet & Iceberg v2 Directly (No Pre-Load Required)
```bash
mkdir -p /tmp/mdm_wal /tmp/mdm_spill
mdm60-server --wal-dir /tmp/mdm_wal --spill-dir /tmp/mdm_spill \
  --socket /tmp/mdm.sock --pidfile /tmp/mdm.pid --threads "$(nproc)" &
sleep 1

# Queries a 122.4 MB public AWS S3 Parquet file via pooled TLS 1.3 + column projection (~342 KB downloaded!)
mdm sql --socket /tmp/mdm.sock \
  "SELECT RegionID, COUNT(*) AS cnt, SUM(AdvEngineID) AS adv
   FROM read_parquet('https://datasets.clickhouse.com/hits_compatible/athena_partitioned/hits_0.parquet')
   GROUP BY RegionID ORDER BY cnt DESC LIMIT 5"

# Export query results directly into an Apache Iceberg v2 table (Snappy or ZSTD) and inspect snapshots
mdm sql --socket /tmp/mdm.sock \
  "EXPORT (SELECT RegionID, COUNT(*) AS cnt FROM read_parquet('https://datasets.clickhouse.com/hits_compatible/athena_partitioned/hits_0.parquet') GROUP BY RegionID)
   TO ICEBERG '/tmp/my_iceberg_lake' COMPRESSION 'SNAPPY'"
mdm sql --socket /tmp/mdm.sock "SHOW ICEBERG SNAPSHOTS '/tmp/my_iceberg_lake'"
```

### 3. High-Speed Local `.mdm50` Compilation & Analytical SQL
```bash
mdm60-compile --parquet hits_0.parquet --out hits.mdm50 \
  --date-cols EventDate --timestamp-cols EventTime,ClientEventTime,LocalEventTime
mdm60-server --mdm hits.mdm50 --table hits \
  --wal-dir /tmp/mdm_wal --spill-dir /tmp/mdm_spill --socket /tmp/mdm.sock --threads "$(nproc)" &
mdm60-client --socket /tmp/mdm.sock --sql "SELECT COUNT(*) FROM hits"
```

---

## Verified Qualification & Benchmark Highlights (`v6.0-m4.5` + `v6.0-m4.2.x` Baseline)

| Suite / Workload | Hardware & Environment | Verified Result | Honest Scope & Notes |
|---|---|---|---|
| **Live AWS S3 Lakehouse vs Official DuckDB `v2.0.1`** (`v6.0-m4.5`) | AWS `c6a.4xlarge` (`us-east-1`, `hits_0..9.parquet` ≈ `1.22 GB`, `10M` rows) | **`5/5` bit-exact, MDM `1.22×–3.40×` faster than DuckDB** (`33.7–131.4 ms` vs `114.8–333.4 ms`); 10-file `1.22 GB` sweep in **`708.1 ms`**, **`863.8 KB` downloaded (`99.93%` wire saved)**, `33.6 MiB` peak RSS | Pooled TLS 1.3 warm queries (`0` TLS handshakes). |
| **Native ARM64 Graviton Lakehouse & Soak** (`v6.0-m4.5`) | AWS `c7g.2xlarge` (`aarch64`, `us-east-1`, `38.1 min` 8-thread soak) | **`61,845` queries, `0` errors**, **`664,962` TLS keep-alive reuses / `8` handshakes (`99.9988%`)**, flat **`42.60 → 42.85 MiB` RSS**, `23 → 23` FDs; 10-file `1.22 GB` S3 sweep in `770.8 ms` (`22.95 MiB` HWM) | Runtime `dlopen` `libssl.so.3:arm64`; zero OpenSSL `DT_NEEDED`. |
| **3-Continent, 60-Store Jepsen WAN Chaos** (`v6.0-m4.5`) | AWS Virginia HQ (`us-east-1`) + Frankfurt 30 stores (`eu-central-1`, `93.3 ms` RTT) + Mumbai 30 stores (`ap-south-1`, `194.8 ms` RTT) | **All 6 chaos classes PASS (`0-ULP` every epoch, `HQ RSS 5.04–5.20 MiB`, `4` FDs):** 10-min Mumbai `iptables DROP` healed in `6.02 s` (`31` conflicts resolved), Frankfurt `iptables DROP` healed in `2.83 s`, `8%` random kernel packet loss on both oceans, `pkill -9` HQ & Regional crash recoveries, `3` chained HQ Iceberg v2 snapshots queried via SQL, live public-Internet MITM `403` defense | Independently verified via zero-shared-header `mdm-conv-verify` (`RC=0`) and MIT `bv-cert-verify` (`RC=0`, 1-byte tamper `RC=40`). |
| **Sanitizers, Differential Fuzzing & Multi-Thread Endurance** (`v6.0-m4.5`) | Local ASan+UBSan+LSan + AWS `c6a.4xlarge` (`16T`) + AWS `c7g.2xlarge` (`8T`) | **`177,831` total sustained queries (`0` errors, `0` crashes, `0` leaks, `0` races)**; **`514/514`** randomized SQL differential queries bit-exact vs DuckDB `v2.0.1` (`487` streaming aggs); **`45/45`** corrupt-file & TCP-RST chaos tests (`0` crashes) | Caught & fixed 2 real SQL `NULL` edge-case bugs before sign-off. |
| **ClickBench 43 Zero-Regression (`v6.0-m4.5` vs `v6.0-m4.2.2`)** | AWS `c6a.4xlarge` (`us-east-1`, `hits_0`) | **`43/43` exact parity**, hot sum **`309.32 ms` vs `312.37 ms` (`0.99×`)** | Q31 & Q32 verified all-tied `c = 1` sort keys. |
| **ClickBench Blind `1B` Randomized Challenger** | AWS `c6a.4xlarge` (`32 GiB`, `0` swap, unmodified upstream harness) | **`CHALLENGER PASS`** (`300/300 ok`, `0` restarts, `0` timeouts, `0 B` swap, `14.74 GiB` VmHWM, `85.6 GB` on disk); `v6.0-m4.2.2` tightened widening to **`3.85×`** (`3.01×` geomean on Dec 11 `1B` random group) | Passes `Challenger` (`<= 10.0×`); above `Production` (`<= 2.0×`). Reference category machine upstream is `c6a.metal`. |
| **ClickBench Official 43 (`100M`)** | AWS `c8g.4xlarge` (ARM64), `c6a.4xlarge`, `c6a.large` (`4G`), `t3a.small` (`2G`) | **`43/43`** across all 4 SKUs; `c8g.4xlarge` ARM64 **`6.78 s` / `2.16 s`** (`10.72 QPS` 10W); `t3a.small` `2G` survives `0` OOM / `0` swap | `Q23` formats `TIMESTAMP` as UTC ISO string. |
| **TPC-H Derived `SF100` (`866M` rows)** | AWS `c8g.4xlarge` & `c6a.4xlarge` (`8G` & `4G`, `0` swap) | **`88/88` (`22/22 × 4`) EXACT** (`0` OOM, `0` swap); ARM64 `8G` **`51.53 s` hot (`C×R = 0.5212`, `8.77×`** vs DuckDB Native) | **TPC Fair Use:** unaudited TPC-H derived run (not an official TPC-H benchmark). DuckDB leads in-RAM `SF10 12T` wall-clock. |
| **Star Schema Benchmark (`SSB` `SF1`, `13Q`)** | Local controlled `8G` zero-swap | **`13/13` EXACT**, **`0.067 s` hot** (`1.15×` faster than DuckDB, `8/13` wins up to `2.44×`), `-16.7%` disk | DuckDB leads single-join Flight 1 (`Q1.2`, `Q1.3`). |

---

## Manual Download & Cryptographic Verification (Ed25519 + SHA-256)

```bash
ARCH=$(uname -m | sed 's/aarch64/arm64/')
REL="https://github.com/byteverity/byteverity-mdm/releases/download/v6.0-m4.5"
curl -fsSLO "$REL/byteverity-mdm-v6.0-m4.5-linux-${ARCH}.tar.gz"
curl -fsSLO "$REL/byteverity-mdm-v6.0-m4.5-linux-${ARCH}.tar.gz.sha256"
curl -fsSLO "$REL/byteverity-mdm-v6.0-m4.5-linux-${ARCH}.tar.gz.sig"
curl -fsSLO "$REL/BYTEVERITY_RELEASE_PUBKEY.pem"

sha256sum -c "byteverity-mdm-v6.0-m4.5-linux-${ARCH}.tar.gz.sha256"
openssl pkeyutl -verify -pubin -inkey BYTEVERITY_RELEASE_PUBKEY.pem \
  -rawin -in "byteverity-mdm-v6.0-m4.5-linux-${ARCH}.tar.gz" \
  -sigfile "byteverity-mdm-v6.0-m4.5-linux-${ARCH}.tar.gz.sig"
```

### Release `v6.0-m4.5` Checksums (SHA-256)
- `byteverity-mdm-v6.0-m4.5-linux-x86_64.tar.gz` (`4.10 MB`): `f3dcd4316911529ed717c9de93c0fc7eab661394fc5f88152c8b0fd022d352ab`
- `byteverity-mdm-v6.0-m4.5-linux-arm64.tar.gz` (`3.62 MB`): `4e7e48a4334e427fc7be5c42d8ee86810851fc2986a960ba7637c45b026a4ea0`
- `install.sh`: `9cfb68f920b652c8006d38168d14067f0553169a5b5a7b0d138bc16908ee13ec`
- `BYTEVERITY_RELEASE_PUBKEY.pem`: `c274ef1051cdc5d064141672b4ef4426682c85453bf68e7ee55aa07c210237a5`

---

## Repository Layout

- `install.sh` — Verified single-line installer (`curl -fsSL ... | bash`) with automatic SHA-256 & Ed25519 signature checks and air-gapped `--from-local` mode.
- `docs/` — Public product site, documentation, Lakehouse/WAN guides, benchmarks, and downloads page served via GitHub Pages (`https://byteverity.github.io/byteverity-mdm/`).
- `benchmarks/clickbench/` — Unmodified ClickBench 43 & Randomized Challenger harness + verified AWS result JSONs.
- `benchmarks/tpch_openhouse/` — TPC-H derived OpenHouse runner & receipts (TPC Fair Use compliant).
- `benchmarks/pivot_tpch_ssb/` — Star Schema Benchmark (13Q) & TPC-H derived evaluation harness.
- `benchmarks/db_benchmarks_ipc/` — Strict OS-process / `AF_UNIX` IPC-only adapter for AGPLv3 isolation.

## Licensing

- **Proprietary Evaluation Binaries (`EVALUATION_LICENSE.txt`):** Governed by the **ByteVerity Software & Evaluation Licence v1.0** ([online](https://byteverity.github.io/byteverity-mdm/license.html)) — identical terms to `v6.0-m4.2.2`, covering `v6.0-m4.2` through `v6.0-m4.5` (`mdm`, `mdm60-server`, `mdm60-client`, `mdm60-compile`, `mdm-hq-iceberg-export`, `mdm-conv-verify`). Free self-service for **Personal Non-Commercial Use** (Schedule A, renewable 90-day periods) and **Public Benchmarking & Non-Production Evaluation** (Schedule C, up to 90 days; zero telemetry; Customer retains full ownership of data & Outputs).
- **Commercial, Enterprise, OEM / Hosted Service & Institutional Use:** Requires a separate ByteVerity-approved signed Order — contact **`mohit@byteverity.com`**.
- **Open-Source Harnesses, Installers, Adapters, SQL Files & Docs (`LICENSE-MIT`):** Separately licensed under the **MIT License** (does not extend to proprietary binaries).
- **Governing Law & Notices:** Laws of India (New Delhi B2B arbitration seat; mandatory consumer forums preserved); legal, licensing, security, and abuse contact: **`mohit@byteverity.com`**.
