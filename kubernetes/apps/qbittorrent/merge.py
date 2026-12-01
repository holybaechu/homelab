import configparser
import os
from pathlib import Path
import re


def merge(defaults, managed, credentials, destination):
    username = (credentials / "username").read_text()
    password_hash = (credentials / "password-hash").read_text()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", username):
        raise ValueError("invalid username")
    if not re.fullmatch(r"@ByteArray\([A-Za-z0-9+/]{22}==:[A-Za-z0-9+/]{86}==\)", password_hash):
        raise ValueError("invalid PBKDF2 hash")
    config = configparser.RawConfigParser(strict=False)
    config.optionxform = str
    # Defaults fill gaps; existing UI settings win; managed settings and credentials win last.
    for source in (defaults, destination, managed):
        if source == destination and not source.exists():
            continue
        with source.open() as stream:
            config.read_file(stream)
    config["Preferences"]["WebUI\\Username"] = username
    config["Preferences"]["WebUI\\Password_PBKDF2"] = f'"{password_hash}"'
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    with temporary.open("w") as output:
        config.write(output, space_around_delimiters=False)
    temporary.chmod(0o600)
    temporary.replace(destination)


if __name__ == "__main__":
    os.umask(0o077)
    merge(Path("/templates/defaults.conf"), Path("/templates/managed.conf"),
          Path("/credentials"), Path("/config/qBittorrent/qBittorrent.conf"))
    for directory in ("complete", "incomplete"):
        Path("/downloads", directory).mkdir(exist_ok=True)
