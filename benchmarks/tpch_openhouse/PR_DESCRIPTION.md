# [DRAFT ONLY — SUBMITTED = 0] Add ByteVerity MDM v6.0 (M4.2) (`SF100 8G/4G` AWS AMD64 & ARM64 + `SF10` Local)

> **Release Campaign Guardrail:** `SUBMITTED = 0` / `PUBLISHED = 0` — Do NOT push or submit externally without explicit Founder approval.  
> **TPC Fair Use Policy Notice:** All results below are **TPC-H derived (TPC-H OpenHouse unaudited benchmark qualifications)**, NOT audited official TPC-H benchmark publications. Official TPC trademarks (`QphH`, `$/QphH`) are not claimed.

## Summary
Adds **ByteVerity MDM v6.0 (Phase M4.2)** (`linux-x86_64` `x86-64-v3` `ZMM=0` / `EVEX/k-reg=0` + `linux-arm64` `ARMv8.2-A`, stripped & Ed25519-signed standalone binaries `mdm60-server`, `mdm60-client`, `mdm60-compile`) to `ClickHouse/tpc-h-openhouse` with full `22/22` TPC-H execution under default settings (`tuned = no`, zero query rewrites, zero result cache, 1 cold + best-of-3 hot timing).

### Verified Release Artifacts
- `byteverity-mdm-v6.0-linux-x86_64.tar.gz` (`sha256 = 919c94e92320c114051ba4dda598d10b09167ff702c579181e6a3696dd07d684`, `+ .sig`, `+ .sha256`)
- `byteverity-mdm-v6.0-linux-arm64.tar.gz` (`sha256 = 39f1482937e3c3b9ab425af6186779e809063df96034419a306ce30f97653178`, `+ .sig`, `+ .sha256`)
- `BYTEVERITY_RELEASE_PUBKEY.pem` (`sha256 = c274ef1051cdc5d064141672b4ef4426682c85453bf68e7ee55aa07c210237a5`)

---

## AWS `E1 External` `SF100` (`866M` Rows) — `88 / 88` (`100%`) Exact on AMD64 & ARM64 (`8G` & `4G` Zero-Swap)

Pricing uses AWS `us-east-1` On-Demand combined VM + provisioned `gp3` EBS hourly rates (`c6a.4xlarge = $0.7490/hr` [`$0.6120` compute + `$0.1370` EBS]; `c8g.4xlarge = $0.7066/hr` [`$0.6381` compute + `$0.0685` EBS]). `Cost × Runtime = (hot_s / 3600) × $/hr × hot_s` (`USD·s`, lower is better).

