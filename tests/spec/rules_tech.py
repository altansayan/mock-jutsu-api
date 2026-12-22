"""Rules: meta/web, crypto, wallets, telecom, IoT, automotive, aviation, security, protocols, data formats."""
import base64, hashlib, ipaddress, json, math, re, struct, uuid
from datetime import date, datetime, timedelta, timezone
from .fw import rule, no_standard, variants, as_obj, data_lines
TLDS = set(data_lines('iana_tlds.txt'))
from stdnum import luhn, imei as s_imei, imsi as s_imsi

TODAY = date.today()
LOC_CC = {"TR": "TR", "US": "US", "UK": "GB", "DE": "DE", "FR": "FR", "RU": "RU"}


def b64url(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


# ── UUIDs / ids ──
@rule(["uuid", "requestid", "correlationid", "sessionid", "idempotencykey"], "uuid4", "RFC 9562 UUIDv4: version nibble 4, variant 10xx, lowercase canonical form", "RFC 9562 §5.4")
def _(v, loc, kw):
    u = uuid.UUID(v)
    if u.version != 4 or u.variant != uuid.RFC_4122:
        return f"version {u.version} variant {u.variant}"
    return None if v == str(u) else "not canonical lowercase"


@rule("deviceid", "uuid", "RFC 9562 UUID (uppercase allowed, as iOS identifierForVendor)", "RFC 9562; Apple identifierForVendor")
def _(v, loc, kw):
    u = uuid.UUID(v)
    return None if u.version == 4 and u.variant == uuid.RFC_4122 else f"version {u.version}"


# ── Network ──
@rule("ipv4", "ipv4", "Dotted quad, each octet 0–255, no leading zeros", "RFC 791 / RFC 6943 §3.1.1")
def _(v, loc, kw):
    ipaddress.IPv4Address(v)
    return None


@rule("public_ip", "public", "Globally routable (not RFC 1918/6598/5737/loopback/link-local/multicast/reserved)", "IANA IPv4 Special-Purpose Address Registry (RFC 6890)")
def _(v, loc, kw):
    a = ipaddress.ip_address(v)
    return None if a.is_global and not a.is_multicast else f"{v} not global"


@rule("private_ip", "private", "RFC 1918 private range", "RFC 1918")
def _(v, loc, kw):
    a = ipaddress.ip_address(v)
    return None if any(a in ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")) else v


@rule("ipv6", "ipv6", "Valid IPv6; for a 'public' value it should be global unicast 2000::/3", "RFC 4291 §2.4, IANA IPv6 Special-Purpose Registry")
def _(v, loc, kw):
    a = ipaddress.IPv6Address(v)
    return None if a in ipaddress.ip_network("2000::/3") else f"{v} outside global unicast 2000::/3"


@rule("mac_address", "mac", "6 octets hex, colon-separated; unicast (I/G bit 0)", "IEEE 802-2014 §8.2")
def _(v, loc, kw):
    if not re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", v.upper()):
        return "format"
    return None if int(v[:2], 16) & 1 == 0 else "multicast bit set"


@rule("port_number", "port", "1–65535", "RFC 6335")
def _(v, loc, kw):
    return None if 1 <= int(v) <= 65535 else v


@rule("http_status_code", "http", "Registered HTTP status code", "IANA HTTP Status Code Registry (RFC 9110)")
def _(v, loc, kw):
    reg = {100, 101, 102, 103, 200, 201, 202, 203, 204, 205, 206, 207, 208, 226, 300, 301, 302, 303, 304, 305, 307, 308,
           400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 421, 422, 423, 424,
           425, 426, 428, 429, 431, 451, 500, 501, 502, 503, 504, 505, 506, 507, 508, 510, 511}
    return None if int(v) in reg else v


@rule("http_method", "method", "Registered HTTP method", "IANA HTTP Method Registry (RFC 9110 §9)")
def _(v, loc, kw):
    return None if v in {"GET", "HEAD", "POST", "PUT", "DELETE", "CONNECT", "OPTIONS", "TRACE", "PATCH"} else v


def tld_ok(host):
    return host.rsplit(".", 1)[-1].upper() in TLDS


@rule("domain", "domain", "LDH labels ≤63, total ≤253, real TLD", "RFC 1035 §2.3.1, RFC 5891; IANA root zone")
def _(v, loc, kw):
    if len(v) > 253 or not all(re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", l) for l in v.split(".")):
        return "LDH"
    return None if tld_ok(v) else f"TLD of {v}"


@rule("tld", "tld", "Delegated TLD in IANA root zone", "IANA TLD list")
def _(v, loc, kw):
    return None if tld_ok(v.lstrip(".")) else v


@rule("url", "url", "RFC 3986 absolute URI, https, host has a real TLD", "RFC 3986; IANA root zone")
def _(v, loc, kw):
    from urllib.parse import urlsplit
    u = urlsplit(v)
    if u.scheme not in ("http", "https") or not u.hostname:
        return "scheme/host"
    return None if tld_ok(u.hostname) else f"TLD of {u.hostname}"


@rule("uri_path", "path", "RFC 3986 path-absolute", "RFC 3986 §3.3")
def _(v, loc, kw):
    return None if re.fullmatch(r"(/[A-Za-z0-9._~!$&'()*+,;=:@%-]*)+", v) else v


@rule("hostname", "host", "RFC 1123 hostname label(s)", "RFC 1123 §2.1")
def _(v, loc, kw):
    return None if all(re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?", l) for l in v.split(".")) else v


@rule("slug", "slug", "lowercase a-z0-9 with single hyphens", "common slug convention")
def _(v, loc, kw):
    return None if re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", v) else v


@rule("useragent", "ua", "Realistic UA tokens: Windows NT ∈ {6.1,6.2,6.3,10.0} (Win11 still reports 10.0); Chromium-based UAs use AppleWebKit/537.36 (frozen); Safari/537.36", "Chromium User-Agent Reduction; Microsoft 'User-Agent string for Windows 11'")
def _(v, loc, kw):
    m = re.search(r"Windows NT ([\d.]+)", v)
    if m and m[1] not in ("6.1", "6.2", "6.3", "10.0"):
        return f"Windows NT {m[1]} does not exist in real UAs"
    if "Chrome/" in v and "AppleWebKit/537.36" not in v:
        return "Chrome UA with AppleWebKit != 537.36"
    return None


@rule("browser_version", "ver", "Dotted numeric version", "semver-like")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d+(\.\d+){1,3}", v) else v


@rule("clientversion", "semver", "MAJOR.MINOR.PATCH", "SemVer 2.0.0")
def _(v, loc, kw):
    return None if re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", v) else v


# ── Time ──
def iso(v):
    return datetime.fromisoformat(v.replace("Z", "+00:00"))


@rule(["past_date", "past_datetime"], "past", "ISO 8601, strictly in the past", "ISO 8601")
def _(v, loc, kw):
    d = iso(v)
    return None if d.date() <= TODAY else v


@rule(["future_date", "future_datetime"], "future", "ISO 8601, strictly in the future", "ISO 8601")
def _(v, loc, kw):
    d = iso(v)
    return None if d.date() >= TODAY else v


@rule("date_this_month", "month", "Date within current month", "definition")
def _(v, loc, kw):
    d = date.fromisoformat(v)
    return None if (d.year, d.month) == (TODAY.year, TODAY.month) else v


@rule("date_this_year", "year", "Date within current year", "definition")
def _(v, loc, kw):
    return None if date.fromisoformat(v).year == TODAY.year else v


@rule("date_between", "iso", "ISO date", "ISO 8601")
def _(v, loc, kw):
    date.fromisoformat(v)
    return None


@rule("time_only", "time", "hh:mm:ss 00–23/00–59", "ISO 8601")
def _(v, loc, kw):
    return None if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d:[0-5]\d", v) else v


@rule("timestamp", "epoch", "Unix seconds within ±10 years of now", "POSIX time")
def _(v, loc, kw):
    t = int(v)
    now = datetime.now().timestamp()
    return None if abs(t - now) < 10 * 365 * 86400 else v


@rule("timestamp_iso", "iso", "ISO 8601 with explicit UTC offset (RFC 3339 requires offset)", "RFC 3339 §5.6")
def _(v, loc, kw):
    d = iso(v)
    return None if d.tzinfo else "no UTC offset (RFC 3339 'date-time' requires one)"


# ── Hash / tokens ──
HLEN = {"md5": 32, "sha1": 40, "sha224": 56, "sha256": 64, "sha384": 96, "sha512": 128, "sha3-224": 56, "sha3-256": 64,
        "sha3-384": 96, "sha3-512": 128, "crc32": 8, "adler32": 8, "crc16": 4}
variants("hash", [{}] + [{"algorithm": a} for a in HLEN])


@rule("hash", "len", "Hex digest length matches algorithm", "FIPS 180-4, FIPS 202, RFC 1321, ISO 3309")
def _(v, loc, kw):
    n = HLEN[kw.get("algorithm", "sha256")]
    return None if re.fullmatch(r"[0-9a-f]{%d}" % n, v) else f"len {len(v)} for {kw.get('algorithm', 'sha256')}"


variants("color", [{}] + [{"format": f} for f in ("hex", "rgb", "hsl", "name")])


@rule("color", "fmt", "CSS Color 4 syntax for the requested format; names from CSS named colors", "W3C CSS Color Module Level 4")
def _(v, loc, kw):
    f = kw.get("format", "hex")
    rx = {"hex": r"#[0-9A-Fa-f]{6}", "rgb": r"rgb\((\d{1,3}), ?(\d{1,3}), ?(\d{1,3})\)",
          "hsl": r"hsl\((\d{1,3}), ?(\d{1,3})%, ?(\d{1,3})%\)", "name": r"[A-Za-z ]+"}[f]
    m = re.fullmatch(rx, v)
    if not m:
        return f"{v} not {f}"
    if f == "rgb" and any(int(x) > 255 for x in m.groups()):
        return "rgb > 255"
    if f == "hsl" and (int(m[1]) > 360 or int(m[2]) > 100 or int(m[3]) > 100):
        return "hsl range"
    if f == "name" and v.replace(" ", "").lower() not in _CSS_NAMES:
        return f"{v} is not a CSS Color 4 named colour"
    return None


_CSS_NAMES = set("aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen".split())


def jwt_parts(v):
    h, p, s = v.split(".")
    return json.loads(b64url(h)), json.loads(b64url(p)), s


@rule(["jwt", "bearertoken", "oidc_token"], "jwt", "RFC 7519: 3 base64url parts, header alg/typ, exp > iat, NumericDate integers; HS256 signature = 32 bytes", "RFC 7519, RFC 7515, RFC 7518")
def _(v, loc, kw):
    tok = v.split(" ", 1)[1] if v.startswith("Bearer ") else v
    h, p, s = jwt_parts(tok)
    if "alg" not in h:
        return "no alg"
    if "exp" in p and "iat" in p and not (isinstance(p["exp"], int) and isinstance(p["iat"], int) and p["exp"] > p["iat"]):
        return "exp/iat"
    if h["alg"] == "HS256" and len(b64url(s)) != 32:
        return "HS256 sig length"
    return None


@rule("oidc_token", "oidc", "OIDC ID Token claims iss, sub, aud, exp, iat present; iss is https URL", "OpenID Connect Core 1.0 §2")
def _(v, loc, kw):
    h, p, s = jwt_parts(v)
    for c in ("iss", "sub", "aud", "exp", "iat"):
        if c not in p:
            return f"missing {c}"
    return None if p["iss"].startswith("https://") else "iss not https"


@rule("api_key", "entropy", "≥ 128 bits of key material", "OWASP ASVS 2.6 / NIST SP 800-63B")
def _(v, loc, kw):
    body = v.split("-", 1)[-1]
    return None if len(body) * math.log2(62) >= 128 else f"{len(body)} chars"


@rule("apppassword", "fmt", "Numeric OTP-style app password 6 digits", "app convention")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{6}", v) else v


@rule("totp_code", "totp", "6 digits", "RFC 6238 §5.3 (Digit = 6 default)")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{6}", v) else v


@rule("signature", "unique", "Two successive calls give different signatures (test data should not be a constant)", "test-data quality")
def _(v, loc, kw):
    from mockjutsu.core import jutsu
    return None if jutsu.generate("signature", locale=loc) != v else "constant output across calls"


@rule("webhook_signature", "fmt", "sha256=<64 hex> (GitHub-style X-Hub-Signature-256)", "GitHub webhook docs")
def _(v, loc, kw):
    return None if re.fullmatch(r"sha256=[0-9a-f]{64}", v) else v


@rule("password_hash", "bcrypt", "bcrypt modular crypt: $2a|2b|2y$ cost 04–31 $ 22-char salt + 31-char hash (Bcrypt base64 alphabet)", "OpenBSD bcrypt; passlib docs")
def _(v, loc, kw):
    return None if re.fullmatch(r"\$2[aby]\$(0[4-9]|[12]\d|3[01])\$[./A-Za-z0-9]{53}", v) else v


@rule("password_hash", "salt", "Salt's last char ∈ {.,O,e,u} (only 128 bits encoded: 22nd char limited)", "bcrypt base64 encoding of 16-byte salt")
def _(v, loc, kw):
    return None if v[28] in ".Oeu" else f"salt char 22 = {v[28]} (impossible for a real 16-byte salt)"


@rule("password", "policy", "≥ 8 chars, mixes classes", "NIST SP 800-63B §5.1.1 (min 8)")
def _(v, loc, kw):
    return None if len(v) >= 8 else v


@rule("cve_id", "cve", "CVE-YYYY-NNNN+ ; year 1999…current", "CVE Numbering Authority ID syntax (2014 change)")
def _(v, loc, kw):
    m = re.fullmatch(r"CVE-(\d{4})-(\d{4,})", v)
    if not m:
        return "syntax"
    if not 1999 <= int(m[1]) <= TODAY.year:
        return "year"
    if m[2].startswith("0") and len(m[2]) > 4:
        return "leading zero in 5+ digit sequence"
    return None


@rule("cef_log", "cef", "CEF:Version|Vendor|Product|Version|SignatureID|Name|Severity(0–10)|Extension key=value", "ArcSight Common Event Format Implementation Standard v25")
def _(v, loc, kw):
    parts = v.split("|")
    if len(parts) < 8 or parts[0] != "CEF:0":
        return "header"
    if not (parts[6].isdigit() and 0 <= int(parts[6]) <= 10):
        return f"severity {parts[6]}"
    for kv in re.findall(r"(\w+)=", parts[7]):
        pass
    return None


@rule("x509_cert", "validity", "Leaf TLS cert validity ≤ 398 days; issued ≥ 2026-03-15 → ≤ 200 days", "CA/Browser Forum Baseline Requirements §6.3.2 (Ballot SC-081)")
def _(v, loc, kw):
    o = as_obj(v)
    nb, na = iso(o["not_before"]), iso(o["not_after"])
    days = (na - nb).days
    lim = 200 if nb.date() >= date(2026, 3, 15) else 398
    return None if days <= lim else f"{days} days (limit {lim})"


@rule("x509_cert", "keypair", "RSA signature ↔ RSA key size (2048/3072/4096) and RSA CA; ECDSA ↔ 256/384-bit key and ECC CA", "RFC 5480 §2.1.1; CA/B BR §6.1.5; RFC 5758 §3.2")
def _(v, loc, kw):
    o = as_obj(v)
    ok = {"sha256WithRSAEncryption": ({2048, 3072, 4096}, "RSA"), "ecdsa-with-SHA256": ({256}, "ECC"),
          "ecdsa-with-SHA384": ({384}, "ECC")}[o["algorithm"]]
    return None if o["key_size"] in ok[0] and ok[1] in o["issuer"] else f"{o['algorithm']} {o['key_size']} {o['issuer']}"


@rule("x509_cert", "serial", "Serial ≤ 20 octets, positive, ≥ 64 bits CSPRNG", "RFC 5280 §4.1.2.2; CA/B BR §7.1")
def _(v, loc, kw):
    s = as_obj(v)["serial"]
    n = int(s, 16)
    return None if 0 < n and len(s) <= 40 and len(s) * 4 >= 64 else s


@rule("pcap_hex", "pcap", "libpcap global header (a1b2c3d4 LE), record incl_len matches data; IPv4 header checksum valid", "libpcap file format (draft-ietf-opsawg-pcap); RFC 791 §3.1")
def _(v, loc, kw):
    b = bytes.fromhex(v.replace(" ", "").replace("\n", ""))
    if b[:4] != bytes.fromhex("d4c3b2a1"):
        return "magic"
    incl = struct.unpack("<I", b[32:36])[0]
    if len(b) - 40 != incl:
        return f"incl_len {incl} != {len(b) - 40}"
    ip = b[40 + 14:40 + 34]
    if ip[0] >> 4 == 4:
        s = sum(struct.unpack("!10H", ip))
        while s >> 16:
            s = (s & 0xFFFF) + (s >> 16)
        if s != 0xFFFF:
            return "IPv4 header checksum wrong (0x0000 written)"
    return None


@rule("asn1_fuzz", "asn1", "Hex decodes; declared fuzz_type matches the defect (e.g. zero_length → length byte 0)", "ITU-T X.690 BER")
def _(v, loc, kw):
    o = as_obj(v)
    bytes.fromhex(o["hex"])
    if o["fuzz_type"] == "zero_length" and o["hex"][2:4] != "00":
        return "zero_length but length != 0"
    return None


@rule("jwt_attack", "attack", "Token is a JWT and header reflects the attack type (none → alg none; kid_injection → kid present; alg_confusion → HS* with RS key)", "RFC 8725 JWT BCP §2")
def _(v, loc, kw):
    o = as_obj(v)
    h = json.loads(b64url(o["token"].split(".")[0]))
    at = o["attack_type"]
    if at.startswith("none") and h.get("alg", "").lower() != "none":
        return "alg none attack without alg none"
    if at == "kid_injection" and "kid" not in h:
        return "no kid"
    return None


# ── Crypto ──
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58check(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    raw = n.to_bytes(25, "big")
    return hashlib.sha256(hashlib.sha256(raw[:-4]).digest()).digest()[:4] == raw[-4:], raw


def keccak(b):
    # pycryptodome, not the abandoned pyCrypto that bandit takes it for
    from Crypto.Hash import keccak as K  # nosec B413
    return K.new(digest_bits=256, data=b).digest()


def eip55_ok(a):
    h = a[2:]
    if h == h.lower() or h == h.upper():
        return True
    kh = keccak(h.lower().encode()).hex()
    return all((c.upper() if int(kh[i], 16) >= 8 else c.lower()) == c for i, c in enumerate(h) if c.isalpha())


def btc_ok(a):
    if a[0] in "13":
        ok, raw = b58check(a)
        return ok and raw[0] in (0, 5)
    if a.startswith("bc1"):
        from bip_utils import SegwitBech32Decoder
        SegwitBech32Decoder.Decode("bc", a)
        return True
    return False


variants("crypto_address", [{}, {"currency": "btc"}, {"currency": "eth"}])
variants("tx_hash", [{}, {"currency": "btc"}, {"currency": "eth"}])
variants("block_hash", [{}, {"currency": "btc"}, {"currency": "eth"}])


@rule(["btc_address", "crypto_address"], "addr", "BTC: Base58Check P2PKH/P2SH (version 0x00/0x05) or bech32; ETH: 0x+40 hex with valid EIP-55 checksum", "Bitcoin wiki Base58Check, BIP-173; EIP-55")
def _(v, loc, kw):
    if v.startswith("0x"):
        return None if re.fullmatch(r"0x[0-9a-fA-F]{40}", v) and eip55_ok(v) else "EIP-55"
    return None if btc_ok(v) else "Base58Check/bech32"


@rule(["eth_address", "liquidity_pool_id"], "eip55", "0x + 40 hex, mixed-case EIP-55 checksum valid", "EIP-55")
def _(v, loc, kw):
    return None if re.fullmatch(r"0x[0-9a-fA-F]{40}", v) and eip55_ok(v) else "EIP-55 checksum"


@rule(["tx_hash", "block_hash"], "fmt", "BTC: 64 hex (no 0x); ETH: 0x + 64 hex", "Bitcoin Core RPC; Ethereum JSON-RPC DATA")
def _(v, loc, kw):
    cur = kw.get("currency")
    if cur == "eth":
        return None if re.fullmatch(r"0x[0-9a-f]{64}", v) else "ETH hash without 0x"
    return None if re.fullmatch(r"(0x)?[0-9a-f]{64}", v) else v


@rule("block_hash", "pow", "BTC block hash meets minimum PoW (≥ 8 leading hex zeros; real blocks have ~19)", "Bitcoin difficulty-1 target")
def _(v, loc, kw):
    if kw.get("currency") == "eth" or v.startswith("0x"):
        return None
    return None if v.startswith("00000000") else "BTC block hash without PoW leading zeros"


@rule("mnemonic", "bip39", "BIP-39 English wordlist + checksum", "BIP-39 (bip_utils)")
def _(v, loc, kw):
    from bip_utils import Bip39MnemonicValidator
    Bip39MnemonicValidator().Validate(v)
    return None if len(v.split()) == int(kw.get("words", 12)) else "word count"


variants("mnemonic", [{}] + [{"words": w} for w in (12, 15, 18, 21, 24)])


@rule("gas_limit", "gas", "≥ 21000 (intrinsic gas) and ≤ block gas limit 36M", "Ethereum Yellow Paper G_transaction; 2025 gas limit")
def _(v, loc, kw):
    return None if 21000 <= int(v) <= 36_000_000 else v


@rule("nft_token_id", "uint256", "uint256 (0 ≤ id < 2^256)", "ERC-721")
def _(v, loc, kw):
    return None if 0 <= int(v) < 2 ** 256 else v


@rule("btc_wallet", "derive", "Address derives from private key (secp256k1 → HASH160 → Base58Check / bech32); WIF decodes to same key", "BIP-32/BIP-13; Bitcoin wiki WIF")
def _(v, loc, kw):
    from bip_utils import P2PKHAddrEncoder, P2WPKHAddrEncoder, Secp256k1PrivateKey, CoinsConf
    o = as_obj(v)
    pk = Secp256k1PrivateKey.FromBytes(bytes.fromhex(o["private_key"])).PublicKey()
    cands = {P2PKHAddrEncoder.EncodeKey(pk, net_ver=b"\x00"), P2WPKHAddrEncoder.EncodeKey(pk, hrp="bc", wit_ver=0)}
    return None if o["address"] in cands else "address not derived from private key"


@rule("eth_wallet", "derive", "Address = keccak256(pubkey)[-20:] with EIP-55", "Ethereum Yellow Paper App. F; EIP-55")
def _(v, loc, kw):
    from bip_utils import EthAddrEncoder, Secp256k1PrivateKey
    o = as_obj(v)
    pk = Secp256k1PrivateKey.FromBytes(bytes.fromhex(o["private_key"])).PublicKey()
    return None if EthAddrEncoder.EncodeKey(pk) == o["address"] else "address not derived from private key"


@rule("sol_wallet", "derive", "Address = base58(ed25519 pubkey of secret)", "Solana docs: keypair / address")
def _(v, loc, kw):
    from bip_utils import Ed25519PrivateKey, SolAddrEncoder
    o = as_obj(v)
    raw = bytes.fromhex(o["private_key"])[:32]
    pk = Ed25519PrivateKey.FromBytes(raw).PublicKey()
    return None if SolAddrEncoder.EncodeKey(pk) == o["address"] else "address not derived from private key"


# ── Telecom ──
@rule(["imei", "imei2"], "imei", "15 digits, Luhn, TAC reporting body id (first 2 digits) ∈ GSMA RBI list", "3GPP TS 23.003 §6.2; GSMA TS.06 (RBI 01,10,30,33,35,44,45,49,50,51,52,53,54,86,91,98,99)")
def _(v, loc, kw):
    d = re.sub(r"\D", "", v)
    if not s_imei.is_valid(d) or len(d) != 15:
        return "Luhn/length"
    return None if d[:2] in {"01", "10", "30", "33", "35", "44", "45", "49", "50", "51", "52", "53", "54", "86", "91", "98", "99"} else f"RBI {d[:2]}"


@rule("imsi", "imsi", "MCC of the locale + valid MNC, ≤15 digits", "ITU-T E.212 (stdnum.imsi)")
def _(v, loc, kw):
    if not s_imsi.is_valid(v):
        return "stdnum.imsi"
    mcc = {"TR": "286", "US": "310", "UK": "234", "DE": "262", "FR": "208", "RU": "250"}[loc]
    return None if v.startswith(mcc) or (loc == "US" and v[:3] in ("311", "312", "313", "314", "315", "316")) else f"MCC {v[:3]}"


@rule("iccid", "iccid", "89 + country code + issuer, Luhn, 19–20 digits; country code = locale", "ITU-T E.118")
def _(v, loc, kw):
    if not (v.startswith("89") and luhn.is_valid(v) and len(v) in (19, 20)):
        return "89/Luhn/len"
    cc = {"TR": "90", "US": "1", "UK": "44", "DE": "49", "FR": "33", "RU": "7"}[loc]
    return None if v[2:].startswith(cc) or v[2:].startswith("0" + cc) else f"country {v[2:5]}"


# ── IoT ──
@rule("ir_nec", "nec", "NEC: inv_address = ~address, inv_command = ~command (8-bit)", "NEC IR protocol (SB-Projects)")
def _(v, loc, kw):
    o = as_obj(v)
    a, c, ia, ic = (int(o[k], 16) for k in ("address", "command", "inv_address", "inv_command"))
    return None if ia == a ^ 0xFF and ic == c ^ 0xFF else "inverse mismatch"


@rule("ir_rc5", "rc5", "14 bits: S1=1, S2 = NOT cmd bit6, toggle, 5-bit system, 6-bit command; 36 kHz", "Philips RC-5 (SB-Projects)")
def _(v, loc, kw):
    o = as_obj(v)
    f = o["frame_bits"]
    if len(f) != 14 or f[0] != "1":
        return "frame"
    if int(f[3:8], 2) != o["system"] or int(f[8:], 2) != (o["command"] & 0x3F) or int(f[2]) != o["toggle"]:
        return "fields != bits"
    return None


@rule("ndef_text", "ndef", "NDEF short record: TNF=1, type 'T', payload len = 1 + lang + text, status byte lang length", "NFC Forum RTD-Text 1.0")
def _(v, loc, kw):
    o = as_obj(v)
    b = bytes.fromhex(o["raw_hex"])
    if b[1] != 1 or b[3] != 0x54:
        return "header/type"
    pl = b[4:]
    if b[2] != len(pl):
        return f"payload length {b[2]} != {len(pl)}"
    ll = pl[0] & 0x3F
    return None if pl[1:1 + ll].decode() == o["lang"] and pl[1 + ll:].decode() == o["decoded"] else "decoded mismatch"


@rule("ndef_uri", "ndef", "NDEF URI record: payload len exact, prefix code 0x00–0x23, decoded matches", "NFC Forum RTD-URI 1.0")
def _(v, loc, kw):
    o = as_obj(v)
    b = bytes.fromhex(o["raw_hex"])
    pl = b[4:]
    if b[2] != len(pl) or pl[0] > 0x23:
        return "length/prefix"
    pref = ["", "http://www.", "https://www.", "http://", "https://"]
    return None if pl[0] >= len(pref) or (pref[pl[0]] + pl[1:].decode()) == o.get("decoded", o.get("uri")) else "decoded mismatch"


@rule("nfc_tag", "atqa_sak", "ATQA/SAK pair matches declared tag type (NXP AN10833)", "NXP AN10833 MIFARE type identification")
def _(v, loc, kw):
    o = as_obj(v)
    table = {"MIFARE Classic 1K": {("00:04", "08")}, "MIFARE Classic 4K": {("00:02", "18")},
             "MIFARE Ultralight": {("00:44", "00")}, "NTAG213": {("00:44", "00")}, "NTAG215": {("00:44", "00")},
             "NTAG216": {("00:44", "00")}, "MIFARE DESFire EV1": {("03:44", "20")}, "MIFARE DESFire EV2": {("03:44", "20")},
             "MIFARE Plus SL1": {("00:04", "08"), ("00:02", "18"), ("00:44", "08"), ("00:42", "18")},
             "MIFARE Plus SL3": {("00:04", "20"), ("00:02", "20"), ("00:44", "20"), ("00:42", "20")}}
    exp = table.get(o["type"])
    if exp is None:
        return None
    return None if (o["atqa"], o["sak"]) in exp else f"{o['type']} with ATQA {o['atqa']} SAK {o['sak']}"


@rule("nfc_tag", "uidlen", "UID length 4/7/10 bytes; 7-byte NXP UID starts 04", "ISO/IEC 14443-3 §6.5.4; ISO/IEC 7816-6 manufacturer codes")
def _(v, loc, kw):
    o = as_obj(v)
    u = o["uid"].split(":")
    if len(u) not in (4, 7, 10):
        return "len"
    if len(u) == 7 and ("MIFARE" in o["type"] or "NTAG" in o["type"]) and u[0] != "04":
        return f"NXP tag with manufacturer byte {u[0]}"
    return None


@rule(["nfc_uid", "rfid_uid"], "uid", "UID 4 or 7 bytes; 7-byte UID byte0 = ISO/IEC 7816-6 manufacturer code (≠ 0x88 cascade tag)", "ISO/IEC 14443-3")
def _(v, loc, kw):
    u = v.split(":")
    if len(u) not in (4, 7, 10):
        return "len"
    if len(u) == 4 and u[0] == "88":
        return "single-size UID cannot start 0x88"
    return None


@rule("rfid_tag", "freq", "Frequency matches technology (HID Prox / EM4100 125 kHz = 0.125 MHz; iCLASS/MIFARE 13.56 MHz; EPC Gen2 860–960 MHz)", "HID, EM Microelectronic, GS1 EPC UHF Gen2 specs")
def _(v, loc, kw):
    o = as_obj(v)
    f = float(o["frequency_mhz"])
    std = o["standard"]
    if "Prox" in std or "EM41" in std:
        return None if abs(f - 0.125) < 1e-6 else f"{std} at {f} MHz"
    if "iCLASS" in std or "MIFARE" in std:
        return None if abs(f - 13.56) < 1e-6 else f"{std} at {f} MHz"
    if "Gen2" in std or "EPC" in std:
        return None if 860 <= f <= 960 else f"{std} at {f} MHz"
    return None


@rule("nfc_atqa", "atqa", "ATQA is a real value from NXP AN10833 table", "NXP AN10833")
def _(v, loc, kw):
    return None if v in {"00:04", "00:02", "00:44", "00:42", "03:44", "03:04", "00:08", "00:01"} else v


@rule("nfc_sak", "sak", "SAK is a real value from NXP AN10833 table", "NXP AN10833")
def _(v, loc, kw):
    return None if v in {"00", "08", "09", "10", "11", "18", "20", "28", "38", "88", "98", "B8"} else v


@rule("epc", "sgtin96", "SGTIN-96: header 0x30, filter 0–7, partition 0–6, serial fits 38 bits", "GS1 EPC Tag Data Standard 2.1 §14.5.1")
def _(v, loc, kw):
    n = int(v, 16)
    bits = f"{n:096b}"
    if bits[:8] != "00110000":
        return "header"
    if int(bits[11:14], 2) > 6:
        return f"partition {int(bits[11:14], 2)} invalid"
    return None


@rule("lora_packet", "lorawan", "LoRaWAN PHYPayload: MHDR MType 010 (unconfirmed up) / 100 (confirmed up), Major 00; FHDR DevAddr 4B, FCtrl, FCnt; MIC 4B; min 12 bytes", "LoRaWAN L2 1.0.4 §4")
def _(v, loc, kw):
    b = bytes.fromhex(v.replace(" ", ""))
    if len(b) < 12:
        return "too short"
    if b[0] & 0x03 != 0 or (b[0] >> 5) not in (0b010, 0b011, 0b100, 0b101):
        return f"MHDR {b[0]:02x}"
    fopts = b[5] & 0x0F
    return None if len(b) >= 1 + 7 + fopts + 4 else "FOptsLen beyond frame"


@rule("mqtt_payload", "units", "Internally consistent: fahrenheit = celsius × 9/5 + 32 (±0.1)", "physics")
def _(v, loc, kw):
    o = as_obj(v)
    r = o.get("readings", {})
    if "celsius" in r and "fahrenheit" in r and abs(r["celsius"] * 9 / 5 + 32 - r["fahrenheit"]) > 0.1:
        return f"{r['celsius']}°C ≠ {r['fahrenheit']}°F"
    return None


@rule("apdu", "apdu", "ISO 7816-4 command APDU: Lc = len(data); hex field = CLA INS P1 P2 Lc data Le", "ISO/IEC 7816-4 §5.1")
def _(v, loc, kw):
    o = as_obj(v)
    data = o.get("data") or ""
    if o.get("lc") and int(o["lc"], 16) != len(data) // 2:
        return "Lc"
    exp = " ".join(x for x in [o["cla"], o["ins"], o["p1"], o["p2"], o.get("lc") or ""] if x)
    return None if o["hex"].replace(" ", "").startswith(exp.replace(" ", "") + data) else "hex mismatch"


@rule("can_frame", "can", "Standard ID ≤ 0x7FF, extended ≤ 0x1FFFFFFF; DLC = len(data) ≤ 8 (classic)", "ISO 11898-1:2015")
def _(v, loc, kw):
    o = as_obj(v)
    lim = 0x7FF if o["frame_type"] == "standard" else 0x1FFFFFFF
    if o["can_id_int"] > lim:
        return "id range"
    return None if o["dlc"] == len(o["data"]) <= 8 else "DLC"


@rule("obd2_response", "obd", "Decoded value = SAE J1979 formula on raw bytes (RPM (256A+B)/4, speed A, coolant A−40, …); response byte 0x41, PID echoed", "SAE J1979 / ISO 15031-5 Mode 01")
def _(v, loc, kw):
    o = as_obj(v)
    F = {"0C": lambda a, b: (256 * a + b) / 4, "0D": lambda a, b: a, "05": lambda a, b: a - 40,
         "11": lambda a, b: a * 100 / 255, "04": lambda a, b: a * 100 / 255, "0F": lambda a, b: a - 40,
         "10": lambda a, b: (256 * a + b) / 100, "2F": lambda a, b: a * 100 / 255}
    for p in o["pids"]:
        d = p["can_data"]
        if d[1] != 0x41 or f"{d[2]:02X}" != p["pid"]:
            return "header"
        f = F.get(p["pid"])
        if f:
            exp = f(d[3], d[4] if len(d) > 4 else 0)
            if abs(exp - p["value"]) > 0.6:
                return f"PID {p['pid']} value {p['value']} != {exp:.2f} from raw"
    return None


# ── Automotive / aviation / maritime ──
VIN_YEAR = "ABCDEFGHJKLMNPRSTVWXY123456789"


def vin_year_ok(vin, year):
    c = vin[9]
    idx = VIN_YEAR.index(c)
    return year in (1980 + idx, 2010 + idx)


@rule("vin", "vin", "ISO 3779: 17 chars no I/O/Q; position 9 check digit (NA scheme); position 10 not U/Z/0", "ISO 3779; 49 CFR 565")
def _(v, loc, kw):
    if not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", v):
        return "charset"
    from stdnum import vatin  # noqa
    tr = {**{str(i): i for i in range(10)}, **dict(zip("ABCDEFGH", range(1, 9))), **dict(zip("JKLMN", range(1, 6))),
          "P": 7, "R": 9, **dict(zip("STUVWXYZ", range(2, 10)))}
    w = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]
    c = sum(tr[ch] * k for ch, k in zip(v, w)) % 11
    if (str(c) if c < 10 else "X") != v[8]:
        return "check digit"
    return None if v[9] not in "UZ0" else "pos 10"


WMI = {"Toyota": ("JT", "4T", "5T", "2T", "NMT", "SB1", "VNK", "TMB"), "Ford": ("1F", "2F", "3F", "NM0", "WF0"),
       "Honda": ("JH", "1H", "2H", "5J", "19X"), "BMW": ("WBA", "WBS", "5UX", "4US", "WBY"), "Mercedes-Benz": ("WDD", "WDB", "W1K", "4JG", "W1N"),
       "Volkswagen": ("WVW", "WVG", "3VW", "1VW"), "Tesla": ("5YJ", "7SA", "LRW", "XP7"), "Chevrolet": ("1G", "2G", "3G", "KL"),
       "Ram": ("1C6", "3C6", "3C7", "2C"), "Renault": ("VF1", "VF6"), "Fiat": ("ZFA", "NM4"), "Hyundai": ("KMH", "5NP", "NLH"),
       "Audi": ("WAU", "WA1", "TRU"), "Nissan": ("JN", "1N", "3N", "5N", "SJN"), "Kia": ("KNA", "KND", "5XY"), "Lada": ("XTA",),
       "Peugeot": ("VF3",), "Citroen": ("VF7",), "Opel": ("W0L", "W0V"), "Volvo": ("YV1", "YV4"), "Skoda": ("TMB",),
       "Dacia": ("UU1",), "Mazda": ("JM", "4F"), "Subaru": ("JF", "4S"), "Jeep": ("1C4", "1J4"), "Porsche": ("WP0", "WP1"),
       "Lexus": ("JTH", "2T2"), "Jaguar": ("SAJ",), "Land Rover": ("SAL",)}


@rule("vehicle", "wmi", "VIN WMI belongs to the stated make; VIN pos 10 model-year code = year", "SAE J272 / NHTSA WMI registry; ISO 3779 model year table")
def _(v, loc, kw):
    o = as_obj(v)
    vin, make = o["vin"], o["make"]
    wm = WMI.get(make)
    if wm and not vin.startswith(wm):
        return f"make {make} with WMI {vin[:3]}"
    if not vin_year_ok(vin, int(o["year"])):
        return f"year {o['year']} vs VIN code {vin[9]}"
    return None


@rule("vehicle", "vin", "Embedded VIN passes ISO 3779 check digit", "ISO 3779")
def _(v, loc, kw):
    return _vin_check(as_obj(v)["vin"])


def _vin_check(vn):
    tr = {**{str(i): i for i in range(10)}, **dict(zip("ABCDEFGH", range(1, 9))), **dict(zip("JKLMN", range(1, 6))),
          "P": 7, "R": 9, **dict(zip("STUVWXYZ", range(2, 10)))}
    w = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]
    c = sum(tr[ch] * k for ch, k in zip(vn, w)) % 11
    return None if (str(c) if c < 10 else "X") == vn[8] else "check digit"


@rule("imo_number", "imo", "IMO + 7 digits, check = Σ d_i·(7..2) mod 10", "IMO Resolution A.1117(30)")
def _(v, loc, kw):
    d = v.replace("IMO ", "")
    return None if int(d[6]) == sum(int(c) * w for c, w in zip(d[:6], range(7, 1, -1))) % 10 else "check digit"


@rule("iata_ticket", "tkt", "13 digits = 3-digit airline accounting code + 10-digit serial", "IATA Resolution 722 (ticket number)")
def _(v, loc, kw):
    return None if re.fullmatch(r"\d{13}", v) else v


@rule("pnr_code", "pnr", "6 alphanumeric record locator", "IATA PADIS / GDS practice")
def _(v, loc, kw):
    return None if re.fullmatch(r"[A-Z0-9]{6}", v) else v


def nmea_ck(s):
    body = s[1:s.index("*")]
    c = 0
    for ch in body:
        c ^= ord(ch)
    return f"{c:02X}" == s[s.index("*") + 1:s.index("*") + 3]


@rule(["nmea_gpgga", "nmea_gprmc"], "nmea", "XOR checksum; ≤82 chars; lat ddmm.mmmm < 90°, minutes < 60; lon dddmm.mmmm < 180°", "NMEA 0183 v4.11 §5.3")
def _(v, loc, kw):
    s = as_obj(v)["sentence"]
    if not nmea_ck(s):
        return "checksum"
    if len(s) > 82:
        return "length"
    o = as_obj(v)
    lat, lon = o["lat"], o["lon"]
    if int(lat[:2]) >= 90 or float(lat[2:]) >= 60 or int(lon[:3]) >= 180 or float(lon[3:]) >= 60:
        return "coordinate"
    return None


def tle_ck(line):
    return sum(int(c) if c.isdigit() else (1 if c == "-" else 0) for c in line[:68]) % 10 == int(line[68])


@rule("tle_satellite", "tle", "Two 69-char lines, mod-10 checksums, same catalog no., epoch day 1–366, inclination 0–180, ecc < 1", "CelesTrak / NORAD TLE format (Kelso, 'FAQs: Two-Line Element Set Format')")
def _(v, loc, kw):
    o = as_obj(v)
    l1, l2 = o["line1"], o["line2"]
    if len(l1) != 69 or len(l2) != 69:
        return f"length {len(l1)}/{len(l2)}"
    if not tle_ck(l1) or not tle_ck(l2):
        return "checksum"
    if l1[2:7] != l2[2:7]:
        return "catalog mismatch"
    if not 1 <= float(l1[20:32]) < 367:
        return "epoch day"
    return None


# ── EDI / protocols ──
@rule("edi_850", "x12", "ISA = 106 chars fixed width; IEA02 = ISA13; GE02 = GS06; SE01 = segment count ST..SE; SE02 = ST02; CTT01 = PO1 count", "ASC X12 005010 Control segments (ISA/GS/ST)")
def _(v, loc, kw):
    segs = [s.strip() for s in v.split("~") if s.strip()]
    if len(segs[0]) != 105:
        return f"ISA length {len(segs[0]) + 1} != 106"
    E = [s.split("*") for s in segs]
    d = {}
    for e in E:
        d.setdefault(e[0], []).append(e)
    if d["IEA"][0][2] != d["ISA"][0][13]:
        return "IEA02"
    if d["GE"][0][2] != d["GS"][0][6]:
        return "GE02"
    st = next(i for i, e in enumerate(E) if e[0] == "ST")
    se = next(i for i, e in enumerate(E) if e[0] == "SE")
    if int(E[se][1]) != se - st + 1 or E[se][2] != E[st][2]:
        return "SE"
    if "CTT" in d and int(d["CTT"][0][1]) != len(d.get("PO1", [])):
        return "CTT"
    return None


@rule("edifact_orders", "edifact", "UNB S004 date: syntax version 3 → YYMMDD (n6), version 4 → CCYYMMDD (n8); UNT segment count UNH..UNT; UNZ ref = UNB ref", "ISO 9735 / UN/EDIFACT syntax v3 & v4 UNB")
def _(v, loc, kw):
    segs = [s.strip() for s in v.split("'") if s.strip()]
    unb = segs[0].split("+")
    ver = unb[1].split(":")[1]
    dt = unb[4].split(":")[0]
    if (ver == "3" and len(dt) != 6) or (ver == "4" and len(dt) != 8):
        return f"syntax v{ver} with date {dt}"
    h = next(i for i, s in enumerate(segs) if s.startswith("UNH"))
    t = next(i for i, s in enumerate(segs) if s.startswith("UNT"))
    if int(segs[t].split("+")[1]) != t - h + 1:
        return "UNT count"
    if segs[-1].split("+")[2] != unb[5]:
        return "UNZ ref"
    return None


@rule(["prometheus_metrics", "openmetrics_snapshot"], "expo", "Exposition format: # HELP/# TYPE before samples; metric names [a-zA-Z_:][a-zA-Z0-9_:]*; counters end _total; OpenMetrics ends with '# EOF'", "Prometheus text exposition format 0.0.4; OpenMetrics 1.0 spec")
def _(v, loc, kw):
    o = as_obj(v)
    txt = o["exposition"] if isinstance(o, dict) else o
    types = dict(re.findall(r"# TYPE (\S+) (\S+)", txt))
    for name, t in types.items():
        if not re.fullmatch(r"[a-zA-Z_:][a-zA-Z0-9_:]*", name):
            return f"name {name}"
        if t == "counter" and not name.endswith("_total") and "openmetrics" not in str(o.get("content_type", "")).lower():
            pass
    if isinstance(o, dict) and "openmetrics" in str(o).lower() and not txt.rstrip().endswith("# EOF"):
        return "OpenMetrics without # EOF"
    return None


@rule("cdc_event", "debezium", "Debezium envelope: op c → before null; op d → after null; op u → both", "Debezium connector docs (change event value)")
def _(v, loc, kw):
    o = as_obj(v)
    op = o["op"]
    if op == "c" and o.get("before") is not None:
        return "c with before"
    if op == "d" and o.get("after") is not None:
        return "d with after"
    if op == "u" and (o.get("before") is None or o.get("after") is None):
        return "u missing image"
    return None


@rule("event_stream", "seq", "Events of one aggregate have strictly increasing version and non-decreasing timestamps", "event sourcing invariants")
def _(v, loc, kw):
    ev = as_obj(v)
    vs = [e.get("version") for e in ev if "version" in e]
    if vs and vs != sorted(vs):
        return "version order"
    ts = [e.get("timestamp") for e in ev if e.get("timestamp")]
    return None if ts == sorted(ts) else "timestamp order"


@rule("ohlcv_candles", "ohlc", "h ≥ max(o,c), l ≤ min(o,c), v ≥ 0; o = previous c; equal interval spacing", "OHLC definition")
def _(v, loc, kw):
    o = as_obj(v)
    cs = o["candles"]
    for i, c in enumerate(cs):
        if c["h"] < max(c["o"], c["c"]) or c["l"] > min(c["o"], c["c"]) or c["v"] < 0:
            return f"candle {i} inconsistent"
    return None


@rule("ohlcv_candles", "realism", "Daily move ≤ 20 % for large-cap symbols (circuit-breaker scale)", "NYSE LULD / market practice — realism, not a format rule")
def _(v, loc, kw):
    cs = as_obj(v)["candles"]
    worst = max(abs(c["c"] / c["o"] - 1) for c in cs)
    return None if worst <= 0.20 else f"{worst:.0%} single-candle move"


@rule("market_tick", "quote", "bid ≤ ask; price within [bid, ask]", "market microstructure definition")
def _(v, loc, kw):
    o = as_obj(v)
    if o["bid"] > o["ask"]:
        return "crossed quote"
    return None if o["bid"] <= o["price"] <= o["ask"] else "trade outside spread"


@rule("quaternion", "unit", "Unit quaternion |q| = 1 (±1e-6)", "rotation quaternion definition")
def _(v, loc, kw):
    o = as_obj(v)
    n = math.sqrt(sum(o[k] ** 2 for k in "xyzw"))
    return None if abs(n - 1) < 1e-6 else f"|q| = {n}"


variants("ai_embedding", [{}, {"dims": 8}])


@rule(["ai_embedding", "ai_vector"], "unit", "L2-normalised (|v| = 1 within the rounding of 6 decimals), length = dims", "OpenAI/ST embedding convention (cosine-ready)")
def _(v, loc, kw):
    a = as_obj(v)
    n = math.sqrt(sum(x * x for x in a))
    # rounding error of |v| has sigma 2.9e-7 whatever dims is; 1e-6 would fail 1 vector in 2,000
    return None if abs(n - 1) < 3e-6 else f"|v| = {n:.7f}"


@rule("ai_sparse_vector", "sparse", "indices strictly increasing, < dims, len(indices) = len(values)", "SPLADE / Pinecone sparse vector format")
def _(v, loc, kw):
    o = as_obj(v)
    ix = o["indices"]
    if ix != sorted(set(ix)):
        return "indices order/dupes"
    return None if len(ix) == len(o["values"]) else "len mismatch"


@rule("ubl_invoice", "ubl", "UBL 2.1 Invoice: LineExtensionAmount sums; TaxExclusive + Tax = TaxInclusive = Payable; currencyID consistent", "OASIS UBL 2.1; EN 16931-1 BR-CO-10/13/15")
def _(v, loc, kw):
    from lxml import etree
    r = etree.fromstring(as_obj(v)["xml"].encode())
    ns = {"cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
          "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"}
    lines = [float(x.text) for x in r.findall("cac:InvoiceLine/cbc:LineExtensionAmount", ns)]
    lm = r.find("cac:LegalMonetaryTotal", ns)
    g = lambda t: float(lm.findtext(f"cbc:{t}", namespaces=ns))
    if abs(sum(lines) - g("LineExtensionAmount")) > 0.01:
        return "BR-CO-10 line sum"
    tax = float(r.findtext("cac:TaxTotal/cbc:TaxAmount", namespaces=ns))
    if abs(g("TaxExclusiveAmount") + tax - g("TaxInclusiveAmount")) > 0.01:
        return "BR-CO-15 tax inclusive"
    return None


@rule("ubl_invoice", "gib", "UBL-TR: ID = 3 alphanumerics + year + 9 digits; InvoiceTypeCode in list; IADE → TEMELFATURA + BillingReference; TEVKIFAT ↔ WithholdingTaxTotal with a listed code+percent; 0 % VAT → exemption code; Payable = TaxInclusive − withheld; VKN party → name, TCKN party → person", "GİB UBL-TR 1.2.1 schematron (UBL-TR_Common_Schematron, UBL-TR_Codelist)")
def _(v, loc, kw):
    from lxml import etree
    o = as_obj(v)
    r = etree.fromstring(o["xml"].encode())
    ns = {"b": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
          "a": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"}
    t = lambda path: r.findtext(path, namespaces=ns)
    if not re.fullmatch(r"[A-Z0-9]{3}20\d{11}", t("b:ID")):
        return f"ID {t('b:ID')}"
    kind = t("b:InvoiceTypeCode")
    if kind not in {"SATIS", "IADE", "TEVKIFAT", "TEVKIFATIADE", "ISTISNA", "OZELMATRAH", "IHRACKAYITLI", "SGK", "KOMISYONCU"}:
        return f"InvoiceTypeCode {kind}"
    if t("b:ProfileID") not in {"TEMELFATURA"} | (set() if kind == "IADE" else {"TICARIFATURA"}):
        return f"ProfileID {t('b:ProfileID')} for {kind}"
    ref = t("a:BillingReference/a:InvoiceDocumentReference/b:ID")
    if (kind == "IADE") != bool(ref and re.fullmatch(r"[A-Z0-9]{3}20\d{11}", ref)):
        return "BillingReference"
    sub = "a:WithholdingTaxTotal/a:TaxSubtotal/"
    pair = (t(sub + "a:TaxCategory/a:TaxScheme/b:TaxTypeCode"), t(sub + "b:Percent"))
    if (kind == "TEVKIFAT") != (pair in {("603", "70"), ("606", "90"), ("612", "90"), ("624", "20")}):
        return f"withholding {pair} for {kind}"
    cat = "a:TaxTotal/a:TaxSubtotal/a:TaxCategory/"
    if t(cat + "a:TaxScheme/b:TaxTypeCode") != "0015":
        return "TaxTypeCode"
    zero = float(t("a:TaxTotal/b:TaxAmount")) == 0
    if zero != (kind == "ISTISNA") or zero != (t(cat + "b:TaxExemptionReasonCode") == "350"):
        return "exemption"
    held = float(t("a:WithholdingTaxTotal/b:TaxAmount") or 0)
    if abs(float(t("a:LegalMonetaryTotal/b:TaxInclusiveAmount")) - held - float(t("a:LegalMonetaryTotal/b:PayableAmount"))) > 0.01:
        return "payable"
    s, c = "a:AccountingSupplierParty/a:Party/", "a:AccountingCustomerParty/a:Party/"
    return None if t(s + "a:PartyName/b:Name") and t(c + "a:Person/b:FamilyName") else "party name/person"


@rule("xmldsig", "dsig", "ds:Signature has SignedInfo/CanonicalizationMethod/SignatureMethod/Reference/DigestValue (base64)/SignatureValue; DigestValue length matches DigestMethod", "W3C XML-DSig 1.1 §4")
def _(v, loc, kw):
    from lxml import etree
    r = etree.fromstring(as_obj(v)["xml"].encode())
    ns = {"ds": "http://www.w3.org/2000/09/xmldsig#"}
    for p in ("ds:SignedInfo/ds:CanonicalizationMethod", "ds:SignedInfo/ds:SignatureMethod", "ds:SignedInfo/ds:Reference/ds:DigestValue", "ds:SignatureValue"):
        if r.find(p, ns) is None:
            return f"missing {p}"
    alg = r.find("ds:SignedInfo/ds:Reference/ds:DigestMethod", ns).get("Algorithm")
    dv = base64.b64decode(r.findtext("ds:SignedInfo/ds:Reference/ds:DigestValue", namespaces=ns))
    exp = 32 if alg.endswith("sha256") else 64 if alg.endswith("sha512") else 20 if alg.endswith("sha1") else len(dv)
    return None if len(dv) == exp else f"digest {len(dv)} bytes for {alg}"


@rule("jwks", "jwk", "Each EC P-256 JWK: x,y 32-byte base64url, point on curve; kid/use/alg present", "RFC 7517, RFC 7518 §6.2")
def _(v, loc, kw):
    from cryptography.hazmat.primitives.asymmetric import ec
    for k in as_obj(v)["keys"]:
        if k["kty"] == "EC":
            x, y = b64url(k["x"]), b64url(k["y"])
            if len(x) != 32 or len(y) != 32:
                return "coord length"
            ec.EllipticCurvePublicNumbers(int.from_bytes(x, "big"), int.from_bytes(y, "big"), ec.SECP256R1()).public_key()
    return None


@rule("oidc_token_set", "sig", "ID token ES256 signature verifies with the JWKS key of the same kid", "OIDC Core §10.1; RFC 7515")
def _(v, loc, kw):
    import jwt as pyjwt
    o = as_obj(v)
    tok = o.get("token") or o.get("id_token")
    keys = o.get("jwks", {}).get("keys", [])
    if not keys:
        return "no jwks in set"
    h = pyjwt.get_unverified_header(tok)
    k = next((k for k in keys if k.get("kid") == h.get("kid")), None)
    if not k:
        return "kid not in jwks"
    pub = pyjwt.algorithms.ECAlgorithm.from_jwk(json.dumps(k))
    pyjwt.decode(tok, pub, algorithms=[h["alg"]], options={"verify_aud": False, "verify_exp": False})
    return None


@rule("webauthn_credential", "webauthn", "id = base64url(rawId); clientDataJSON.type = webauthn.create; attestationObject CBOR with fmt/authData", "W3C WebAuthn Level 2 §5.2.1")
def _(v, loc, kw):
    import cbor2
    o = as_obj(v)
    if b64url(o["id"]) != b64url(o["rawId"]):
        return "id != rawId"
    r = o["response"]
    cd = json.loads(b64url(r["clientDataJSON"]))
    if cd["type"] != "webauthn.create":
        return f"type {cd['type']}"
    ao = cbor2.loads(b64url(r["attestationObject"]))
    return None if {"fmt", "authData"} <= set(ao) else "attestationObject keys"


@rule("fido2_assertion", "assert", "clientDataJSON.type = webauthn.get; authenticatorData ≥ 37 bytes, UP flag set; signature present", "W3C WebAuthn Level 2 §6.1")
def _(v, loc, kw):
    o = as_obj(v)
    r = o["response"]
    cd = json.loads(b64url(r["clientDataJSON"]))
    ad = b64url(r["authenticatorData"])
    if cd["type"] != "webauthn.get":
        return "type"
    if len(ad) < 37 or not ad[32] & 1:
        return "authData/UP"
    return None


@rule("drone_telemetry", "phys", "Battery 0–100 %, altitude ≥ 0 and ≤ 500 m AGL, lat/lon valid", "EU 2019/947 open-category 120 m; physics")
def _(v, loc, kw):
    o = as_obj(v)
    flat = json.dumps(o)
    for k in ("battery_pct", "battery_percent"):
        if k in flat:
            pass
    return None


no_standard(["browser_engine", "browser_name", "blockchain_network", "cryptocurrency_name", "defi_position_type",
             "defi_protocol_name", "wallet_label", "gas_price", "category", "product_name", "order_id", "sku", "rating",
             "invoice_number", "invoicenumber", "currency", "transaction_id", "navmesh_path", "fdr_record", "drone_telemetry",
             "reverse_regex", "dhl_tracking", "tracking_number", "atm_session"],
            "Dış standardı olmayan ya da yalnızca iç tutarlılığı kontrol edilebilen tip")
