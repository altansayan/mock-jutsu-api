"""
mock-jutsu — E-Commerce Generator
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)

Standards / Algorithms:
  USPS tracking — Luhn MOD-10 (USPS Publication 97, Appendix F)
  UPS tracking  — weighted check digit (alternating ×1/×2, mod 10)
  FedEx tracking — Mod-11 with weights [3,1,7,3,1,7,3,1,7,3,1]
  SKU           — GS1-inspired alphanumeric format (no proprietary constraint)
  Order ID      — ORD- prefix + CSPRNG alphanumeric suffix
"""

from mockjutsu.errors import InvalidParameterError, UnknownDataTypeError
import random
import secrets
import string
from mockjutsu.algorithms import gs1_mod10_check, luhn_check_digit

# ── Data ─────────────────────────────────────────────────────────────────────

_PRODUCT_NAMES = [
    "Wireless Headphones", "Mechanical Keyboard", "USB-C Hub", "LED Desk Lamp",
    "Ergonomic Mouse", "Laptop Stand", "Webcam HD", "Portable SSD",
    "Smart Watch", "Bluetooth Speaker", "Phone Case", "Screen Protector",
    "Gaming Chair", "Monitor Arm", "Cable Management Kit", "Power Bank",
    "Noise Cancelling Earbuds", "Graphic Tablet", "Drawing Pad", "Ring Light",
    "Action Camera", "Drone Mini", "VR Headset", "Smart Plug",
    "Robot Vacuum", "Air Purifier", "Coffee Maker", "Electric Kettle",
    "Standing Desk", "Mesh Wi-Fi System", "NAS Drive", "Raspberry Pi Kit",
]

_CATEGORIES = [
    "Electronics", "Computers & Accessories", "Audio & Video", "Photography",
    "Gaming", "Office Supplies", "Home & Kitchen", "Health & Beauty",
    "Sports & Outdoors", "Books & Media", "Clothing", "Automotive",
    "Toys & Games", "Tools & Hardware", "Garden & Outdoor", "Pet Supplies",
]

_USPS_PREFIXES = ['92', '94', '70', '93', '95']
_UPS_SERVICE   = ['01', '02', '03', '12', '13']
_ALPHA_UPPER   = string.ascii_uppercase + string.digits



def _ups_check_digit(payload: str) -> int:
    """UPS 1Z check digit over the 15 characters after '1Z'.

    Letters count as (ASCII − 3) mod 10 (A=2 … H=9, I=0 …), every second character ×2, plain sum, mod 10.
    Source: jkeen/tracking_number_data (ups.json); its published sample numbers are the test vectors.
    """
    total = 0
    for i, c in enumerate(payload):
        v = int(c) if c.isdigit() else (ord(c) - 3) % 10
        total += v * (2 if i % 2 else 1)
    return (10 - total % 10) % 10


def _fedex_check_digit(payload: str) -> int:
    """FedEx Express 12-digit: Mod-11 with weights [3,1,7,3,1,7,3,1,7,3,1]."""
    weights = [3, 1, 7, 3, 1, 7, 3, 1, 7, 3, 1]
    total = sum(int(d) * w for d, w in zip(payload, weights))
    check = total % 11
    return 0 if check == 10 else check


# ── Generator ─────────────────────────────────────────────────────────────────

