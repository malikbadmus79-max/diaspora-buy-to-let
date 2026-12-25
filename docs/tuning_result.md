# Tuning result: columnstore or rowstore for the sales table

**Decision: `dw.fact_sale` is a clustered columnstore.** It was faster on five of six queries, by 2 to 16 times, and holds the sales in 89 MB instead of 534 MB. The rowstore won one query, a lookup of a single authority.

25 December 2026. SQL Server 2022 Express, 8 logical processors, 7.3 GB of memory, max server memory 1024 MB.

## Results

Median elapsed time of 5 runs, in milliseconds.

| Query | Cold: rowstore | Cold: columnstore | Warm: rowstore | Warm: columnstore | Faster when warm |
|---|---:|---:|---:|---:|---|
| Q1. Region, year and type, all history | 15,639 | **1,001** | 13,729 | **895** | Columnstore, 15x |
| Q2. Median by region and type, 2024 | 16,878 | **8,602** | 16,481 | **8,507** | Columnstore, 1.9x |
| Q3. One authority by month | **65** | 294 | **61** | 212 | **Rowstore, 3.5x** |
| Q4. New-build share by region and year | 14,412 | **1,398** | 14,195 | **1,270** | Columnstore, 11x |
| Q5. Busiest 20 authorities, one quarter | 73 | **31** | 72 | **23** | Columnstore, 3x |
| Q6. London flats by price band | 783 | **205** | 742 | **113** | Columnstore, 6.6x |

**Processor time and pages read, warm**

| Query | CPU ms: rowstore | CPU ms: columnstore | Logical reads: rowstore | Logical reads: columnstore | Segments read / skipped |
|---|---:|---:|---:|---:|---:|
| Q1 | 12,969 | 828 | 37,202 | 5,592 | 12 / 1 |
| Q2 | 15,500 | 8,188 | 3,150,956 | 301 | 1 / 12 |
| Q3 | 62 | 218 | 1,461 | 3,924 | 13 / 0 |
| Q4 | 13,282 | 1,250 | 37,212 | 3,860 | 13 / 0 |
| Q5 | 63 | 15 | 1,073 | 295 | 1 / 12 |
| Q6 | 703 | 109 | 2,344 | 3,858 | 13 / 0 |

Every run is in [tuning_runs.csv](tuning_runs.csv). Queries are in [tuning_queries.sql](../sql/tuning_queries.sql) and actual plans in [plans/](plans/), which open in SQL Server Management Studio.

## Storage

| | Rowstore | Columnstore |
|---|---:|---:|
| Sales data | 534 MB | **89 MB** |
| Two covering indexes | 581 MB | none needed |
| Primary key on transaction ID | 329 MB | 329 MB |
| **Total** | **1,444 MB** | **418 MB** |

- The transaction ID index is the same size on both sides. It is needed for the monthly MERGE and to guarantee one row per sale.
- **Page compression would narrow the gap, not close it:** SQL Server estimates 1,096 MB for a compressed rowstore. That version was not timed.

## Why

- **Processor time, not disk, decides Q1 and Q4.** The rowstore handles 10 million rows one at a time. The columnstore handles them in batches, using about a tenth of the CPU time or less.
- **Skipping:** sales are loaded a year at a time, so a query on 2024 reads 1 block of 13 (Q2, Q5).
- **Q2 gains least,** because most of its time goes on sorting prices to find the median. This is why the dashboard's medians are calculated in advance.
- **Q3 suits an index:** the rowstore goes straight to one authority's rows, while the columnstore reads that column in all 13 blocks. At about 0.2 seconds it is still quick.

## How the test was kept fair

| Point | What was done |
|---|---|
| Not a heap | Rowstore has a clustered index on date, two covering indexes (area and date; type, area and date) and the same primary key |
| Same data and rules | Same 9,977,127 rows, foreign keys and refreshed statistics. The script stops if the two tables ever return different answers; none did |
| Cold cache | `CHECKPOINT` and `DBCC DROPCLEANBUFFERS` before every run, which also clears columnstore data. The two tables took turns |
| Warm cache | One unrecorded run, then 5 recorded runs in a row |
| Times | SQL Server's own `STATISTICS TIME`. Plans were captured in separate runs, so they do not slow the timings |

**Limits of the test**
- **One extreme run:** a warm rowstore run of Q4 took 174 seconds, against about 14 for the others. The cause is unknown. The median is not affected.
- **"Warm" is not fully in memory.** Several rowstore runs still read from disk, and so did warm columnstore runs of Q1.
- **SQL Server suggested more indexes:** one for the rowstore (Q4, estimated 55% saving) and ones for the columnstore (Q1 and Q3, estimated 54% and 89%). None was added. Even if the Q4 estimate were right, the rowstore would still be about 5 times slower there.
- One laptop, one user, six queries.

## Express edition limits

| Limit | Value | Effect here |
|---|---|---|
| Parallel queries | None. Every plan reports `NoParallelPlansInDesktopOrExpressEdition`, and batch mode is limited to a degree of parallelism (DOP) of 1 | Both tables used one processor core for each query |
| Processors | 1 socket or 4 cores, whichever is less | No effect on a single query |
| Data cache | 1,410 MB for each instance; this project keeps it at 1,024 MB | The rowstore and its indexes (1,444 MB) do not fit; the columnstore does |
| Columnstore cache | 352 MB for each instance | The 89 MB table fits |
| Database size | 10 GB | 1.9 GB of data file allocated, including space freed by the test table |
| Columnstore speed-ups | Aggregate pushdown, string predicate pushdown and SIMD are Enterprise features | Columnstore would gain further on Enterprise |

Source: [Microsoft, editions and supported features of SQL Server 2022](https://learn.microsoft.com/en-us/sql/sql-server/editions-and-components-of-sql-server-2022?view=sql-server-ver16).

## Reproduce

```
python src/tune_columnstore.py build    (about 3 minutes)
python src/tune_columnstore.py run      (about 15 minutes; clears the cache of the whole SQL Server instance)
python src/tune_columnstore.py drop
```

The test table has been dropped.
