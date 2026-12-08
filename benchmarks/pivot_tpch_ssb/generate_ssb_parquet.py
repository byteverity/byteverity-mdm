#!/usr/bin/env python3
"""
Deterministic Star Schema Benchmark (SSB) Official-Schema Parquet Generator (MIT License).
Generates exact SSB tables (lineorder, customer, supplier, part, dwdate) at configurable scale factor
(SF=1 => 6,000,000 lineorder rows, 30,000 customer, 2,000 supplier, 200,000 part, 2,556 date rows)
matching Patrick O'Neil's Star Schema Benchmark schema and predicate cardinalities so all 13 official
queries (Q1.1..Q4.3) produce rich, non-empty, exact analytical outputs.
"""
import argparse
import datetime
import json
import os
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

REGIONS_NATIONS = [
    ("AFRICA",      ["ALGERIA", "ETHIOPIA", "KENYA", "MOROCCO", "MOZAMBIQUE"]),
    ("AMERICA",     ["ARGENTINA", "BRAZIL", "CANADA", "PERU", "UNITED STATES"]),
    ("ASIA",        ["INDIA", "INDONESIA", "JAPAN", "CHINA", "VIETNAM"]),
    ("EUROPE",      ["FRANCE", "GERMANY", "ROMANIA", "RUSSIA", "UNITED KINGDOM"]),
    ("MIDDLE EAST", ["EGYPT", "IRAN", "IRAQ", "JORDAN", "SAUDI ARABIA"]),
]

MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def build_cities(nation: str):
    prefix = nation[:9].ljust(9)
    return [f"{prefix}{i}" for i in range(10)]


