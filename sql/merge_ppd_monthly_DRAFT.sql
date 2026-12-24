/* DRAFT. Run once in Phase 0b on a test table (src/run_merge_test.py); see docs/phase0_result.md.
   Changed after that run, and not run since: record_status is now stored as 'A' (see below).
   Apply one HM Land Registry monthly update file to the Price Paid fact table.
   record_status: A = added, C = changed (full replacement row), D = deleted.
   Match on transaction_id. Assumes stg.ppd_monthly holds one file, all 16 columns, and
   core.ppd is limited to transfer_date >= @from_date. */
SET XACT_ABORT ON;
DECLARE @from_date date = '2015-01-01';

-- 1. Stop if a transaction appears twice in the file: MERGE would fail or be ambiguous.
IF EXISTS (SELECT 1 FROM stg.ppd_monthly GROUP BY transaction_id HAVING COUNT(*) > 1)
    THROW 50001, 'Duplicate transaction_id in monthly file', 1;
IF EXISTS (SELECT 1 FROM stg.ppd_monthly WHERE record_status NOT IN ('A','C','D'))
    THROW 50002, 'Unknown record_status in monthly file', 1;

BEGIN TRANSACTION;

MERGE core.ppd WITH (HOLDLOCK) AS t
USING stg.ppd_monthly AS s
   ON t.transaction_id = s.transaction_id
-- Deleted, or changed so that it now falls before the project's date range
WHEN MATCHED AND (s.record_status = 'D' OR s.transfer_date < @from_date) THEN DELETE
-- C, and also A if the file is applied twice: overwrite, so a rerun is harmless
WHEN MATCHED THEN UPDATE SET
    price = s.price, transfer_date = s.transfer_date, postcode = s.postcode,
    property_type = s.property_type, new_build = s.new_build, tenure = s.tenure,
    paon = s.paon, saon = s.saon, street = s.street, locality = s.locality,
    town = s.town, district = s.district, county = s.county,
    ppd_category = s.ppd_category, record_status = 'A'  -- as in the yearly files, which hold live rows as A
-- A, or C for a row we do not hold yet (for example its date moved into range)
WHEN NOT MATCHED BY TARGET AND s.record_status IN ('A','C') AND s.transfer_date >= @from_date THEN
    INSERT (transaction_id, price, transfer_date, postcode, property_type, new_build, tenure,
            paon, saon, street, locality, town, district, county, ppd_category, record_status)
    VALUES (s.transaction_id, s.price, s.transfer_date, s.postcode, s.property_type, s.new_build, s.tenure,
            s.paon, s.saon, s.street, s.locality, s.town, s.district, s.county, s.ppd_category, 'A');
-- No WHEN NOT MATCHED BY SOURCE: absence from a monthly file does not mean deletion.

COMMIT;
/* Apply files in month order, once each. If a month was missed, reload the yearly files instead:
   they are reissued monthly with all changes already applied. */
