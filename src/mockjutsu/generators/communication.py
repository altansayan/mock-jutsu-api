"""
mock-jutsu — Official Communication Generator (Regulatory & Combinatorial)
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)
"""

from mockjutsu.errors import UnknownDataTypeError
import random
import secrets

CITIES = {
    "TR": ["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Adana", "Konya", "Gaziantep"],
    "US": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "Dallas"],
    "UK": ["London", "Birmingham", "Manchester", "Leeds", "Glasgow", "Liverpool", "Bristol", "Sheffield"],
    "DE": ["Berlin", "Hamburg", "München", "Köln", "Frankfurt", "Stuttgart", "Düsseldorf", "Leipzig"],
    "FR": ["Paris", "Marseille", "Lyon", "Toulouse", "Nice", "Nantes", "Strasbourg", "Montpellier"],
    "RU": ["Москва", "Санкт-Петербург", "Новосибирск", "Екатеринбург", "Казань", "Нижний Новгород"],
}

STREETS = {
    "TR": ["Atatürk Caddesi", "İstiklal Caddesi", "Bağdat Caddesi", "Şair Nefi Sokak", "Nispetiye Caddesi",
           "Cumhuriyet Caddesi", "Halaskargazi Caddesi"],
    "US": ["Main Street", "Oak Avenue", "Maple Drive", "Broadway", "5th Avenue", "Park Lane",
           "Elm Street", "Cedar Road"],
    "UK": ["High Street", "Church Road", "Victoria Road", "Green Lane", "Station Road",
           "King Street", "Queen Street", "Mill Road"],
    "DE": ["Hauptstraße", "Bahnhofstraße", "Kirchenstraße", "Schillerstraße", "Goethestraße",
           "Friedrichstraße", "Wilhelmstraße"],
    "FR": ["Rue de la Paix", "Avenue des Champs-Élysées", "Boulevard Saint-Germain",
           "Rue Victor Hugo", "Rue de Rivoli", "Avenue Montaigne"],
    "RU": ["Улица Ленина", "Проспект Мира", "Улица Пушкина", "Невский проспект",
           "Тверская улица", "Арбат", "Садовая улица"],
}

# London postcode districts that exist as plain numbers (Royal Mail PAF).
_UK_LONDON_DISTRICTS = {"E": (2, 18), "N": (2, 22), "NW": (2, 11), "SE": (2, 28), "SW": (2, 20), "W": (2, 14)}

# Mobile ranges per national numbering plan. "carriers" maps the national destination code
# (trunk 0 dropped, as in E.164) to the subscriber-number length that follows it.
# Every range below is an allocated mobile range in the national plan (BTK, NANPA, Ofcom,
# BNetzA, ARCEP, Rossvyaz) — cross-checked against libphonenumber metadata in the tests.
PHONE_DATA = {
    "TR": {"prefix": "+90", "carriers": {"532": 7, "533": 7, "542": 7, "544": 7, "505": 7, "506": 7}},
    # NANP: NPA-NXX-XXXX, the exchange (NXX) must start with 2–9. NPA 555 is not a real area code.
    "US": {"prefix": "+1",  "carriers": {"212": 7, "310": 7, "415": 7, "718": 7, "312": 7, "646": 7}},
    # Ofcom: 07xxx + 6 digits. 07911 and 07700 contain unallocated / drama-reserved blocks.
    "UK": {"prefix": "+44", "carriers": {"7900": 6, "7800": 6, "7712": 6, "7490": 6, "7550": 6}},
    # BNetzA: 0151/0152/0157/0176 take 8 subscriber digits, 0160/0170/0171 take 7.
    "DE": {"prefix": "+49", "carriers": {"151": 8, "160": 7, "170": 7, "171": 7, "176": 8}},
    # ARCEP: 06 xx and 07 3x–9x are mobile (070–072 not allocated), 8 digits after 6/7.
    "FR": {"prefix": "+33", "carriers": {"60": 7, "61": 7, "62": 7, "64": 7, "65": 7, "66": 7, "67": 7,
                                         "68": 7, "73": 7, "74": 7, "75": 7, "76": 7, "77": 7, "78": 7}},
    "RU": {"prefix": "+7",  "carriers": {"916": 7, "999": 7, "903": 7, "917": 7, "926": 7}},
}