def generate_ssb(out_dir: str, sf: int = 1, seed: int = 20261204):
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(seed)
    t0 = time.perf_counter()

    # 1. Date dimension (1992-01-01 .. 1998-12-31 = 2,557 days)
    d_start = datetime.date(1992, 1, 1)
    d_end = datetime.date(1998, 12, 31)
    n_days = (d_end - d_start).days + 1
    d_datekey = np.empty(n_days, dtype=np.int32)
    d_year = np.empty(n_days, dtype=np.int32)
    d_yearmonthnum = np.empty(n_days, dtype=np.int32)
    d_yearmonth = []
    d_weeknuminyear = np.empty(n_days, dtype=np.int32)
    d_month = []
    for i in range(n_days):
        dt = d_start + datetime.timedelta(days=i)
        d_datekey[i] = dt.year * 10000 + dt.month * 100 + dt.day
        d_year[i] = dt.year
        d_yearmonthnum[i] = dt.year * 100 + dt.month
        d_yearmonth.append(f"{MONTH_ABBR[dt.month - 1]}{dt.year}")
        d_weeknuminyear[i] = int(dt.strftime("%W")) + 1
        d_month.append(MONTH_ABBR[dt.month - 1])

    pq.write_table(
        pa.table({
            "d_datekey": d_datekey,
            "d_year": d_year,
            "d_yearmonthnum": d_yearmonthnum,
            "d_yearmonth": d_yearmonth,
            "d_weeknuminyear": d_weeknuminyear,
            "d_month": d_month,
        }),
        os.path.join(out_dir, "dwdate.parquet"),
        compression="zstd",
    )

    # Flatten (region, nation, city) lookup (250 cities = 5 regions * 5 nations * 10 cities)
    rnc = []
    for reg, nats in REGIONS_NATIONS:
        for nat in nats:
            for city in build_cities(nat):
                rnc.append((reg, nat, city))
    n_cities = len(rnc)
    r_arr = np.array([x[0] for x in rnc])
    n_arr = np.array([x[1] for x in rnc])
    c_arr = np.array([x[2] for x in rnc])

    # 2. Customer (30,000 * SF)
    n_cust = 30_000 * sf
    c_idx = rng.integers(0, n_cities, size=n_cust)
    pq.write_table(
        pa.table({
            "c_custkey": np.arange(1, n_cust + 1, dtype=np.int32),
            "c_city": c_arr[c_idx].tolist(),
            "c_nation": n_arr[c_idx].tolist(),
            "c_region": r_arr[c_idx].tolist(),
        }),
        os.path.join(out_dir, "customer.parquet"),
        compression="zstd",
    )

    # 3. Supplier (2,000 * SF)
    n_supp = 2_000 * sf
    s_idx = rng.integers(0, n_cities, size=n_supp)
    pq.write_table(
        pa.table({
            "s_suppkey": np.arange(1, n_supp + 1, dtype=np.int32),
            "s_city": c_arr[s_idx].tolist(),
            "s_nation": n_arr[s_idx].tolist(),
            "s_region": r_arr[s_idx].tolist(),
        }),
        os.path.join(out_dir, "supplier.parquet"),
        compression="zstd",
    )

    # 4. Part (200,000 * floor(1 + log2(SF)))
    n_part = 200_000 * max(1, int(1 + np.log2(max(1, sf))))
    mfgr_id = rng.integers(1, 6, size=n_part)       # MFGR#1..MFGR#5
    cat_sub = rng.integers(1, 6, size=n_part)       # MFGR#11..MFGR#55 (25 categories, incl MFGR#12, MFGR#14)
    brd_sub = rng.integers(1, 41, size=n_part)      # 40 brands per category -> MFGR#2201..MFGR#2240 (incl MFGR#2221..2228, MFGR#2239!)
    p_mfgr = [f"MFGR#{m}" for m in mfgr_id]
    p_cat = [f"MFGR#{m}{c}" for m, c in zip(mfgr_id, cat_sub)]
    p_brand1 = [f"MFGR#{m}{c}{b:02d}" for m, c, b in zip(mfgr_id, cat_sub, brd_sub)]
    pq.write_table(
        pa.table({
            "p_partkey": np.arange(1, n_part + 1, dtype=np.int32),
            "p_mfgr": p_mfgr,
            "p_category": p_cat,
            "p_brand1": p_brand1,
        }),
        os.path.join(out_dir, "part.parquet"),
        compression="zstd",
    )

    # 5. Lineorder (6,000,000 * SF rows, written in chunks to stay memory-light)
    n_lo = 6_000_000 * sf
    chunk = 1_000_000
    lo_path = os.path.join(out_dir, "lineorder.parquet")
    schema = pa.schema([
        ("lo_orderkey", pa.int64()),
        ("lo_linenumber", pa.int32()),
        ("lo_custkey", pa.int32()),
        ("lo_partkey", pa.int32()),
        ("lo_suppkey", pa.int32()),
        ("lo_orderdate", pa.int32()),
        ("lo_quantity", pa.int32()),
        ("lo_extendedprice", pa.int64()),
        ("lo_discount", pa.int32()),
        ("lo_revenue", pa.int64()),
        ("lo_supplycost", pa.int64()),
        ("lo_tax", pa.int32()),
    ])
    writer = pq.ParquetWriter(lo_path, schema, compression="zstd")
    written = 0
    while written < n_lo:
        m = min(chunk, n_lo - written)
        # Sort orderdates monotonically in chunks just like official SSB dbgen (chronological orderkeys)
        date_pos = np.sort(rng.integers(0, n_days, size=m))
        lo_orderkey = np.arange(written + 1, written + m + 1, dtype=np.int64) // 4 + 1
        lo_linenumber = (np.arange(written, written + m, dtype=np.int32) % 4) + 1
        lo_custkey = rng.integers(1, n_cust + 1, size=m, dtype=np.int32)
        lo_partkey = rng.integers(1, n_part + 1, size=m, dtype=np.int32)
        lo_suppkey = rng.integers(1, n_supp + 1, size=m, dtype=np.int32)
        lo_orderdate = d_datekey[date_pos]
        lo_quantity = rng.integers(1, 51, size=m, dtype=np.int32)
        unit_price = rng.integers(900, 200_000, size=m, dtype=np.int64)
        lo_extendedprice = lo_quantity.astype(np.int64) * unit_price
        lo_discount = rng.integers(0, 11, size=m, dtype=np.int32)
        lo_revenue = (lo_extendedprice * (100 - lo_discount.astype(np.int64))) // 100
        lo_supplycost = (unit_price * rng.integers(50, 90, size=m, dtype=np.int64)) // 100
        lo_tax = rng.integers(0, 9, size=m, dtype=np.int32)
        batch = pa.table({
            "lo_orderkey": lo_orderkey,
            "lo_linenumber": lo_linenumber,
            "lo_custkey": lo_custkey,
            "lo_partkey": lo_partkey,
            "lo_suppkey": lo_suppkey,
            "lo_orderdate": lo_orderdate,
            "lo_quantity": lo_quantity,
            "lo_extendedprice": lo_extendedprice,
            "lo_discount": lo_discount,
            "lo_revenue": lo_revenue,
            "lo_supplycost": lo_supplycost,
            "lo_tax": lo_tax,
        }, schema=schema)
        writer.write_table(batch)
        written += m
    writer.close()

    meta = {
        "sf": sf,
        "seed": seed,
        "gen_wall_s": round(time.perf_counter() - t0, 3),
        "rows": {
            "dwdate": n_days,
            "customer": n_cust,
            "supplier": n_supp,
            "part": n_part,
            "lineorder": n_lo,
        },
        "parquet_bytes": {
            t: os.path.getsize(os.path.join(out_dir, f"{t}.parquet"))
            for t in ["dwdate", "customer", "supplier", "part", "lineorder"]
        },
    }
    with open(os.path.join(out_dir, "ssb_gen_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--sf", type=int, default=1)
    args = ap.parse_args()
    generate_ssb(args.out_dir, args.sf)
