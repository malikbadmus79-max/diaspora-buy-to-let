"""Create the read-only SQL Server login pbi_reader for Power BI, or change its password.

Usage: python src/create_pbi_login.py            asks for a password; nothing is shown or saved
       python src/create_pbi_login.py --random   sets a random password that nobody knows, for setting up and testing
The login can read the views in the schema pbi of uk_lagos and nothing else. Run build_warehouse.py first.
Signing in with a password also needs the server to allow "SQL Server and Windows Authentication mode".
"""
import getpass
import secrets
import sys

import pyodbc

from warehouse import CONN, connect, one, run


def main() -> int:
    if "--random" in sys.argv:
        password = secrets.token_urlsafe(32) + "aA1!"
    else:
        password = getpass.getpass("New password for pbi_reader: ")
        if password != getpass.getpass("Again: "):
            print("The passwords differ; nothing was changed")
            return 1
    with connect() as c:
        verb = "CREATE" if one(c, "SELECT SUSER_ID('pbi_reader')") is None else "ALTER"
        quoted = password.replace("'", "''")
        try:
            run(c, f"{verb} LOGIN pbi_reader WITH PASSWORD = N'{quoted}', DEFAULT_DATABASE = uk_lagos, CHECK_POLICY = ON")
        except pyodbc.Error as e:  # do not show the statement, which holds the password
            print("SQL Server refused the password:", "it does not meet the password policy" if "15118" in str(e) else e.args[0])
            return 1
        run(c, "IF USER_ID('pbi_reader') IS NULL CREATE USER pbi_reader FOR LOGIN pbi_reader; "
               "ALTER ROLE pbi_views_only ADD MEMBER pbi_reader")
        windows_only = one(c, "SELECT CONVERT(int, SERVERPROPERTY('IsIntegratedSecurityOnly'))")
    print("login pbi_reader is ready:", verb.lower() + "d")
    if windows_only:
        print("This server accepts Windows sign-ins only, so the login cannot be used until that setting is changed (docs/power_bi_notes.md)")
        return 0
    text = CONN % "uk_lagos"
    with pyodbc.connect(text.replace("Trusted_Connection=yes", "UID=pbi_reader;PWD={" + password.replace("}", "}}") + "}"), timeout=10) as c:
        print("signed in as", one(c, "SELECT SUSER_SNAME()"), "- rows in pbi.hpi:", one(c, "SELECT COUNT(*) FROM pbi.hpi"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
