# [DRAFT ONLY — SUBMITTED = 0] ByteVerity MDM v6.0 (M4.2) — Pivot TPC-H (22Q) & Star Schema Benchmark (SSB ALL 13Q)

> **Custody Guardrail:** `SUBMITTED = 0` / `PUBLISHED = 0` — Do NOT submit externally without explicit Founder approval.  
> **TPC Fair Use Policy Notice:** TPC-H runs are **TPC-H derived (unaudited benchmark qualifications)**, NOT official TPC audited publications (`QphH` and `$/QphH` are not claimed).

## Summary

Upgraded 100% to **ByteVerity MDM v6.0 (Phase M4.2)** (`linux-x86_64` `x86-64-v3` `ZMM=0` / `EVEX/k-reg=0` + `linux-arm64` `ARMv8.2-A`, Ed25519-signed standalone binaries `mdm60-compile`, `mdm60-server`, `mdm60-client`):

1. **Star Schema Benchmark (SSB) — ALL `13/13` Official Queries (`Q1.1..Q4.3`, `SF1`, `6M` `lineorder`, `8G` zero-swap, `12T`):**
   - **MDM v6.0 M4.2 (`.mdm50`, `90.68 MB`):** **`13/13 EXACT`** row-by-row vs DuckDB 2.0.1, `0.1323 s` cold / **`0.0670 s` hot best-of-3** (**`1.154×` faster hot** than DuckDB 2.0.1 Native `0.0773 s`), **`16.7%` smaller storage** (`90.68 MB` vs `108.80 MB`), `299.61 MiB` cgroup peak (`0 B` swap), `PRAGMA MEMORY_RECONCILE`: `drift = 3.80 MiB` (`within_eps = true`, `untracked_mmap_count = 0`).
   - **MDM wins `8/13` queries** (multi-join Flights 2–4: **`2.44×`** on `Q4.3`, **`2.36×`** on `Q3.2`, **`1.68×`** on `Q3.4`, **`1.66×`** on `Q4.2`, **`1.40×`** on `Q2.2`, **`1.24×`** on `Q2.1`, **`1.09×`** on `Q3.3`, **`1.01×`** on `Q1.1`).
   - **Honest Flight-1 Single-Join Caveat:** DuckDB 2.0.1 Native leads Flight-1 single-dimension-join scans **`Q1.2` (`1.81 ms` vs `2.33 ms`, `0.78×`)** and **`Q1.3` (`1.13 ms` vs `2.40 ms`, `0.47×`)**, as well as `Q3.1` (`7.57 ms` vs `11.26 ms`, `0.67×`), `Q2.3` (`0.91×`), and `Q4.1` (`0.97×`).

2. **TPC-H 22-Query Relational Suite (`22/22 EXACT` Local `SF10` + `88/88 EXACT` AWS `E1 External` `SF100` `8G`/`4G` AMD64 & ARM64):**
   - **AWS `E1 External` Out-of-Core `SF100` (`866M` rows):** **`8.77×` better `Cost × Runtime`** than DuckDB 2.0.1 Native on ARM64 `c8g.4xlarge` `8G` (`0.5212` vs `4.5694`, `51.53 s` vs `152.58 s`), **`2.63×` better `C×R`** on AMD64 `c6a.4xlarge` `8G` (`0.8819` vs `2.3211`, `67.03 s` vs `105.62 s`), **`1.80×` better `C×R`** on ARM64 `4G` (`5.3085` vs `9.5344`, `0` cgroup stalls vs DuckDB's `900,780`), while DuckDB Parquet OOMs (`Q13` at `8G`, `Q10+Q13` at `4G`).
   - **Honest In-RAM `SF10` Crossover (`8G` zero-swap, `12T`):** MDM v6.0 M4.2 verifies **`22/22 EXACT`**, `1.97 GiB` disk (`25.2%` smaller than DuckDB's `2.63 GiB`), `3,648 MiB` cgroup peak (`27.2%` lower than DuckDB's `5,008 MiB`), `within_eps = true`, `empty_agg_ansi_null = PASS`, `0.0 ULP` native DOUBLE column cancellation `PASS`, while **DuckDB 2.0.1 Native leads in-RAM wall-clock (`1.497 s` vs `4.561 s`, `3.05×` faster; MDM wins `Q04` `1.54×`)**.

## SSB `13/13` Per-Query Head-to-Head (`SF1`, `6M` `lineorder`, `8G` Zero-Swap, `12T`)

| Query | Rows | MDM v6.0 M4.2 Hot (ms) | DuckDB 2.0.1 Native Hot (ms) | Speedup (MDM / DuckDB) | Exact Parity |
|---|---:|---:|---:|---:|:---:|
| `Q1.1` | `1` | `2.85` | `2.89` | `1.01×` | EXACT |
| `Q1.2` | `1` | `2.33` | **`1.81`** | `0.78×` *(DuckDB Flight-1 lead)* | EXACT |
| `Q1.3` | `1` | `2.40` | **`1.13`** | `0.47×` *(DuckDB Flight-1 lead)* | EXACT |
| `Q2.1` | `280` | **`6.86`** | `8.50` | **`1.24×`** | EXACT |
| `Q2.2` | `56` | **`4.31`** | `6.01` | **`1.40×`** | EXACT |
| `Q2.3` | `7` | `7.49` | **`6.84`** | `0.91×` | EXACT |
| `Q3.1` | `150` | `11.26` | **`7.57`** | `0.67×` | EXACT |
| `Q3.2` | `600` | **`3.40`** | `8.03` | **`2.36×`** | EXACT |
| `Q3.3` | `24` | **`4.68`** | `5.11` | **`1.09×`** | EXACT |
| `Q3.4` | `2` | **`1.82`** | `3.06` | **`1.68×`** | EXACT |
| `Q4.1` | `35` | `11.88` | **`11.50`** | `0.97×` | EXACT |
| `Q4.2` | `100` | **`5.23`** | `8.71` | **`1.66×`** | EXACT |
| `Q4.3` | `379` | **`2.51`** | `6.13` | **`2.44×`** | EXACT |
| **Sum** | — | **`67.0 ms`** (`0.0670 s`) | `77.3 ms` (`0.0773 s`) | **`1.154×` (`8/13` wins)** | **`13/13 EXACT`** |

## Files
- `generate_ssb_parquet.py` — Deterministic official-schema SSB Parquet generator (`SF1`).
- `ssb_13_queries.sql` — All 13 official SSB star-join queries (`Q1.1..Q4.3`).
- `qualify_ssb_13.py` — MIT qualification harness for `mdm60-compile` / `mdm60-server` / `mdm60-client` vs DuckDB 2.0.1.
- `qualification_receipt_ssb_13q.json` — Live verified `13/13` SSB head-to-head receipt.
- `qualification_receipt_tpch_sf10.json` — Live verified `22/22` TPC-H `SF10` head-to-head receipt.
