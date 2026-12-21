---
Title: Why Authenticator Apps Work Offline
Date: 2026-12-21 09:00
Category: Computer Science
Tags: cs, security, python
Slug: authenticator-apps-offline
Status: published
---

[TOC]

Once an authenticator app has been set up for an account, it keeps showing valid six-digit codes in airplane mode, in a tunnel, or on a phone without a SIM card. The [help page of Google Authenticator](https://support.google.com/accounts/answer/1066447) even says so: "You can still generate codes without an internet connection or mobile service." The reason is that the code is never sent to the phone. The app and the server each compute it on their own, from a secret they shared once, at setup, and from the current time.

In this post we are going to follow a code from the QR code that sets up the app to the moment the server accepts it. We build the two algorithms behind it, **HOTP** and **TOTP**, from the RFCs that define them, in a few lines of standard-library Python, and check them against the test values in those RFCs. Then we look at what the server does when the phone's clock is wrong, at what does need a connection, and at what this design costs.

!!! note
    The code was run with Python 3.12 and only the standard library, except for the cross-check with [pyotp](https://pypi.org/project/pyotp/) 2.12.5. The whole file is shown at the end of the section on the server.

# What Crosses the Network

Let's start with the whole picture, in **Figure 1**. There are three parties: the server of the site we log in to, the browser on our laptop, and the authenticator app on our phone.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-authenticator-apps-offline/setup-and-login.svg" width="760" height="440" class="zoomable" style="display: block; margin: 0 auto" alt="Two rows of three boxes: the server, the laptop browser, and the authenticator app. At setup, the server sends a page with a QR code holding the secret K over the internet to the browser, and the phone's camera reads it off the screen. At every login, the app combines K with the phone's clock, 12:00:12, into the code 299962; the person types it into the browser, which sends it over the internet to the server; the server combines K with its own clock, 12:00:20, gets the same code, and signs the person in. No line connects the phone and the server.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> What crosses the network at setup and at every login</figcaption>
</figure>

At setup, the server creates a random **secret key** $K$ for our account and keeps a copy. The setup page shows $K$ as a QR code, and the phone's camera reads it off the screen. The app saves $K$, and that is the last time anything about this account reaches the phone.

At every login, the app combines $K$ with the current time from the phone's clock and shows a code. We read the code and type it into the login form, and the browser sends it to the server. The server combines its own copy of $K$ with its own clock, and if it gets the same code, we are in. In **Figure 1**, the phone shows `299962` at 12:00:12 UTC, and the server, checking it eight seconds later, computes `299962` as well.

There is no line between the phone and the server in either row of **Figure 1**. The two things the app needs, the key and the time, are both on the phone already: the key since setup, and the time on its clock. The only thing that carries the code to the server is us.

# The Setup: A Secret in a QR Code

The QR code holds a URI in the format that Google's original authenticator project documented as the [Key Uri Format](https://github.com/google/google-authenticator/wiki/Key-Uri-Format). Here is the example from that page, split in two to fit:

```text
otpauth://totp/Example:alice@google.com
    ?secret=JBSWY3DPEHPK3PXP&issuer=Example
```

Its parts are:

- **Type**: `totp`, a code based on time. The other type is `hotp`, a code based on a counter.
- **Label**: `Example:alice@google.com`, which the app shows so that we can tell our accounts apart.
- **`secret`**: the key $K$, in Base32.
- **`issuer`**: the name of the service, again for display.
- **`algorithm`**, **`digits`**, and **`period`**: optional, with the defaults SHA1, 6, and 30 seconds.

What the URI doesn't have is just as telling: there is no server address and no URL to call back. The app couldn't contact the server even if it wanted to, because it doesn't know where the server is. The issuer is only a name.

The secret is in **Base32** ([RFC 4648, Section 6](https://www.rfc-editor.org/rfc/rfc4648.html#section-6)), which writes 5 bits per character, with the letters A to Z and the digits 2 to 7. It is case-insensitive, which makes it easy to type by hand when a setup page shows the key as text instead of a QR code. The Key Uri Format leaves out the `=` padding at the end, so we add it back before decoding:

```python
def decode_secret(secret):
    """Decode a Base32 secret, with or without padding and spaces."""
    s = secret.replace(" ", "").upper()
    return base64.b32decode(s + "=" * (-len(s) % 8))
```

Next, we read the URI with `urllib.parse`, and fill in the defaults:

```python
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
```

Let's read the example:

```python
from totp import EXAMPLE_URI, parse_otpauth

account = parse_otpauth(EXAMPLE_URI)
for name, value in account.items():
    print(f"{name:<9} {value!r}")
```

would result in:

```
type      'totp'
label     'Example:alice@google.com'
issuer    'Example'
secret    b'Hello!\xde\xad\xbe\xef'
algorithm 'SHA1'
digits    6
period    30
```

The key of the example is only ten bytes: the text `Hello!` followed by the bytes `de ad be ef`, as the Key Uri Format page also points out. That is 80 bits, fine for an example, but [Section 4 of RFC 4226](https://www.rfc-editor.org/rfc/rfc4226.html#section-4) requires at least 128 bits and recommends 160.

Because the QR code contains the key itself, anyone who sees it, in a screenshot or over our shoulder, can make the same codes as our phone, for as long as the key is in use. It deserves the same care as a password.

# HOTP: A Counter Turned into Six Digits

The codes come from **HOTP**, the HMAC-based one-time password algorithm of [RFC 4226](https://www.rfc-editor.org/rfc/rfc4226.html), from 2005. It turns the key $K$ and a counter $C$ into a short number:

$$\label{eq:1}
\mathrm{HOTP}(K, C) = \mathrm{DT}\big(\mathrm{HMAC}(K, C)\big) \bmod 10^{d}, \tag{1}
$$

where $C$ is written as 8 bytes, the most significant first, $d$ is the number of digits, usually 6, HMAC uses SHA-1, and $\mathrm{DT}$ is the dynamic truncation that we are going to see below.

**HMAC** ([RFC 2104](https://www.rfc-editor.org/rfc/rfc2104.html)) is a hash with a key: whoever has the key can compute it, and to everybody else the output looks random. HMAC-SHA-1 gives 20 bytes. [Section 6](https://www.rfc-editor.org/rfc/rfc4226.html#section-6) of RFC 4226 concludes that an attacker who collects many codes "will not have a significant advantage over a random guess", so the codes on our screen don't give away $K$.

!!! note
    RFC 4226 was written in 2005, when attacks on SHA-1 were starting to appear. [Appendix B.2](https://www.rfc-editor.org/rfc/rfc4226.html#appendix-B.2) explains why they matter less here: HMAC is not a hash function, and it "was designed so that collisions in the hash function (here SHA-1) do not yield forgeries for HMAC". The later TOTP standard also allows HMAC-SHA-256 and HMAC-SHA-512.

Twenty bytes are too many to type, so the **dynamic truncation** of [Section 5.3](https://www.rfc-editor.org/rfc/rfc4226.html#section-5.3) picks four of them:

1. Take the low 4 bits of the last byte. They are a number from 0 to 15, the **offset**.
2. Take the 4 bytes that start at the offset, and read them as an integer, the most significant byte first.
3. Clear the top bit of that integer, which leaves a 31-bit number. The RFC does this to avoid any confusion between signed and unsigned arithmetic on different processors.

Then $\eqref{eq:1}$ takes the number modulo $10^6$, which keeps its last six digits. **Figure 2** runs these steps on the example of [Section 5.4](https://www.rfc-editor.org/rfc/rfc4226.html#section-5.4) of the RFC, which gives the 20 bytes of an HMAC result, but not the key and counter behind them.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-authenticator-apps-offline/dynamic-truncation.svg" width="760" height="290" class="zoomable" style="display: block; margin: 0 auto" alt="The 20 bytes 1f 86 98 69 0e 02 ca 16 61 85 50 ef 7f 19 da 8e 94 5b 55 5a in a row, numbered 0 to 19. The last byte, 5a, is outlined, and an arrow labeled 'low 4 bits of 0x5a: 0xa = 10, so start at byte 10' runs from it to byte 10. Bytes 10 to 13, 50 ef 7f 19, are highlighted. Below, they become 0x50ef7f19 = 1357872921 after clearing the top bit, and modulo 1 000 000 the code 872921.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> Dynamic truncation of the HMAC-SHA-1 example in RFC 4226</figcaption>
</figure>

The last byte is `0x5a`, so the offset is `0xa`, which is 10, and bytes 10 to 13 are `50 ef 7f 19`. Their top bit is already 0, so clearing it changes nothing here, and the number `0x50ef7f19` = 1,357,872,921 ends in the code `872921`. The offset depends on the HMAC itself, so for each counter the four bytes come from a different place.

In Python, the truncation is two lines:

```python
def truncate(hs):
    """Dynamic truncation (RFC 4226, Section 5.3): 31 bits of hs."""
    offset = hs[-1] & 0x0F
    return int.from_bytes(hs[offset : offset + 4], "big") & 0x7FFFFFFF
```

and HOTP is $\eqref{eq:1}$, with `zfill` to keep leading zeros, since `012345` is a different code than `12345`:

```python
def hotp(key, counter, digits=6, digest="sha1"):
    """HOTP(K, C) = DT(HMAC(K, C)) mod 10^digits, as a string."""
    hs = hmac.new(key, counter.to_bytes(8, "big"), digest).digest()
    return str(truncate(hs) % 10**digits).zfill(digits)
```

Let's check the example of **Figure 2**:

```python
from totp import RFC4226_HMAC, truncate

hs = RFC4226_HMAC
offset = hs[-1] & 0x0F
print(offset, hs[offset : offset + 4].hex())
print(truncate(hs), truncate(hs) % 10**6)
```

which gives:

```
10 50ef7f19
1357872921 872921
```

[Appendix D](https://www.rfc-editor.org/rfc/rfc4226.html) of the RFC gives test values for the key `12345678901234567890`, the 20 ASCII digits. The first five counters:

```python
from totp import RFC_SECRET, hotp

print([hotp(RFC_SECRET, counter) for counter in range(5)])
```

give the values of its Table 2:

```
['755224', '287082', '359152', '969429', '338314']
```

# TOTP: The Clock as the Counter

HOTP needs a counter that the app and the server both keep and agree on. If we press "next code" on the phone without logging in, the two counters drift apart, and the server has to search ahead for a match. **TOTP**, the time-based variant of [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238.html) from 2011, replaces the counter with something the two sides already share: the time. [Section 4](https://www.rfc-editor.org/rfc/rfc6238.html#section-4) defines the counter as the number of whole time steps since a start time $T_0$:

$$\label{eq:2}
T = \left\lfloor \frac{t - T_0}{X} \right\rfloor, \qquad \mathrm{TOTP}(K, t) = \mathrm{HOTP}(K, T), \tag{2}
$$

where $t$ is the current **Unix time**, the number of seconds since midnight UTC on 1 January 1970, $T_0 = 0$, and the time step $X$ is 30 seconds by default. So $T$ goes up by one every 30 seconds, and the code changes with it. Within a step, the code stays the same.

This is what makes the app work offline. The counter is never stored, sent, or synchronized: both sides read it off a clock.

In code, $\eqref{eq:2}$ is:

```python
def time_step(unix_time, period=30, t0=0):
    """T = floor((unix_time - T0) / X) (RFC 6238, Section 4.2)."""
    return int((unix_time - t0) // period)


def totp(key, unix_time, digits=6, period=30, digest="sha1"):
    """TOTP = HOTP(K, T), with the time step as the counter."""
    return hotp(key, time_step(unix_time, period), digits, digest)
```

[Appendix B](https://www.rfc-editor.org/rfc/rfc6238.html#appendix-B) of RFC 6238 lists 8-digit codes for the same test key at several times. Let's compute the SHA-1 ones:

```python
from totp import RFC_SECRET, time_step, totp

for t in [59, 1111111109, 1111111111, 1234567890, 2000000000]:
    print(f"{t:>10}  T = {time_step(t):>8}  {totp(RFC_SECRET, t, 8)}")
```

would result in:

```
        59  T =        1  94287082
1111111109  T = 37037036  07081804
1111111111  T = 37037037  14050471
1234567890  T = 41152263  89005924
2000000000  T = 66666666  69279037
```

The codes are the ones in the table of the RFC, and so are the steps, which the RFC gives in hexadecimal (`0x23523EC` is 37,037,036). The first two rows show how the step moves: 1111111109 and 1111111111 are two seconds apart, but on two sides of a step boundary, so their codes have nothing in common.

The app and the server don't have to run the same program, only the same algorithm. Let's check our code against pyotp, an independent implementation, at the moment of **Figure 1**:

```python
from datetime import datetime, timezone

import pyotp
from totp import decode_secret, totp

when = datetime(2026, 12, 21, 12, 0, 12, tzinfo=timezone.utc)
t = when.timestamp()
print(totp(decode_secret("JBSWY3DPEHPK3PXP"), t))
print(pyotp.TOTP("JBSWY3DPEHPK3PXP").at(t))
```

Both print the same code:

```
299962
299962
```

pyotp also prints a warning about our example key: "Loaded a 80-bit OTP secret. Use a secret of at least 128 bits." It is the requirement of RFC 4226 that we met above.

# Where the Time Comes From

The app reads the time from the phone's own clock, the one on the lock screen. Google Authenticator's help page says so too: since version 7.0, the app's own time correction setting is gone, and "the app now uses the time setting on your operating system". A phone sets its clock from the network when it can, but between updates the clock keeps running on its own, so in airplane mode it still knows the time, only without corrections.

Two things follow from $\eqref{eq:2}$:

- **Time zones don't matter**: $t$ is Unix time, counted in UTC. Flying to another time zone changes what the clock shows, but not $t$. What does matter is a clock set by hand to the right local time in the wrong time zone: it shows the right hour, but its UTC time is hours off. Google's help page asks for a time that is "synced and correct for your local time zone", which rules out exactly this case.
- **Drift adds up slowly**: a clock that is off by 20 parts per million, for example, gains or loses $20 \cdot 10^{-6} \cdot 86\,400 \approx 1.7$ seconds a day, and needs more than two weeks to be off by 30 seconds. At that rate, a weekend offline costs a few seconds.

How far off may the clock be? That is up to the server.

# What the Server Checks

The server has the same key and its own clock, so it can compute the code it expects. It can't simply compare the code with the one of its current step, though. We need a few seconds to type the code, the code may have been shown near the end of its step, and two clocks never agree exactly.

RFC 6238 handles this with a **window** of steps. [Section 5.2](https://www.rfc-editor.org/rfc/rfc6238.html#section-5.2) recommends allowing at most one step back for the delay of transmission, and [Section 6](https://www.rfc-editor.org/rfc/rfc6238.html#section-6) allows a limit both backward and forward for clock drift. A common choice is one step on each side: Google's [PAM module](https://github.com/google/google-authenticator-libpam), which adds these codes to logins on servers, over SSH for example, accepts "one previous code, the current code, the next code" by default. Our `verify` does the same:

```python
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
```

Three details are worth a closer look:

- **The number of digits is the server's**, not taken from the code. It is tempting to use `len(code)`, but then a one-digit guess would be compared with the code modulo 10, and be right one time in ten.
- **[`hmac.compare_digest`](https://docs.python.org/3/library/hmac.html#hmac.compare_digest)** doesn't stop at the first digit that differs, so the time of a reply doesn't tell an attacker how many digits were right.
- **`last_step`**: `verify` returns the step that the code belongs to, so that the server can remember it, and `last_step` refuses that step and every earlier one. Section 5.2 requires the first part: the verifier "MUST NOT accept the second attempt of the OTP after the successful validation has been issued for the first OTP". Refusing earlier steps too is stricter than the RFC.

**Figure 3** shows the window at 12:00:10, with the codes of our example key. The server is in step $T$, and accepts the codes of $T - 1$, $T$, and $T + 1$.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-12-21-authenticator-apps-offline/time-window.svg" width="760" height="260" class="zoomable" style="display: block; margin: 0 auto" alt="A time axis from 11:59:00 to 12:01:30 UTC, cut into five 30-second steps T − 2 to T + 2, with the codes 010297, 640835, 299962, 551418, and 559883. A bracket marks steps T − 1, T, and T + 1 as accepted by the server. The server's time, 12:00:10, is in step T. Phone A's clock reads 12:00:40, 30 seconds fast, in step T + 1: its code 551418 is accepted. Phone B's clock reads 11:59:20, 50 seconds slow, in step T − 2: its code 010297 is rejected.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 3.</strong> The codes the server accepts at 12:00:10, and two phones with wrong clocks</figcaption>
</figure>

Phone A's clock is 30 seconds fast. It reads 12:00:40, which is in step $T + 1$, and its code `551418` is accepted. Phone B's clock is 50 seconds slow. It reads 11:59:20, two steps back, and its code `010297` is rejected:

```python
from totp import SERVER_TIME, decode_secret, totp, verify

key = decode_secret("JBSWY3DPEHPK3PXP")
server = SERVER_TIME.timestamp()
for name, offset in {"Phone A": +30, "Phone B": -50}.items():
    code = totp(key, server + offset)
    print(name, code, verify(key, code, server))
```

would result in:

```
Phone A 551418 59928481
Phone B 010297 None
```

Whether a wrong clock is tolerated also depends on where in its step the server is. With one step on each side, a difference of up to 30 seconds is always accepted, and one of 60 seconds or more never is. In between, it depends: had the server checked at 12:00:25 instead, Phone B would have read 11:59:35, in step $T - 1$, and its code would have been accepted. This matches the PAM module's description of its default, which "allows for a time skew of up to 30 seconds".

A code is accepted only once. Let's log in with the code of step $T$, and then try it again five seconds later, still in the same step:

```python
from totp import SERVER_TIME, decode_secret, totp, verify

key = decode_secret("JBSWY3DPEHPK3PXP")
server = SERVER_TIME.timestamp()
code = totp(key, server)
step = verify(key, code, server)
print(code, step)
print(verify(key, code, server + 5, last_step=step))
```

The second attempt is refused:

```
299962 59928480
None
```

Finally, six digits are not many. With three codes accepted at a time, a random guess is right with probability $3/10^6$. Section 6 of RFC 4226 puts it in general as $s v / 10^d$, for $s$ accepted values and $v$ attempts. That is why the server has to limit the attempts, with a lockout or with growing delays ([Section 7.3](https://www.rfc-editor.org/rfc/rfc4226.html#section-7.3)).

The whole file, with every example of this post defined once:

{% include_code_collapsible 2026-12-21-authenticator-apps-offline/totp.py lang:python :hideall: %}

# What Does Need a Connection

Not everything an authenticator app does is offline. The difference is whether the phone computes something or receives it:

| Action | Phone online? | Why |
| --- | --- | --- |
| Scan the QR code at setup | No | The camera reads it off the laptop's screen |
| Show a code | No | It needs only $K$ and the phone's clock |
| Approve a sign-in prompt | Yes | The server sends the prompt to the phone |
| Receive a code by SMS | Mobile network | The server sends the code |
| Back up or sync the keys | Yes | The keys are copied to an account in the cloud |
| Correct a clock that has drifted | Usually | The phone sets its clock from the network |

Sign-in prompts, where the phone asks whether it is us and we tap a button, look similar but work the other way around: the server sends the question to the phone, so the phone has to be online. SMS codes are sent too, over the mobile network. Backups are different again. Google Authenticator, for example, can sync the keys to a Google Account so that they survive a lost phone, and its help page also describes how to use the app without one. Syncing needs a connection, and it means that the keys leave the phone, but showing the codes doesn't depend on it.

# What the Design Costs

Working offline comes from the shared key, and so do the weak points of TOTP:

- **The server keeps the key too**: whoever steals the keys from the server can make the codes of every user. [Section 5.1](https://www.rfc-editor.org/rfc/rfc6238.html#section-5.1) of RFC 6238 recommends storing them encrypted, and decrypting a key only to check a code. Passkeys avoid the problem with public-key cryptography, where the server keeps only a public key.
- **The code isn't tied to the site**: a fake login page can ask for our code and pass it on to the real site within the same 30 seconds. NIST's [SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html#verifimpers) says that authenticators whose output is typed in by hand, OTP authenticators included, "SHALL NOT be considered phishing-resistant because the manual entry does not bind the authenticator output to the specific session being authenticated".
- **The phone holds the only other copy**: without a backup, losing the phone means losing the codes. This is what the recovery codes that many sites hand out at setup are for.

# Conclusion

An authenticator app works offline because it never receives a code: it computes one. The QR code at setup gives the app and the server the same secret, and from then on each of them turns the secret and the current time into the same six digits, with an HMAC, a dynamic truncation, and a clock that ticks every 30 seconds. The only thing that has to travel is the code, and we carry it ourselves.
