import requests
import time
from pathlib import Path
from urllib.parse import urlparse

# Your local or private staging login page
LOGIN_URL = "http://127.0.0.1:5000/login"

# Use a test account that you own
USERNAME = "testuser"

WORDLIST_PATH = Path("10k-most-common.txt")

WORDLIST_URL = (
    "https://raw.githubusercontent.com/"
    "danielmiessler/SecLists/master/"
    "Passwords/Common-Credentials/"
    "10k-most-common.txt"
)

MAX_ATTEMPTS = 20
DELAY_SECONDS = 2


def download_wordlist():
    if WORDLIST_PATH.exists():
        print("Wordlist already downloaded.")
        return

    print("Downloading SecLists password list...")

    response = requests.get(WORDLIST_URL, timeout=30)
    response.raise_for_status()

    WORDLIST_PATH.write_bytes(response.content)

    print("Wordlist downloaded.")


def check_target():
    parsed = urlparse(LOGIN_URL)

    allowed_hosts = {
        "localhost",
        "127.0.0.1",
        "::1"
    }

    if parsed.hostname not in allowed_hosts:
        raise ValueError(
            "This script is restricted to localhost. "
            "Use a local or private test environment."
        )


def run_test():
    check_target()
    download_wordlist()

    session = requests.Session()

    with WORDLIST_PATH.open(
        "r",
        encoding="utf-8",
        errors="ignore"
    ) as file:

        passwords = [
            line.strip()
            for line in file
            if line.strip()
        ]

    attempts = 0

    for password in passwords:
        if attempts >= MAX_ATTEMPTS:
            print("Attempt limit reached.")
            break

        attempts += 1

        response = session.post(
            LOGIN_URL,
            data={
                "username": USERNAME,
                "password": password
            },
            allow_redirects=False,
            timeout=10
        )

        print(
            f"Attempt {attempts}: "
            f"HTTP {response.status_code}"
        )

        if response.status_code == 429:
            print("Rate limit triggered. Stopping.")
            break

        if response.status_code in (301, 302, 303):
            print("Login may have succeeded. Stopping.")
            break

        time.sleep(DELAY_SECONDS)


if __name__ == "__main__":
    run_test()