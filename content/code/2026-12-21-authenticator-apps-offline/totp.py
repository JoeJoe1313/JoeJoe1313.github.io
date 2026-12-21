"""TOTP from scratch: the code behind "Why Authenticator Apps Work Offline".

Standard library only. Every example in the article is defined here once,
and the article's tests check the numbers it quotes against this module.
Run this file to print those numbers. Nothing here opens a connection.
"""

import base64
import hmac
from datetime import datetime, timezone
from urllib.parse import parse_qs, unquote, urlparse

# RFC 4226, Section 5.4: an HMAC-SHA-1 result, used for Figure 2
RFC4226_HMAC = bytes.fromhex("1f8698690e02ca16618550ef7f19da8e945b555a")

# The test secret of RFC 4226, Appendix D, and RFC 6238, Appendix B
RFC_SECRET = b"12345678901234567890"

# The example of Google's Key Uri Format page
EXAMPLE_ACCOUNT = "otpauth://totp/Example:alice@google.com"
EXAMPLE_URI = EXAMPLE_ACCOUNT + "?secret=JBSWY3DPEHPK3PXP&issuer=Example"

# Figure 1: the phone shows a code, and the server checks it 8 s later
PHONE_SHOWS = datetime(2026, 12, 21, 12, 0, 12, tzinfo=timezone.utc)
SERVER_CHECKS = datetime(2026, 12, 21, 12, 0, 20, tzinfo=timezone.utc)

# Figure 3: the moment the server checks, and the clocks of two phones
SERVER_TIME = datetime(2026, 12, 21, 12, 0, 10, tzinfo=timezone.utc)
PHONE_OFFSETS = {"Phone A": +30, "Phone B": -50}  # seconds


def decode_secret(secret):
    """Decode a Base32 secret, with or without padding and spaces."""
    s = secret.replace(" ", "").upper()
    return base64.b32decode(s + "=" * (-len(s) % 8))


def parse_otpauth(uri):
    """Read the account and the parameters from an otpauth:// URI."""
    parts = urlparse(uri)
    if parts.scheme != "otpauth" or parts.netloc not in ("totp", "hotp"):
        raise ValueError(f"not an otpauth URI: {uri}")
    params = {k: v[0] for k, v in parse_qs(parts.query).items()}
    if "secret" not in params:
        raise ValueError("the URI has no secret")
    return {
        "type": parts.netloc,
        "label": unquote(parts.path[1:]),
        "issuer": params.get("issuer"),
        "secret": decode_secret(params["secret"]),
        "algorithm": params.get("algorithm", "SHA1"),
        "digits": int(params.get("digits", 6)),
        "period": int(params.get("period", 30)),
    }


def truncate(hs):
    """Dynamic truncation (RFC 4226, Section 5.3): 31 bits of hs."""
    offset = hs[-1] & 0x0F
    return int.from_bytes(hs[offset : offset + 4], "big") & 0x7FFFFFFF


def hotp(key, counter, digits=6, digest="sha1"):
    """HOTP(K, C) = DT(HMAC(K, C)) mod 10^digits, as a string."""
    hs = hmac.new(key, counter.to_bytes(8, "big"), digest).digest()
    return str(truncate(hs) % 10**digits).zfill(digits)


def time_step(unix_time, period=30, t0=0):
    """T = floor((unix_time - T0) / X) (RFC 6238, Section 4.2)."""
    return int((unix_time - t0) // period)


def totp(key, unix_time, digits=6, period=30, digest="sha1"):
    """TOTP = HOTP(K, T), with the time step as the counter."""
    return hotp(key, time_step(unix_time, period), digits, digest)


def verify(key, code, unix_time, window=1, last_step=None, digits=6):
    """Return the time step that code belongs to, or None.

    Accepts the steps from `window` before to `window` after the
    server's own step, but none at or before last_step, so that each
    code is used once (RFC 6238, Section 5.2).
    """
    now = time_step(unix_time)
    for step in range(now - window, now + window + 1):
        if last_step is not None and step <= last_step:
            continue
        if hmac.compare_digest(hotp(key, step, digits), code):
            return step
    return None


def figure1():
    """The code the phone shows, and the step the server accepts it at."""
    key = parse_otpauth(EXAMPLE_URI)["secret"]
    code = totp(key, PHONE_SHOWS.timestamp())
    return code, verify(key, code, SERVER_CHECKS.timestamp())


def figure3():
    """The steps, codes, and phones of Figure 3."""
    key = parse_otpauth(EXAMPLE_URI)["secret"]
    server = int(SERVER_TIME.timestamp())
    now = time_step(server)
    steps = {s - now: (s, hotp(key, s)) for s in range(now - 2, now + 3)}
    phones = {}
    for name, offset in PHONE_OFFSETS.items():
        code = totp(key, server + offset)
        phones[name] = (offset, code, verify(key, code, server))
    return server, steps, phones


if __name__ == "__main__":
    print("RFC 4226, Section 5.4")
    offset = RFC4226_HMAC[-1] & 0x0F
    p = RFC4226_HMAC[offset : offset + 4]
    dbc = truncate(RFC4226_HMAC)
    print(f"  offset {offset}, bytes {p.hex()}")
    print(f"  31-bit number {dbc}, code {dbc % 10**6:06d}")

    print("RFC 6238, Appendix B (SHA-1, 8 digits)")
    for t in [59, 1111111109, 1111111111, 1234567890, 2000000000]:
        print(f"  {t:>10}  T = {time_step(t):>8}  {totp(RFC_SECRET, t, 8)}")

    account = parse_otpauth(EXAMPLE_URI)
    print("Example URI")
    for name, value in account.items():
        print(f"  {name:<9} {value!r}")

    code, step = figure1()
    print(f"Figure 1: phone at {PHONE_SHOWS:%H:%M:%S} UTC shows {code}")
    print(f"  server at {SERVER_CHECKS:%H:%M:%S} UTC accepts it at {step}")

    server, steps, phones = figure3()
    print(f"Figure 3: server time {SERVER_TIME:%H:%M:%S} UTC = {server}")
    for d, (step, code) in steps.items():
        print(f"  T{d:+d}  step {step}  code {code}")
    for name, (offset, code, step) in phones.items():
        print(f"  {name} ({offset:+d} s) shows {code}: accepted at {step}")
