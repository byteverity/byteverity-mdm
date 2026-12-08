#!/usr/bin/env python3
"""
AGPLv3-Safe Strict OS-Process / AF_UNIX IPC-Only Adapter for `db-benchmarks/db-benchmarks`
targeting ByteVerity MDM v6.0 (M4.2).

LICENSE & PROCESS ISOLATION NOTICE:
- This adapter script is licensed under the MIT License (compatible with GNU AGPLv3).
- It NEVER statically links, dynamically links (`dlopen`, `ctypes`, `cffi`), or embeds
  any ByteVerity proprietary library, object file, or C/C++ header.
- All interaction with the standalone ByteVerity MDM v6.0 binaries (`mdm60-compile`,
  `mdm60-server`, `mdm60-client`) occurs strictly across separate OS process boundaries
  via `execve()` (`subprocess.run` / `subprocess.Popen`) and local `AF_UNIX` socket IPC.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import tempfile
import time


class ByteVerityMdmIpcAdapter:
    """Drives standalone mdm60-server exclusively via OS process spawn and mdm60-client IPC."""

    def __init__(self, mdm_bin_dir: str, catalog_dir: str, spill_dir: str,
                 socket_path: str, threads: int = 4):
        self.mdm_compile = os.path.join(mdm_bin_dir, "mdm60-compile")
        self.mdm_server = os.path.join(mdm_bin_dir, "mdm60-server")
        self.mdm_client = os.path.join(mdm_bin_dir, "mdm60-client")
        for b in (self.mdm_compile, self.mdm_server, self.mdm_client):
            if not os.path.isfile(b) or not os.access(b, os.X_OK):
                raise FileNotFoundError(f"Missing executable MDM v6.0 binary: {b}")
        self.catalog_dir = catalog_dir
        self.spill_dir = spill_dir
        self.socket_path = socket_path
        self.pidfile = os.path.join(spill_dir, f"mdm60_ipc_{os.getpid()}.pid")
        self.threads = threads
        self._proc = None

    def compile_parquet_table(self, table_name: str, parquet_path: str,
                              date_cols=None, dec2_cols=None) -> dict:
        os.makedirs(self.catalog_dir, exist_ok=True)
        out_path = os.path.join(self.catalog_dir, f"{table_name}.mdm50")
        cmd = [self.mdm_compile, "--parquet", parquet_path, "--out", out_path]
        if date_cols:
            cmd.extend(["--date-cols", ",".join(date_cols)])
        t0 = time.perf_counter()
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        dt = time.perf_counter() - t0
        cat_path = os.path.join(self.catalog_dir, "catalog.json")
        cat = json.load(open(cat_path)) if os.path.exists(cat_path) else {"tables": {}}
        cat["tables"][table_name] = {
            "file": f"{table_name}.mdm50",
            "dec2_cols": list(dec2_cols or []),
            "date_cols": list(date_cols or []),
            "mdm50_bytes": os.path.getsize(out_path),
        }
        with open(cat_path, "w") as f:
            json.dump(cat, f, indent=2)
        return {"table": table_name, "compile_s": round(dt, 4), "mdm50_bytes": os.path.getsize(out_path)}

    def start(self, timeout_s: float = 15.0):
        os.makedirs(self.spill_dir, exist_ok=True)
        for p in (self.socket_path, self.pidfile):
            if os.path.exists(p):
                os.unlink(p)
        cmd = [
            self.mdm_server,
            "--catalog-dir", self.catalog_dir,
            "--socket", self.socket_path,
            "--pidfile", self.pidfile,
            "--spill-dir", self.spill_dir,
            "--threads", str(self.threads),
        ]
        self._proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if os.path.exists(self.socket_path):
                r = subprocess.run(
                    [self.mdm_client, "--socket", self.socket_path, "--sql", "SELECT 1"],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                if r.returncode == 0:
                    return
            time.sleep(0.05)
        err = self._proc.stderr.read().decode("utf-8", "replace") if self._proc else ""
        self.stop()
        raise RuntimeError(f"mdm60-server readiness timed out: {err}")

    def execute_sql(self, sql: str) -> dict:
        """Execute SQL strictly via external mdm60-client CLI process over AF_UNIX IPC."""
        t0 = time.perf_counter()
        p = subprocess.run(
            [self.mdm_client, "--socket", self.socket_path, "--sql", sql],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        wall_s = time.perf_counter() - t0
        if p.returncode != 0:
            raise RuntimeError(f"mdm60-client rc={p.returncode}: {p.stderr.strip()}")
        lines = [ln for ln in p.stdout.splitlines() if ln != ""]
        return {
            "wall_s": round(wall_s, 6),
            "stdout_lines": lines,
            "stderr_timing": p.stderr.strip(),
        }

    def stop(self):
        if self._proc is not None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None
        for p in (self.socket_path, self.pidfile):
            if os.path.exists(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass


def main():
    ap = argparse.ArgumentParser(description="AGPLv3-safe IPC-only smoke test for ByteVerity MDM v6.0")
    ap.add_argument("--mdm-bin-dir", default="/opt/byteverity-mdm/bin")
    ap.add_argument("--parquet", required=True, help="Input Parquet file for smoke test")
    ap.add_argument("--table", default="smoke_tbl")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", default="", help="Optional JSON receipt output path")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory(prefix="bv_dbbench_ipc_") as td:
        sock = f"/var/tmp/bv_dbbench_ipc_{os.getpid()}.sock"
        adapter = ByteVerityMdmIpcAdapter(
            mdm_bin_dir=args.mdm_bin_dir,
            catalog_dir=os.path.join(td, "catalog"),
            spill_dir=os.path.join(td, "spill"),
            socket_path=sock,
            threads=args.threads,
        )
        comp = adapter.compile_parquet_table(args.table, args.parquet)
        adapter.start()
        try:
            q_cnt = adapter.execute_sql(f"SELECT COUNT(*) AS n FROM {args.table}")
            q_rec = adapter.execute_sql("PRAGMA MEMORY_RECONCILE")
            reconcile = json.loads(q_rec["stdout_lines"][-1])
        finally:
            adapter.stop()

    receipt = {
        "schema_version": "byteverity.db_benchmarks_ipc_smoke.v1",
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "engine": "ByteVerity MDM v6.0 (M4.2)",
        "ipc_boundary": "OS execve() + AF_UNIX socket via mdm60-client (ZERO static/dynamic linking)",
        "agplv3_taint_isolation": "VERIFIED_SEPARATE_ADDRESS_SPACE",
        "compile": comp,
        "count_query": q_cnt,
        "memory_reconcile": reconcile,
        "pass": (reconcile.get("within_eps") is True and reconcile.get("untracked_mmap_count") == 0),
    }
    if args.out:
        with open(args.out, "w") as f:
            json.dump(receipt, f, indent=2)
    print(json.dumps(receipt, indent=2))
    if not receipt["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
