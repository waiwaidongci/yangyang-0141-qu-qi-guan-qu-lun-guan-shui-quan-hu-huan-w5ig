"""Provision an account without enabling demo data."""
import argparse
from getpass import getpass

from foundation.db import migrate, transaction
from foundation.security import hash_password


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    parser.add_argument("role", choices=("operator", "reviewer", "viewer"))
    args = parser.parse_args()
    email = args.email.strip().lower()
    if "@" not in email or len(email) > 150:
        parser.error("请输入有效邮箱")
    password = getpass("Password: ")
    if not 12 <= len(password) <= 150 or password != getpass("Confirm password: "):
        parser.error("两次密码必须一致，长度为 12–150 个字符")

    migrate()
    with transaction() as conn:
        row = conn.execute(
            "INSERT INTO app_users (email,role,password_hash) VALUES (%s,%s,%s) "
            "ON CONFLICT (email) DO NOTHING RETURNING id",
            (email, args.role, hash_password(password)),
        ).fetchone()
    if row is None:
        parser.exit(1, "邮箱已存在\n")
    print(f"Created {args.role} account {email}")


if __name__ == "__main__":
    main()
