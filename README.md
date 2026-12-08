# ByteVerity MDM v6.0

**Bounded-memory, zero-swap analytical SQL engine for Linux `x86_64` (`x86-64-v3`, `ZMM=0`) and `ARM64` (`Graviton4` / `ARMv8.2-A`).**

- **Product Website & Docs:** [https://byteverity.github.io/byteverity-mdm/](https://byteverity.github.io/byteverity-mdm/)
- **SQL Reference:** [https://byteverity.github.io/byteverity-mdm/docs/sql-reference.md](https://byteverity.github.io/byteverity-mdm/docs/sql-reference.md)
- **Benchmarks & AWS Receipts:** [https://byteverity.github.io/byteverity-mdm/benchmarks/](https://byteverity.github.io/byteverity-mdm/benchmarks/)
- **Signed Evaluation Releases (`v6.0-m4.2`):** [GitHub Releases](https://github.com/byteverity/byteverity-mdm/releases/tag/v6.0-m4.2)
- **Full Multi-Engine Benchmarks Hub:** [https://byteverity.github.io/byteverity-benchmarks/](https://byteverity.github.io/byteverity-benchmarks/)

---

## Verified Benchmark Highlights

| Suite | Hardware & Memory Cap | Verified Result | Honest Scope & Caveats |
|---|---|---|---|
| **ClickBench Blind `1B` Randomized Challenger** | AWS `c6a.4xlarge` (`32 GiB`, `0` swap) | **`CHALLENGER PASS`** (`level = "challenger"`, `300/300 ok`, `294/294` validated `0` wrong, `0` restarts, `0` timeouts, penalized time **`6,590.5 s`** vs ClickHouse `7,031.3 s`, widening **`5.13×`**) | Passes `Challenger` (`<= 10.0×`); above `Production` (`<= 2.0×`). |
| **ClickBench Official 43 (`100M`)** | AWS `c6a.4xlarge`, `c8g.4xlarge` (ARM64), `c6a.large` (`4G`), `t3a.small` (`2G`) | **`43/43` semantic (`42/43` literal)** across all 4 SKUs; `c8g.4xlarge` ARM64 **`6.78 s` / `2.16 s`** (`10.72 QPS` 10W); `t3a.small` `2G` survives `0` OOM / `0` swap | `Q23` formats `TIMESTAMP` as UTC ISO string. |
| **TPC-H Derived `SF100` (`866M` rows)** | AWS `c8g.4xlarge` & `c6a.4xlarge` (`8G` & `4G`, `0` swap) | **`88/88` (`22/22 × 4`) EXACT** (`0` OOM, `0` swap); ARM64 `8G` **`51.53 s` hot (`C×R = 0.5212`, `8.77×`** vs DuckDB Native) | **TPC Fair Use:** unaudited TPC-H derived run (not an official TPC-H benchmark). DuckDB leads in-RAM `SF10 12T` wall-clock. |
| **Star Schema Benchmark (`SSB` `SF1`, `13Q`)** | Local controlled `8G` zero-swap | **`13/13` EXACT**, **`0.067 s` hot** (`1.15×` faster than DuckDB, `8/13` wins up to `2.44×`), `-16.7%` disk | DuckDB leads single-join Flight 1 (`Q1.2`, `Q1.3`). |

---

## Download & Cryptographic Verification (Ed25519 + SHA-256)

```bash
REL="https://github.com/byteverity/byteverity-mdm/releases/download/v6.0-m4.2"
curl -fsSLO "$REL/byteverity-mdm-v6.0-linux-x86_64.tar.gz"
curl -fsSLO "$REL/byteverity-mdm-v6.0-linux-x86_64.tar.gz.sha256"
curl -fsSLO "$REL/byteverity-mdm-v6.0-linux-x86_64.tar.gz.sig"
curl -fsSLO "$REL/BYTEVERITY_RELEASE_PUBKEY.pem"

sha256sum -c byteverity-mdm-v6.0-linux-x86_64.tar.gz.sha256
openssl pkeyutl -verify -pubin -inkey BYTEVERITY_RELEASE_PUBKEY.pem \
  -rawin -in byteverity-mdm-v6.0-linux-x86_64.tar.gz \
  -sigfile byteverity-mdm-v6.0-linux-x86_64.tar.gz.sig
```

## Repository Layout

- `docs/` — Public product site, SQL documentation, benchmarks, and downloads page served via GitHub Pages.
- `benchmarks/clickbench/` — Unmodified ClickBench 43 & Randomized Challenger harness + verified AWS result JSONs.
- `benchmarks/tpch_openhouse/` — TPC-H derived OpenHouse runner & receipts (TPC Fair Use compliant).
- `benchmarks/pivot_tpch_ssb/` — Star Schema Benchmark (13Q) & TPC-H derived evaluation harness.
- `benchmarks/db_benchmarks_ipc/` — Strict OS-process / `AF_UNIX` IPC-only adapter for AGPLv3 isolation.

## Licensing

- **Proprietary Evaluation Binaries (`EVALUATION_LICENSE.txt`):** Governed by the **ByteVerity Software & Evaluation Licence v1.0** ([online](https://byteverity.github.io/byteverity-mdm/license.html)). Free self-service for **Personal Non-Commercial Use** (Schedule A, renewable 90-day periods) and **Public Benchmarking & Non-Production Evaluation** (Schedule C, up to 90 days; zero telemetry; Customer retains full ownership of data & Outputs).
- **Commercial, Enterprise, OEM / Hosted Service & Institutional Use:** Requires a separate ByteVerity-approved signed Order — contact **`mohit@byteverity.com`**.
- **Open-Source Harnesses, Adapters, SQL Files & Docs (`LICENSE-MIT`):** Separately licensed under the **MIT License** (does not extend to proprietary binaries).
- **Governing Law & Notices:** Laws of India (New Delhi B2B arbitration seat; mandatory consumer forums preserved); legal, licensing, security, and abuse contact: **`mohit@byteverity.com`**.
