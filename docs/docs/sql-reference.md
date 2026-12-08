# ByteVerity MDM v6.0 — SQL Dialect & Language Reference

ByteVerity MDM v6.0 executes standard ANSI SQL (PostgreSQL / DuckDB semantics) natively over `.mdm50` columnar tables.

## Data Types
- Integers: `TINYINT` (int8), `SMALLINT` (int16), `INTEGER` / `INT` (int32), `BIGINT` (int64)
- Floating-point: `DOUBLE` / `DOUBLE PRECISION` (IEEE 754 binary64, evaluated with 0.0-ULP permutation-invariant banded dyadic summation in `SUM`/`AVG`)
- Exact fixed-point: `DECIMAL(p, s)` / `NUMERIC(p, s)` (exact 128-bit integer arithmetic)
- Strings: `TEXT` / `VARCHAR` (UTF-8 encoded)
- Temporal: `DATE` (ISO-8601 `YYYY-MM-DD`), `TIMESTAMP` (UTC ISO-8601 `YYYY-MM-DD HH:MM:SS`)
- Boolean: `BOOLEAN` (`TRUE` / `FALSE`)
- Null semantics: Standard SQL three-valued logic (`NULL`). `SUM`/`AVG`/`MIN`/`MAX` over 0 rows return `NULL`; `COUNT(*)` / `COUNT(x)` / `COUNT(DISTINCT x)` over 0 rows return `0`.

## Relational Clauses & Set Operations
- `SELECT [DISTINCT] ... FROM ...`
- `WITH [name AS (...), ...]` Common Table Expressions (CTEs) and derived tables
- Joins: `INNER JOIN`, `LEFT [OUTER] JOIN`, `RIGHT [OUTER] JOIN`, `FULL [OUTER] JOIN`, `CROSS JOIN`, multi-way join chains
- Subqueries: `EXISTS`, `NOT EXISTS`, `IN`, `NOT IN`, scalar subqueries, correlated subqueries
- Grouping & Filtering: `WHERE`, `GROUP BY`, `HAVING`, `ORDER BY ... [ASC|DESC] [NULLS FIRST|LAST]`, `LIMIT n`, `OFFSET m`
- Set operations: `UNION`, `UNION ALL`, `INTERSECT`, `EXCEPT` (supports trailing global `ORDER BY` / `LIMIT`)

## Aggregate Functions
- `COUNT(*)`, `COUNT(expr)`, `COUNT(DISTINCT expr)`
- `SUM(expr)`, `AVG(expr)`, `MIN(expr)`, `MAX(expr)`
- Filtered aggregates: `agg(expr) FILTER (WHERE pred)` and conditional `SUM(CASE WHEN pred THEN x ELSE 0 END)`

## Window Functions
- Ranking: `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`
- Value navigation: `LAG(expr [, offset [, default]])`, `LEAD(expr [, offset [, default]])`, `FIRST_VALUE(expr)`, `LAST_VALUE(expr)`
- Analytic aggregates: `SUM`, `COUNT`, `AVG`, `MIN`, `MAX` with `OVER ([PARTITION BY ...] [ORDER BY ...])`
- Note: `LAG()` returns `NULL` on the first row of a partition (standard ANSI SQL / DuckDB semantics).

## String Functions (UTF-8 Character Semantics)
- Length: `CHAR_LENGTH(s)`, `CHARACTER_LENGTH(s)`, `LENGTH(s)`, `STRLEN(s)`, `OCTET_LENGTH(s)`
- Slicing & case: `SUBSTRING(s, start, len)` / `SUBSTR(s, start, len)` (1-based), `LEFT(s, n)`, `RIGHT(s, n)`, `LOWER(s)`, `UPPER(s)`
- Trimming & replacement: `TRIM(s)`, `LTRIM(s)`, `RTRIM(s)`, `REPLACE(s, from, to)`, `REGEXP_REPLACE(s, pattern, replacement)`
- Search & concatenation: `POSITION(needle IN haystack)`, `STRPOS(haystack, needle)`, `CONCAT(a, b, ...)`, `CONCAT_WS(sep, a, b, ...)`, `a || b`
- Pattern matching: `LIKE`, `NOT LIKE`, `ILIKE`, `NOT ILIKE`

## Date & Timestamp Functions
- Truncation: `DATE_TRUNC('minute'|'hour'|'day'|'week'|'month'|'year', expr)`
- Extraction: `EXTRACT(YEAR|MONTH|DAY|HOUR|MINUTE|SECOND|DOW|EPOCH FROM expr)`
- Arithmetic: `date_col + INTERVAL 'N' DAY|MONTH|YEAR`, `ts_col + INTERVAL 'N' SECOND|MINUTE|HOUR|DAY`

## Conditional, Math & Casting Expressions
- `CASE WHEN cond THEN val [ELSE fallback] END`
- `COALESCE(a, b, ...)`, `NULLIF(a, b)`
- `CAST(expr AS type)` / `expr::type`
- Arithmetic: `+`, `-`, `*`, `/`, `%`, `ABS(x)`, `ROUND(x [, n])`, `FLOOR(x)`, `CEIL(x)`
- Predicates: `=`, `<>`, `!=`, `<`, `<=`, `>`, `>=`, `BETWEEN`, `IN (...)`, `IS NULL`, `IS NOT NULL`, `AND`, `OR`, `NOT`

## Runtime Governance & Introspection PRAGMAs
- `PRAGMA MEMORY_RECONCILE` — Returns JSON reconciling internal `MemoryLedger` reservations against Linux `/proc/<pid>/smaps_rollup` anonymous RSS, cgroup v2 peaks, swap, and untracked `mmap` count.
- `PRAGMA M4_ADMISSION_STATUS` — Returns JSON telemetry for adaptive query slot admission (`LIGHT`/`MEDIUM`/`HEAVY` slots, pool capacity, active queries, wait times).

## Dialect Notes (vs ClickHouse)
- Use standard ANSI SQL; do NOT use ClickHouse-proprietary function names (`lengthUTF8`, `lowerUTF8`, `toStartOfHour`, `uniqExact`, `positionUTF8`, `SETTINGS`, `FORMAT`).
- String functions (`LENGTH`, `CHAR_LENGTH`, `LOWER`, `SUBSTRING`, `POSITION`) operate on UTF-8 code points by default.
- Output format is tab-separated (`TSV`) with full unclipped rows and values.
