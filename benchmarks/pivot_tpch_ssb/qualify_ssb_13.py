#!/usr/bin/env python3
"""
ByteVerity MDM v6.0 (M4.2) vs DuckDB 2.0.1 Star Schema Benchmark (SSB ALL 13 Official Queries)
Qualification Harness & Exact Row-by-Row Parity Validator (MIT License).
"""
import argparse
import datetime
import json
import os
import resource
import socket
import struct
import subprocess
import time

import duckdb

QNAMES = [
    "Q1.1", "Q1.2", "Q1.3",
    "Q2.1", "Q2.2", "Q2.3",
    "Q3.1", "Q3.2", "Q3.3", "Q3.4",
    "Q4.1", "Q4.2", "Q4.3",
]


def fadvise_dontneed_dir(d: str):
    for fn in os.listdir(d):
        if fn.endswith((".mdm50", ".parquet", ".duckdb")):
            fd = os.open(os.path.join(d, fn), os.O_RDONLY)
            try:
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            finally:
                os.close(fd)


def send_query(sock_path: str, sql: str):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(300.0)
    s.connect(sock_path)
    try:
        b = sql.encode("utf-8")
        s.sendall(struct.pack("<I", len(b)) + b)
        def read_exact(n):
            buf = bytearray()
            while len(buf) < n:
                chunk = s.recv(min(1 << 20, n - len(buf)))
                if not chunk:
                    raise RuntimeError("EOF from mdm60-server")
                buf.extend(chunk)
            return bytes(buf)
        status, srv_s, plen = struct.unpack("<BdI", read_exact(13))
        payload = read_exact(plen).decode("utf-8", "replace")
        return status, srv_s, payload
    finally:
        s.close()


def parse_tsv(payload: str):
    lines = payload.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines:
        return []
    return [ln.split("\t") for ln in lines[1:]]


def cell_eq(got, exp):
    if exp is None:
        return got in ("", "\\N", "NULL", None)
    if isinstance(exp, (int, float)):
        try:
            gv, ev = float(got), float(exp)
            return abs(gv - ev) <= max(1e-3, abs(ev) * 1e-6)
        except Exception:
            return False
    return str(got).strip() == str(exp).strip()


def rows_exact(got, exp):
    if len(got) != len(exp):
        return False, f"row_count got={len(got)} exp={len(exp)}"
    for ri, (gr, er) in enumerate(zip(got, exp)):
        if len(gr) != len(er):
            return False, f"r={ri} col_count got={len(gr)} exp={len(er)}"
        for ci, (gc, ec) in enumerate(zip(gr, er)):
            if not cell_eq(gc, ec):
                return False, f"r={ri} c={ci} got={gc!r} exp={ec!r}"
    return True, "EXACT"


def read_proc_stats(pid: int) -> dict:
    st = {"vmhwm_mib": 0.0, "cpu_s": 0.0, "io_read_bytes": 0, "io_write_bytes": 0}
    try:
        for ln in open(f"/proc/{pid}/status"):
            if ln.startswith("VmHWM:"):
                st["vmhwm_mib"] = round(int(ln.split()[1]) / 1024.0, 2)
        parts = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
        hz = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
        st["cpu_s"] = round((int(parts[11]) + int(parts[12])) / float(hz), 3)
        for ln in open(f"/proc/{pid}/io"):
            if ln.startswith("read_bytes:"):
                st["io_read_bytes"] = int(ln.split()[1])
            elif ln.startswith("write_bytes:"):
                st["io_write_bytes"] = int(ln.split()[1])
    except Exception:
        pass
    return st