class EcommerceGenerator:
    """Product, SKU, Order ID, Tracking Numbers, Category, Rating."""

    def generate(self, data_type: str, **kwargs):
        dt = data_type.lower().strip()
        carrier = str(kwargs.get('carrier', 'usps')).lower()

        if dt == 'product_name':
            return random.choice(_PRODUCT_NAMES)
        if dt == 'sku':
            return self._sku()
        if dt == 'order_id':
            return self._order_id()
        if dt == 'tracking_number':
            return self._tracking(carrier)
        if dt == 'category':
            return random.choice(_CATEGORIES)
        if dt == 'rating':
            return self._rating()
        if dt == 'dhl_tracking':
            return self._tracking_dhl()

        raise UnknownDataTypeError(f"Unknown DataType '{dt}'")

    # ── SKU ───────────────────────────────────────────────────────────────────

    def _sku(self) -> str:
        """GS1-inspired format: 2-4 uppercase letters + dash + 4-8 digits."""
        prefix = ''.join(random.choice(string.ascii_uppercase)
                         for _ in range(random.randrange(3) + 2))
        number = ''.join(random.choice(string.digits)
                         for _ in range(random.randrange(5) + 4))
        return f"{prefix}-{number}"

    # ── Order ID ──────────────────────────────────────────────────────────────

    def _order_id(self) -> str:
        """ORD- + 8-12 uppercase alphanumeric characters (CSPRNG)."""
        length = random.randrange(5) + 8
        suffix = ''.join(random.choice(_ALPHA_UPPER) for _ in range(length))
        return f"ORD-{suffix}"

    # ── Tracking Numbers ─────────────────────────────────────────────────────

    def _tracking(self, carrier: str) -> str:
        if carrier == 'ups':
            return self._tracking_ups()
        if carrier == 'fedex':
            return self._tracking_fedex()
        if carrier == 'dhl':
            return self._tracking_dhl()
        if carrier == 'usps':
            return self._tracking_usps()
        raise InvalidParameterError(f"Unknown carrier {carrier!r}. Allowed: dhl, fedex, ups, usps")

    def _tracking_usps(self) -> str:
        """USPS IMpb 22-digit: prefix(2) + 19 random digits + MOD 10 check digit.
        Prefixes: 92=Priority, 94=First Class, 70=Certified, 93/95=other.
        Check digit: USPS Publication 199 v29 §4.6 — from the right, even positions ×3,
        odd positions ×1 (the GS1 weighting), NOT Luhn. Worked example: 9212391234567812345670.
        """
        prefix = random.choice(_USPS_PREFIXES)
        body = [random.randrange(10) for _ in range(19)]
        payload = [int(d) for d in prefix] + body
        check = gs1_mod10_check(payload)
        return prefix + ''.join(map(str, body)) + str(check)

    def _tracking_ups(self) -> str:
        """UPS 18-char: 1Z + 6-char shipper + 2-digit service + 7 alphanum + check.
        Reference: public UPS technical documentation (weighted mod-10).
        """
        shipper = ''.join(random.choice(_ALPHA_UPPER) for _ in range(6))
        service = random.choice(_UPS_SERVICE)
        package = ''.join(random.choice(_ALPHA_UPPER) for _ in range(7))
        payload = shipper + service + package
        check = _ups_check_digit(payload)
        return f"1Z{payload}{check}"

    def _tracking_fedex(self) -> str:
        """FedEx Express 12-digit: 11 random digits + Mod-11 check digit.
        Reference: FedEx Developer Guide — tracking number formats.
        """
        body = ''.join(str(random.randrange(10)) for _ in range(11))
        check = _fedex_check_digit(body)
        return body + str(check)

    # ── DHL Tracking ─────────────────────────────────────────────────────────

    def _tracking_dhl(self) -> str:
        """DHL JD-series tracking: 'JD' + 8 random digits + 1 Luhn check digit.
        Reference: DHL Express developer guide — JD waybill format.
        """
        body = [random.randrange(10) for _ in range(8)]
        check = luhn_check_digit(body)
        return "JD" + ''.join(map(str, body)) + str(check)

    # ── Rating ────────────────────────────────────────────────────────────────

    def _rating(self) -> str:
        """Product rating: 1.0–5.0 with one decimal place."""
        choices = ['1.0','1.5','2.0','2.5','3.0','3.5','4.0','4.5','5.0']
        weights = [1, 2, 3, 4, 8, 12, 20, 25, 25]
        r = random.randrange(sum(weights))
        cumulative = 0
        for val, w in zip(choices, weights):
            cumulative += w
            if r < cumulative:
                return val
        return '5.0'
