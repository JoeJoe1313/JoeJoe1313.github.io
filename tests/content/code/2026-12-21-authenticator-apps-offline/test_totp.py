"""Claims made in content/articles/2026-12-21-authenticator-apps-offline.md."""

import base64
import importlib
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.claim

ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code/2026-12-21-authenticator-apps-offline"


@pytest.fixture(scope="module")
def m():
    sys.path.insert(0, str(CODE))
    dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield importlib.import_module("totp")
    finally:
        sys.dont_write_bytecode = dont_write_bytecode
        sys.path.remove(str(CODE))
        sys.modules.pop("totp", None)


# HOTP


def test_section_5_4_example_truncates_to_872921(m):
    hs = m.RFC4226_HMAC

    offset = hs[-1] & 0x0F
    number = m.truncate(hs)

    assert offset == 10
    assert hs[offset : offset + 4].hex() == "50ef7f19"
    assert number == 0x50EF7F19 == 1357872921
    assert number % 10**6 == 872921


def test_truncation_drops_the_top_bit(m):
    hs = bytes.fromhex("ff" * 19 + "00")

    assert m.truncate(hs) == 0x7FFFFFFF


RFC_4226_CODES = [
    "755224",
    "287082",
    "359152",
    "969429",
    "338314",
    "254676",
    "287922",
    "162583",
    "399871",
    "520489",
]


@pytest.mark.parametrize("counter", range(10), ids=lambda c: f"count {c}")
def test_hotp_matches_rfc_4226_appendix_d(m, counter):
    assert m.hotp(m.RFC_SECRET, counter) == RFC_4226_CODES[counter]


# TOTP


@pytest.mark.parametrize(
    "unix_time, step, code",
    [
        (59, 0x1, "94287082"),
        (1111111109, 0x23523EC, "07081804"),
        (1111111111, 0x23523ED, "14050471"),
        (1234567890, 0x273EF07, "89005924"),
        (2000000000, 0x3F940AA, "69279037"),
        (20000000000, 0x27BC86AA, "65353130"),
    ],
    ids=lambda v: str(v),
)
def test_totp_matches_rfc_6238_appendix_b(m, unix_time, step, code):
    assert m.time_step(unix_time) == step
    assert m.totp(m.RFC_SECRET, unix_time, digits=8) == code


@pytest.mark.parametrize(
    "unix_time, step", [(0, 0), (29, 0), (30, 1), (59, 1), (60, 2)]
)
def test_time_step_changes_every_30_seconds(m, unix_time, step):
    assert m.time_step(unix_time) == step


def test_a_code_stays_the_same_within_a_step(m):
    start = 30 * m.time_step(1797854410)

    codes = {m.totp(m.RFC_SECRET, t) for t in range(start, start + 30)}

    assert len(codes) == 1


# The otpauth URI


def test_example_uri_holds_the_80_bit_key_hello_deadbeef(m):
    account = m.parse_otpauth(m.EXAMPLE_URI)

    assert account["secret"] == b"Hello!\xde\xad\xbe\xef"
    assert len(account["secret"]) * 8 == 80
    assert account["label"] == "Example:alice@google.com"
    assert account["issuer"] == "Example"
    assert (account["algorithm"], account["digits"], account["period"]) == (
        "SHA1",
        6,
        30,
    )


@pytest.mark.parametrize(
    "uri, message",
    [
        ("https://example.com/?secret=JBSWY3DPEHPK3PXP", "not an otpauth URI"),
        ("otpauth://sms/x?secret=JBSWY3DPEHPK3PXP", "not an otpauth URI"),
        ("otpauth://totp/Example:alice?issuer=Example", "has no secret"),
    ],
    ids=["https", "unknown type", "no secret"],
)
def test_parse_rejects_bad_uris(m, uri, message):
    with pytest.raises(ValueError, match=message):
        m.parse_otpauth(uri)


def test_a_128_bit_secret_decodes_without_its_padding(m):
    key = bytes(range(16))
    secret = base64.b32encode(key).decode().rstrip("=")

    assert len(secret) == 26
    assert m.decode_secret(secret) == key


def test_secret_decodes_with_spaces_and_lowercase(m):
    assert m.decode_secret("jbsw y3dp ehpk 3pxp") == b"Hello!\xde\xad\xbe\xef"


# Figure 1: one login


def test_figure_1_code_is_accepted_in_the_same_step(m):
    code, step = m.figure1()

    assert code == "299962"
    assert step == 59928480
    assert m.time_step(m.PHONE_SHOWS.timestamp()) == step


# Figure 3: verification


def test_figure_3_server_time_and_codes(m):
    server, steps, _ = m.figure3()

    assert server == 1797854410
    assert {d: c for d, (_, c) in steps.items()} == {
        -2: "010297",
        -1: "640835",
        0: "299962",
        1: "551418",
        2: "559883",
    }
    assert steps[0][0] == 59928480


def test_phone_a_is_accepted_and_phone_b_is_rejected(m):
    _, steps, phones = m.figure3()

    assert phones["Phone A"] == (30, "551418", steps[1][0])
    assert phones["Phone B"] == (-50, "010297", None)


@pytest.mark.parametrize(
    "d, accepted", [(-2, False), (-1, True), (0, True), (1, True), (2, False)]
)
def test_window_accepts_one_step_on_each_side(m, d, accepted):
    server, steps, _ = m.figure3()
    key = m.decode_secret("JBSWY3DPEHPK3PXP")

    step = m.verify(key, steps[d][1], server)

    assert (step is not None) == accepted


@pytest.mark.parametrize(
    "offset, accepted",
    [
        (-30, "always"),
        (-1, "always"),
        (1, "always"),
        (30, "always"),
        (-50, "sometimes"),
        (45, "sometimes"),
        (-60, "never"),
        (60, "never"),
        (-89, "never"),
    ],
)
def test_one_step_each_way_tolerates_30_s_always_and_60_s_never(m, offset, accepted):
    key = m.decode_secret("JBSWY3DPEHPK3PXP")
    start = 30 * m.time_step(m.SERVER_TIME.timestamp())

    results = {
        m.verify(key, m.totp(key, s + offset), s) is not None
        for s in range(start, start + 30)
    }

    expected = {"always": {True}, "sometimes": {True, False}, "never": {False}}
    assert results == expected[accepted]


def test_a_code_is_accepted_only_once(m):
    server, steps, _ = m.figure3()
    key = m.decode_secret("JBSWY3DPEHPK3PXP")
    code = steps[0][1]

    first = m.verify(key, code, server)
    again = m.verify(key, code, server + 5, last_step=first)

    assert first == steps[0][0]
    assert again is None


@pytest.mark.parametrize("length", [1, 2, 5], ids=lambda n: f"{n} digits")
def test_a_shortened_code_is_rejected(m, length):
    server, steps, _ = m.figure3()
    key = m.decode_secret("JBSWY3DPEHPK3PXP")

    assert m.verify(key, steps[0][1][-length:], server) is None


def test_a_wrong_code_is_rejected(m):
    server, _, _ = m.figure3()
    key = m.decode_secret("JBSWY3DPEHPK3PXP")

    assert m.verify(key, "000000", server) is None