| Machine / Tier (`E1 External`) | Engine | Valid | Cold / Hot Best-of-3 | `$/Suite` | **Combined `C×R` (`USD·s`)** | Compute `C×R` | Peak `VmHWM` | Cgroup `max` Stalls | `PRAGMA MEMORY_RECONCILE` |
|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| `c8g.4xlarge` (`arm64`) `8G` | **MDM v6.0 M4.2** (`.mdm50`, `20.22 GiB`) | **`22/22`** | `73.61 s` / **`51.53 s`** | **`$0.01011`** | **`0.5212`** (`8.77×` better) | **`0.4706`** | **`2,345 MiB`** | `47,942` | `within_eps=true` (`8.63 MiB`) |
| `c8g.4xlarge` (`arm64`) `8G` | DuckDB 2.0.1 Native (`.duckdb`) | `22/22` | `181.77 s` / `152.58 s` | `$0.02995` | `4.5694` | `4.1264` | `6,883 MiB` | `304,735` | — |
| `c8g.4xlarge` (`arm64`) `8G` | DuckDB 2.0.1 Parquet | `21/22` (`Q13` OOM) | `150.12 s` / `101.57 s` | `$0.01994` | `2.0248`* (21Q) | `1.8285` | `6,450 MiB` | `93,719` | — |
| `c6a.4xlarge` (`x86_64`) `8G` | **MDM v6.0 M4.2** (`.mdm50`, `20.22 GiB`) | **`22/22`** | `99.45 s` / **`67.03 s`** | **`$0.01316`** | **`0.8819`** (`2.63×` better) | **`0.7638`** | **`2,341 MiB`** | `44,999` | `within_eps=true` (`8.46 MiB`) |
| `c6a.4xlarge` (`x86_64`) `8G` | DuckDB 2.0.1 Native (`.duckdb`) | `22/22` | `125.60 s` / `105.62 s` | `$0.02198` | `2.3211` | `1.8966` | `6,881 MiB` | `303,231` | — |
| `c6a.4xlarge` (`x86_64`) `8G` | DuckDB 2.0.1 Parquet | `21/22` (`Q13` OOM) | `100.15 s` / `86.78 s` | `$0.01806` | `1.5669`* (21Q) | `1.2803` | `6,427 MiB` | `85,331` | — |
| `c8g.4xlarge` (`arm64`) `4G` | **MDM v6.0 M4.2** (`.mdm50`, `20.22 GiB`) | **`22/22`** | `167.09 s` / **`164.46 s`** | **`$0.03228`** | **`5.3085`** (`1.80×` better) | **`4.7940`** | **`1,995 MiB`** | **`0`** | `within_eps=true` (`7.39 MiB`) |
| `c8g.4xlarge` (`arm64`) `4G` | DuckDB 2.0.1 Native (`.duckdb`) | `22/22` | `243.08 s` / `220.40 s` | `$0.04326` | `9.5344` | `8.6101` | `3,722 MiB` | `900,780` | — |
| `c8g.4xlarge` (`arm64`) `4G` | DuckDB 2.0.1 Parquet | `20/22` (`Q10,Q13` OOM) | `210.32 s` / `209.71 s` | `$0.04116` | `8.6317`* (20Q) | `7.7949` | `3,199 MiB` | `308,512` | — |
| `c6a.4xlarge` (`x86_64`) `4G` | **MDM v6.0 M4.2** (`.mdm50`, `20.22 GiB`) | **`22/22`** | `171.38 s` / `167.21 s` | `$0.03282` | `5.4879` | `4.7532` | **`1,966 MiB`** | **`0`** | `within_eps=true` (`7.41 MiB`) |
| `c6a.4xlarge` (`x86_64`) `4G` | DuckDB 2.0.1 Native (`.duckdb`) | `22/22` | `162.05 s` / **`148.19 s`** | **`$0.03083`** | **`4.5688`** | **`3.7331`** | `3,747 MiB` | `928,170` | — |
| `c6a.4xlarge` (`x86_64`) `4G` | DuckDB 2.0.1 Parquet | `20/22` (`Q10,Q13` OOM) | `138.51 s` / `143.22 s` | `$0.02980` | `4.2673`* (20Q) | `3.4868` | `3,173 MiB` | `306,761` | — |

*Honest `4G` AMD64 & In-RAM `SF10` Disclosures:*
- On **`c6a.4xlarge` `4G`**, DuckDB Native edges MDM v6.0 M4.2 in wall-clock (`148.19 s` vs `167.21 s`, `C×R 4.5688` vs `5.4879`), whereas MDM v6.0 M4.2 holds **`0` cgroup stalls** vs DuckDB's `928,170` stalls and **`1,966 MiB`** vs `3,747 MiB` `VmHWM` (`0 B` swap), and DuckDB Parquet OOMs `Q10` & `Q13`.
- On **memory-resident local `SF10` (`8G` zero-swap, `12T`)**, MDM v6.0 M4.2 verifies **`22/22 EXACT`** (`6.828 s` cold / `4.561 s` hot, `1.97 GiB` disk, `3,648 MiB` cgroup peak, `within_eps = true`, `empty_agg_ansi_null = PASS`, `0.0 ULP` native DOUBLE column cancellation `PASS`), while **DuckDB 2.0.1 Native leads in-RAM wall-clock (`1.497 s` hot, `3.05×` faster)** at `2.63 GiB` disk and `5,008 MiB` cgroup peak (`MDM` leads `Q04` `1.54×`).

## Files Included
- `byteverity-mdm/setup.sh` — Compiles standard TPC-H Parquet tables via signed `mdm60-compile`.
- `byteverity-mdm/run.py` — Runs all 22 queries (1 cold + best-of-3 hot), validates row-by-row exactness, verifies `PRAGMA MEMORY_RECONCILE`, and computes AWS US-East `Cost × Runtime`.
- `byteverity-mdm/results_aws_sf100_e1_external.json` — Verified AWS `E1 External` `SF100` `88/88` AMD64 & ARM64 receipt.
- `byteverity-mdm/results_sf10_8g_local.json` — Fresh controlled local `SF10` `22/22` head-to-head receipt vs DuckDB 2.0.1.
- `DIALECT_AND_SEMANTIC_ADJUDICATION.md` — Complete SQL dialect, semantic, and numerical adjudication.
