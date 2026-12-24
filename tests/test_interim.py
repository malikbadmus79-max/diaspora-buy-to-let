"""Checks on the converted data; skipped when the files have not been built."""
from pathlib import Path

import duckdb
import pytest

I = Path(__file__).resolve().parents[1] / "data" / "interim"


def q(sql, *files):
    for f in files:
        if not (I / f).exists():
            pytest.skip(f"{f} not built")
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'; SET threads=2; SET preserve_insertion_order=false")
    return con.execute(sql.format(*[(I / f).as_posix() for f in files])).fetchone()


PPD = "ppd_2015_2026.parquet"


def test_ppd_codes_and_nulls():
    assert q("""SELECT count(*) FILTER (property_type NOT IN ('D','S','T','F','O') OR ppd_category NOT IN ('A','B')
             OR price IS NULL OR price <= 0 OR transfer_date IS NULL OR transaction_id IS NULL) FROM '{}'""", PPD) == (0,)


def test_ppd_file_year_matches_transfer_year():
    assert q("SELECT count(*) FILTER (year(transfer_date) <> file_year) FROM '{}'", PPD) == (0,)


def test_ppd_transaction_id_unique():
    assert q("SELECT count(*) - count(DISTINCT hash(transaction_id)) FROM '{}'", PPD) == (0,)


def test_nspl_postcode_unique():
    assert q("SELECT count(*) - count(DISTINCT postcode) FROM '{}'", "nspl.parquet") == (0,)


def test_pipr_one_row_per_area_month():
    # The eight Northern Ireland rental areas share the placeholder code [z], so real codes are the key
    assert q("""SELECT count(*) - count(DISTINCT (area_code, time_period)) FROM '{}'
             WHERE area_code <> '[z]'""", "pipr.parquet") == (0,)


def test_pipr_england_wales_rents_complete():
    # Northern Ireland lags two months (PIPR note 3); England and Wales must have no gaps
    assert q("""SELECT count(*) - count(rental_price) FROM '{}'
             WHERE left(area_code, 3) IN ('E06','E07','E08','E09','W06')""", "pipr.parquet") == (0,)
