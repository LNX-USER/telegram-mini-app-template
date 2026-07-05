import random
import string


def generate_referral_code():
    return "".join(random.choices(string.ascii_uppercase, k=8))


def mask_username(username: str) -> str:
    if not username:
        return ""
    username = username.strip()
    if len(username) <= 3:
        return username
    return f"{username[:2]}...{username[-1]}"