PLATE_REGIONS = {
    "TR": [str(i).zfill(2) for i in range(1, 82)],
    "RU": ["77", "78", "99", "197", "199"],
    "DE": ["B", "M", "H", "HH", "S", "K"],
}

# Only names reserved by RFC 2606 §3 (example.com/.net/.org): test mail can never reach a real mailbox.
EMAIL_DOMAINS = {
    "TR": ["posta.example.com", "eposta.example.net", "ornek.example.org"],
    "US": ["mail.example.com", "inbox.example.net", "sample.example.org"],
    "UK": ["post.example.com", "mailbox.example.net", "sample.example.org"],
    "DE": ["post.example.com", "muster.example.net", "beispiel.example.org"],
    "FR": ["courriel.example.com", "exemple.example.net", "boite.example.org"],
    "RU": ["pochta.example.com", "primer.example.net", "yaschik.example.org"],
}

_UK_PLATE_LETTERS = "ABCEGHJKLMNOPRSTWXYZ"
_UK_PLATE_RAND    = "ABCDEFGHJKLMNOPRSTUVWXYZ"   # DVLA: I and Q are never used in the random letters
_RU_PLATE_CHARS   = "ABEKMHOPCTYX"
_US_PLATE_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_FR_PLATE_LETTERS = "ABCDEFGHJKLMNPQRSTVWXYZ"   # SIV: no I, O, U
_DE_PLATE_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_TR_PLATE_LETTERS = "ABCDEFGHJKLMNPRSTUVYZ"


