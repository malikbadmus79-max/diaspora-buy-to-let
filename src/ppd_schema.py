"""Price Paid Data column layout. The CSV files have no header row."""
COLUMNS = {
    "transaction_id": "VARCHAR",  # GUID in braces
    "price": "BIGINT",
    "transfer_date": "TIMESTAMP",
    "postcode": "VARCHAR",
    "property_type": "VARCHAR",  # D, S, T, F, O
    "new_build": "VARCHAR",      # Y / N
    "tenure": "VARCHAR",         # F freehold / L leasehold
    "paon": "VARCHAR",
    "saon": "VARCHAR",
    "street": "VARCHAR",
    "locality": "VARCHAR",
    "town": "VARCHAR",
    "district": "VARCHAR",
    "county": "VARCHAR",
    "ppd_category": "VARCHAR",   # A standard, B additional
    "record_status": "VARCHAR",  # A added, C changed, D deleted
}


def read_csv_sql(files: list[str]) -> str:
    cols = ", ".join(f"'{k}': '{v}'" for k, v in COLUMNS.items())
    names = ", ".join(f"'{f}'" for f in files)
    return (f"read_csv([{names}], header=false, delim=',', quote='\"', escape='\"', "
            f"auto_detect=false, filename=true, columns={{{cols}}})")
