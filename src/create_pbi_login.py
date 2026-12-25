"""Create the read-only SQL Server login pbi_reader, or change its password.

The server stays on Windows authentication only (project decision), so this login cannot sign in. It exists to test the
rights of the role pbi_read_role, by acting as the login. Power BI connects with Windows authentication.

Usage: python src/create_pbi_login.py            asks for a password; nothing is shown or saved
       python src/create_pbi_login.py --random   sets a random password that nobody knows, for setting up and testing
The login gets its rights from pbi_read_role only. Run build_warehouse.py first.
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
               "ALTER ROLE pbi_read_role ADD MEMBER pbi_reader")
        windows_only = one(c, "SELECT CONVERT(int, SERVERPROPERTY('IsIntegratedSecurityOnly'))")
    print("login pbi_reader is ready:", verb.lower() + "d")
    if windows_only:
        print("The server accepts Windows sign-ins only, as decided, so this login is for permission tests (docs/power_bi_notes.md)")
        return 0
    text = CONN % "uk_lagos"
    with pyodbc.connect(text.replace("Trusted_Connection=yes", "UID=pbi_reader;PWD={" + password.replace("}", "}}") + "}"), timeout=10) as c:
        print("signed in as", one(c, "SELECT SUSER_SNAME()"), "- rows in pbi.la_yield:", one(c, "SELECT COUNT(*) FROM pbi.la_yield"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
