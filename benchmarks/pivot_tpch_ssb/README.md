# ByteVerity MDM v6.0 (M4.2) — Pivot TPC-H (22Q) & Star Schema Benchmark (SSB 13Q)

> **TPC Fair Use Policy Notice:** TPC-H runs are **TPC-H derived (unaudited benchmark qualifications)**, NOT audited official TPC publications. Official TPC trademarks (`QphH`, `$/QphH`) are not claimed.

## Verified Dual-Arch Signed Release Artifacts
- `byteverity-mdm-v6.0-linux-x86_64.tar.gz` (`sha256 = 919c94e92320c114051ba4dda598d10b09167ff702c579181e6a3696dd07d684`, `x86-64-v3`, `ZMM=0`, `EVEX/k-reg=0`)
- `byteverity-mdm-v6.0-linux-arm64.tar.gz` (`sha256 = 39f1482937e3c3b9ab425af6186779e809063df96034419a306ce30f97653178`, `ARMv8.2-A`)
- Ed25519 Root: `BYTEVERITY_RELEASE_PUBKEY.pem` (`sha256 = c274ef1051cdc5d064141672b4ef4426682c85453bf68e7ee55aa07c210237a5`)

## Quick Reproduction (SSB 13/13)
```bash
python3 generate_ssb_parquet.py --out-dir ./ssb_sf1_parquet
python3 qualify_ssb_13.py \
  --mdm-compile /opt/byteverity-mdm/bin/mdm60-compile \
  --mdm-server /opt/byteverity-mdm/bin/mdm60-server \
  --mdm-client /opt/byteverity-mdm/bin/mdm60-client \
  --parquet-dir ./ssb_sf1_parquet \
  --work-dir ./ssb_work \
  --queries-sql ./ssb_13_queries.sql \
  --threads 12 \
  --out ./ssb_receipt.json
```

See [`PR_DESCRIPTION.md`](PR_DESCRIPTION.md) for full `13/13` SSB, `22/22` local `SF10`, and `88/88` AWS `E1 External` `SF100` tables plus honest Flight-1 and in-RAM crossover disclosures.