class CommunicationGenerator:
    """Regulatory-compliant Communication data for 6 locales."""

    def generate_plate(self, locale="TR"):
        l = locale.upper()
        if l == "TR":
            city    = random.choice(PLATE_REGIONS["TR"])
            # Karayolları Trafik Yönetmeliği: 1 harf → 4–5 rakam, 2 harf → 3–4 rakam, 3 harf → 2–3 rakam.
            n_letters = random.randrange(3) + 1
            letters = "".join(random.choice(_TR_PLATE_LETTERS) for _ in range(n_letters))
            n_digits = random.choice({1: (4, 5), 2: (3, 4), 3: (2, 3)}[n_letters])
            return f"{city} {letters} {random.randrange(10 ** (n_digits - 1), 10 ** n_digits)}"
        if l == "UK":
            region = random.choice(_UK_PLATE_LETTERS) + random.choice(_UK_PLATE_LETTERS)
            age    = random.choice(["23", "73", "24", "74"])
            rand   = "".join(random.choice(_UK_PLATE_RAND) for _ in range(3))
            return f"{region}{age} {rand}"
        if l == "DE":
            city    = random.choice(PLATE_REGIONS["DE"])
            letters = "".join(random.choice(_DE_PLATE_LETTERS) for _ in range(random.randrange(2) + 1))
            return f"{city}-{letters} {random.randrange(9999) + 1}"
        if l == "FR":
            # SIV (arrêté du 9 février 2009): letters I, O, U unused; SS never used; WW reserved (temporary).
            while True:
                l1 = "".join(random.choice(_FR_PLATE_LETTERS) for _ in range(2))
                l2 = "".join(random.choice(_FR_PLATE_LETTERS) for _ in range(2))
                if "SS" not in (l1, l2) and l1 != "WW":
                    break
            return f"{l1}-{random.randrange(900) + 100}-{l2}"
        if l == "RU":
            region = random.choice(PLATE_REGIONS["RU"])
            return f"{random.choice(_RU_PLATE_CHARS)}{random.randrange(900) + 100}{''.join(random.choice(_RU_PLATE_CHARS) for _ in range(2))} {region}"
        if l == "US":
            return f"{random.randrange(9) + 1}{''.join(random.choice(_US_PLATE_LETTERS) for _ in range(3))}{random.randrange(900) + 100}"
        return "PLATE-123"

    def generate_phone(self, locale="TR", atomic=None):
        l = locale.upper()
        data = PHONE_DATA.get(l, PHONE_DATA["TR"])
        prefix  = data["prefix"]
        carrier = random.choice(list(data["carriers"]))
        local_len = data["carriers"][carrier]
        local   = "".join(str(random.randrange(10)) for _ in range(local_len))
        if l == "US":
            local = str(random.randrange(2, 10)) + local[1:]   # NANP exchange code starts with 2–9

        if atomic in ('country', 'country_code'):
            return prefix
        if atomic in ('area', 'area_code'):
            return carrier
        if atomic in ('local', 'local_number'):
            return local
        return f"{prefix}{carrier}{local}"

    def generate_postalcode(self, locale="TR"):
        l = locale.upper()
        if l == "TR":
            prefix = random.choice(["06", "16", "34", "35", "41", "42"])
            return f"{prefix}{random.randrange(900) + 100}"
        if l == "US":
            return f"{random.randrange(90000) + 10000}"
        if l == "UK":
            # Royal Mail PAF: London districts that exist as plain numbers (EC/WC/W1/SW1 only
            # exist with a sub-district letter, so they are excluded). The two inward-code
            # letters never use C, I, K, M, O or V.
            area, (lo, hi) = random.choice(list(_UK_LONDON_DISTRICTS.items()))
            letters = "".join(random.choice("ABDEFGHJLNPQRSTUWXYZ") for _ in range(2))
            return f"{area}{random.randint(lo, hi)} {random.randrange(10)}{letters}"
        if l == "DE":
            return f"{random.randrange(90000) + 10000}"
        if l == "FR":
            # La Poste: department 01–95 (96 does not exist) + 3 digits; overseas 971–976
            dept = random.choice([d for d in range(1, 96)] + [971, 972, 973, 974, 976])
            return f"{dept:02d}{random.randrange(1000):03d}" if dept < 100 else f"{dept}{random.randrange(100):02d}"
        if l == "RU":
            return f"{random.randrange(101000, 695000)}"   # Почта России: 101000 (Moscow) – 694xxx (Sakhalin)
        return f"{random.randrange(90000) + 10000}"

    def generate_address(self, locale="TR", atomic=None):
        l = locale.upper()
        city   = random.choice(CITIES.get(l, CITIES["TR"]))
        street = random.choice(STREETS.get(l, STREETS["TR"]))
        no     = random.randrange(200) + 1

        if atomic == 'city':
            return city
        if atomic == 'street':
            return street
        if atomic == 'district':
            return city
        if atomic == 'neighborhood':
            return f"{city} {random.randrange(20) + 1}. Mahalle"
        return f"{city}, {street} No:{no}"

    def generate(self, data_type, locale="TR", **kwargs):
        dt = data_type.lower()

        if dt == 'plate':
            return self.generate_plate(locale)
        if dt == 'phone':
            return self.generate_phone(locale)
        if dt.startswith('phone_'):
            return self.generate_phone(locale, dt.replace('phone_', ''))
        if dt == 'postalcode':
            return self.generate_postalcode(locale)
        if dt == 'address_full':
            return self.generate_address(locale)
        if dt.startswith('address_'):
            return self.generate_address(locale, dt.replace('address_', ''))
        if dt == 'email':
            l      = locale.upper()
            domain = random.choice(EMAIL_DOMAINS.get(l, EMAIL_DOMAINS["TR"]))
            prefixes = ["user", "test", "mock", "dev", "demo", "sandbox", "ninja"]
            return f"{random.choice(prefixes)}{random.randrange(9999900) + 100}@{domain}"

        raise UnknownDataTypeError(f"Unknown type '{data_type}'")
