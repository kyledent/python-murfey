"""
Writes the configuration files the development stack needs, with freshly generated
secrets, then creates Murfey's database tables and a login.

Runs once, before the Murfey services start. If the configuration already exists it
does nothing, so restarting the stack keeps its data; 'docker compose down -v' resets it.
"""

from __future__ import annotations

import configparser
import os
import secrets
import subprocess
from pathlib import Path

import yaml
from cryptography.fernet import Fernet

CONFIG_DIR = Path(os.environ.get("MURFEY_CONFIG_DIR", "/murfey-config"))


def _write_ini(path: Path, section: str, values: dict[str, str]):
    parser = configparser.ConfigParser()
    parser[section] = values
    with open(path, "w") as file:
        parser.write(file)


def write_configuration():
    crypto_key = Fernet.generate_key().decode("ascii")
    fernet = Fernet(crypto_key.encode("ascii"))

    murfey_db_file = CONFIG_DIR / "murfey_db.yaml"
    murfey_db_file.write_text(
        yaml.safe_dump(
            {
                "username": os.environ["POSTGRES_USER"],
                "password": fernet.encrypt(
                    os.environ["POSTGRES_PASSWORD"].encode("ascii")
                ).decode("ascii"),
                "host": os.environ.get("POSTGRES_HOST", "murfey-db"),
                "port": int(os.environ.get("POSTGRES_PORT", "5432")),
                "database": os.environ["POSTGRES_DB"],
            }
        )
    )

    ispyb_file = CONFIG_DIR / "ispyb.cfg"
    _write_ini(
        ispyb_file,
        "ispyb_sqlalchemy",
        {
            "username": "ispyb_api_sqlalchemy",
            "password": "password_5678",
            "host": os.environ.get("ISPYB_HOST", "ispyb"),
            "port": "3306",
            "database": os.environ.get("ISPYB_DATABASE", "ispyb"),
        },
    )

    rabbitmq_file = CONFIG_DIR / "rabbitmq.cfg"
    _write_ini(
        rabbitmq_file,
        "rabbit",
        {
            "host": os.environ.get("RABBITMQ_HOST", "rabbitmq"),
            "port": "5672",
            "username": os.environ["RABBITMQ_DEFAULT_USER"],
            "password": os.environ["RABBITMQ_DEFAULT_PASS"],
            "vhost": "/",
        },
    )

    (CONFIG_DIR / "security.yaml").write_text(
        yaml.safe_dump(
            {
                "murfey_db_credentials": str(murfey_db_file),
                "crypto_key": crypto_key,
                "auth_type": "password",
                "auth_algorithm": "HS256",
                "auth_key": secrets.token_hex(32),
                "ispyb_credentials": str(ispyb_file),
                "rabbitmq_credentials": str(rabbitmq_file),
                "feedback_queue": "murfey_feedback",
            }
        )
    )

    # Read by the instrument server; its key signs the tokens it hands the server
    _write_ini(
        CONFIG_DIR / "client.cfg",
        "Murfey",
        {
            "server": os.environ.get("MURFEY_SERVER_URL", "http://murfey-server:8000"),
            "auth_key": secrets.token_hex(32),
            "auth_algorithm": "HS256",
        },
    )


def main():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if (CONFIG_DIR / "security.yaml").exists():
        print(f"Configuration already present in {CONFIG_DIR}; nothing to do")
        return

    write_configuration()
    os.environ["MURFEY_SECURITY_CONFIGURATION"] = str(CONFIG_DIR / "security.yaml")
    subprocess.run(["murfey.create_db"], check=True)
    subprocess.run(
        [
            "murfey.add_user",
            "--username",
            os.environ["MURFEY_DEMO_USER"],
            "--password",
            os.environ["MURFEY_DEMO_PASSWORD"],
        ],
        check=True,
    )
    print(f"Wrote configuration to {CONFIG_DIR} and created the Murfey database")


if __name__ == "__main__":
    main()