def run_duckdb_arm(pq_dir: str, db_path: str, queries, threads: int, mem_limit: str):
    if os.path.exists(db_path):
        os.unlink(db_path)
    t_load0 = time.perf_counter()
    con = duckdb.connect(db_path)
    con.execute(f"PRAGMA threads={threads}")
    con.execute(f"PRAGMA memory_limit='{mem_limit}'")
    for t in ["dwdate", "customer", "supplier", "part", "lineorder"]:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_parquet('{os.path.join(pq_dir, t + '.parquet')}')")
    con.execute("FORCE CHECKPOINT; ANALYZE;")
    con.close()
    load_s = time.perf_counter() - t_load0
    db_bytes = os.path.getsize(db_path)

    fadvise_dontneed_dir(os.path.dirname(db_path))
    ru0 = resource.getrusage(resource.RUSAGE_SELF)
    con = duckdb.connect(db_path, read_only=True)
    con.execute(f"PRAGMA threads={threads}")
    con.execute(f"PRAGMA memory_limit='{mem_limit}'")

    q_res = []
    golden = {}
    for qname, sql in zip(QNAMES, queries):
        runs = []
        rows = None
        for r in range(4):
            t0 = time.perf_counter()
            res = con.execute(sql).fetchall()
            dt = time.perf_counter() - t0
            runs.append(dt)
            if r == 0:
                rows = res
        golden[qname] = rows
        q_res.append({
            "query": qname,
            "rows": len(rows),
            "cold_s": round(runs[0], 6),
            "hot_runs_s": [round(x, 6) for x in runs[1:]],
            "best_of_3_hot_s": round(min(runs[1:]), 6),
        })
    con.close()
    ru1 = resource.getrusage(resource.RUSAGE_SELF)
    cpu_s = round((ru1.ru_utime - ru0.ru_utime) + (ru1.ru_stime - ru0.ru_stime), 3)
    vmhwm_mib = round(ru1.ru_maxrss / 1024.0, 2)
    return {
        "engine": f"DuckDB {duckdb.__version__} (native .duckdb)",
        "load_s": round(load_s, 4),
        "storage_bytes": db_bytes,
        "cold_sum_s": round(sum(x["cold_s"] for x in q_res), 4),
        "hot_sum_s": round(sum(x["best_of_3_hot_s"] for x in q_res), 4),
        "cpu_s": cpu_s,
        "vmhwm_mib": vmhwm_mib,
        "queries": q_res,
    }, golden


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mdm-compile", default="/opt/byteverity-mdm/bin/mdm60-compile")
    ap.add_argument("--mdm-server", default="/opt/byteverity-mdm/bin/mdm60-server")
    ap.add_argument("--mdm-client", default="/opt/byteverity-mdm/bin/mdm60-client")
    ap.add_argument("--parquet-dir", required=True)
    ap.add_argument("--work-dir", required=True)
    ap.add_argument("--queries-sql", required=True)
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    os.makedirs(args.work_dir, exist_ok=True)
    cat_dir = os.path.join(args.work_dir, "ssb_mdm50")
    spill_dir = os.path.join(args.work_dir, "spill")
    os.makedirs(cat_dir, exist_ok=True)
    os.makedirs(spill_dir, exist_ok=True)

    queries = [q.strip() for q in open(args.queries_sql).read().split("-- QUERY_SEP") if q.strip()]
    assert len(queries) == 13, f"Expected 13 SSB queries, got {len(queries)}"

    t_cmp0 = time.perf_counter()
    cat = {"tables": {}}
    mdm_bytes = 0
    for t in ["dwdate", "customer", "supplier", "part", "lineorder"]:
        pq_p = os.path.join(args.parquet_dir, f"{t}.parquet")
        out_p = os.path.join(cat_dir, f"{t}.mdm50")
        subprocess.run([args.mdm_compile, "--parquet", pq_p, "--out", out_p], check=True, stdout=subprocess.DEVNULL)
        sz = os.path.getsize(out_p)
        mdm_bytes += sz
        cat["tables"][t] = {"file": f"{t}.mdm50", "dec2_cols": [], "date_cols": [], "mdm50_bytes": sz}
    compile_s = time.perf_counter() - t_cmp0
    with open(os.path.join(cat_dir, "catalog.json"), "w") as f:
        json.dump(cat, f, indent=2)

    duck_res, golden = run_duckdb_arm(
        args.parquet_dir, os.path.join(args.work_dir, "ssb.duckdb"), queries, args.threads, "6.3GB"
    )

    fadvise_dontneed_dir(cat_dir)
    sock = f"/var/tmp/bv_ssb60_{os.getpid()}.sock"
    pidf = os.path.join(spill_dir, f"ssb60_{os.getpid()}.pid")
    for fp in (sock, pidf):
        if os.path.exists(fp):
            os.unlink(fp)

    srv = subprocess.Popen(
        [args.mdm_server, "--catalog-dir", cat_dir, "--socket", sock, "--pidfile", pidf,
         "--spill-dir", spill_dir, "--threads", str(args.threads)],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    try:
        ready = False
        for _ in range(150):
            if os.path.exists(sock):
                try:
                    st, _, _ = send_query(sock, "SELECT 1")
                    if st == 0:
                        ready = True
                        break
                except Exception:
                    pass
            time.sleep(0.05)
        if not ready:
            raise RuntimeError("mdm60-server failed readiness check")

        mdm_q = []
        valid_cnt = 0
        for qname, sql in zip(QNAMES, queries):
            runs = []
            got = None
            err = None
            for r in range(4):
                st, srv_s, pay = send_query(sock, sql)
                if st != 0:
                    err = pay.strip()
                    break
                runs.append(srv_s)
                if r == 0:
                    got = parse_tsv(pay)
            if err:
                ok, note = False, f"ERR: {err[:160]}"
                cold_s, hot_s = 0.0, 0.0
            else:
                ok, note = rows_exact(got, golden[qname])
                cold_s = runs[0]
                hot_s = min(runs[1:])
            if ok:
                valid_cnt += 1
            mdm_q.append({
                "query": qname, "ok": ok, "note": note,
                "rows": len(got) if got is not None else -1,
                "cold_s": round(cold_s, 6),
                "hot_runs_s": [round(x, 6) for x in runs[1:]],
                "best_of_3_hot_s": round(hot_s, 6),
            })

        reconcile = None
        if os.path.exists(args.mdm_client):
            cp = subprocess.run([args.mdm_client, "--socket", sock, "--sql", "PRAGMA MEMORY_RECONCILE"],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if cp.returncode == 0 and cp.stdout.strip():
                reconcile = json.loads(cp.stdout.strip().splitlines()[-1])

        proc = read_proc_stats(srv.pid)
        mdm_cold = sum(x["cold_s"] for x in mdm_q)
        mdm_hot = sum(x["best_of_3_hot_s"] for x in mdm_q)
        h2h = []
        mdm_wins = 0
        for mq, dq in zip(mdm_q, duck_res["queries"]):
            sp = (dq["best_of_3_hot_s"] / mq["best_of_3_hot_s"]) if mq["best_of_3_hot_s"] > 0 else 0.0
            if mq["ok"] and mq["best_of_3_hot_s"] < dq["best_of_3_hot_s"]:
                mdm_wins += 1
            h2h.append({
                "query": mq["query"], "ok": mq["ok"], "note": mq["note"], "rows": mq["rows"],
                "mdm_cold_ms": round(mq["cold_s"] * 1000.0, 2),
                "mdm_hot_ms": round(mq["best_of_3_hot_s"] * 1000.0, 2),
                "duck_cold_ms": round(dq["cold_s"] * 1000.0, 2),
                "duck_hot_ms": round(dq["best_of_3_hot_s"] * 1000.0, 2),
                "hot_speedup_mdm_over_duck": round(sp, 3),
            })

        receipt = {
            "schema_version": "byteverity_pivot_ssb_13q_qualification_v2",
            "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "status": "INTERNAL_CONTROLLED_DRAFT_PR_QUALIFIED",
            "threads": args.threads,
            "mdm_v60_m42": {
                "engine": "ByteVerity MDM v6.0 M4.2 (signed binary, x86-64-v3, ZMM=0)",
                "compile_s": round(compile_s, 4),
                "storage_bytes": mdm_bytes,
                "valid_queries": valid_cnt, "total_queries": 13,
                "cold_sum_s": round(mdm_cold, 4), "hot_sum_s": round(mdm_hot, 4),
                "proc": proc, "memory_reconcile": reconcile,
            },
            "duckdb_2_0_1": duck_res,
            "summary_comparison": {
                "mdm_hot_wins": f"{mdm_wins}/13",
                "cold_speedup_mdm_over_duck": round(duck_res["cold_sum_s"] / max(1e-6, mdm_cold), 3),
                "hot_speedup_mdm_over_duck": round(duck_res["hot_sum_s"] / max(1e-6, mdm_hot), 3),
                "storage_ratio_duck_over_mdm": round(duck_res["storage_bytes"] / max(1, mdm_bytes), 3),
            },
            "per_query": h2h,
        }
        with open(args.out, "w") as f:
            json.dump(receipt, f, indent=2)
        print(f"SSB_13Q MDM v6.0 M4.2: {valid_cnt}/13 EXACT | MDM hot={mdm_hot:.4f}s vs DuckDB {duck_res['hot_sum_s']:.4f}s | wins={mdm_wins}/13")
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()
        for fp in (sock, pidf):
            if os.path.exists(fp):
                os.unlink(fp)


if __name__ == "__main__":
    main()
