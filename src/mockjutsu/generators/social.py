"""
mock-jutsu — Social Media Generator
Developer: Altan Sezer Ayan - A.S.A (https://github.com/altansayan)

Format rules:
  username / handle — Twitter/X spec: 4-15 chars, [a-z0-9_], no leading/trailing underscore
  hashtag           — # + [a-zA-Z][a-zA-Z0-9]{1,29} (no spaces, no special chars)
  bio               — max 160 chars (Twitter bio limit)
  follower_count    — realistic distribution (power law: most accounts have few followers)
"""

from mockjutsu.errors import UnknownDataTypeError
import random
import secrets
import string

# ── Word pools ────────────────────────────────────────────────────────────────

_ADJECTIVES = [
    'cool', 'real', 'official', 'the', 'pro', 'dev', 'tech', 'digital',
    'creative', 'smart', 'bold', 'swift', 'sharp', 'deep', 'fast',
]

_NOUNS = [
    'dev', 'coder', 'maker', 'builder', 'hacker', 'pilot', 'ninja',
    'guru', 'wolf', 'fox', 'hawk', 'bear', 'eagle', 'tiger', 'lion',
    'pixel', 'byte', 'node', 'stack', 'loop', 'query', 'cache',
]

_TOPICS = [
    'AI', 'Tech', 'Code', 'Data', 'Cloud', 'Web', 'Mobile', 'Security',
    'Design', 'Product', 'Startup', 'Finance', 'Crypto', 'Gaming', 'Music',
    'Travel', 'Food', 'Fitness', 'Science', 'Space', 'Nature', 'Art',
]

_BIO_TEMPLATES = [
    "Building the future one line of code at a time.",
    "Developer, maker, and coffee enthusiast.",
    "Turning ideas into products since day one.",
    "Passionate about technology and design.",
    "Open source advocate. Always learning.",
    "Entrepreneur | Engineer | Dreamer.",
    "Making the web a better place.",
    "Data nerd. Problem solver. Cat person.",
    "Exploring the intersection of AI and creativity.",
    "Full-stack developer by day, gamer by night.",
    "Startup founder. Failed fast, learned faster.",
    "Minimalist. Futurist. Software craftsman.",
    "I ship products people actually use.",
    "Code. Coffee. Repeat.",
    "Engineering manager who still loves to code.",
]


# ── Generator ─────────────────────────────────────────────────────────────────

class SocialGenerator:
    """Username, handle, hashtag, bio, follower_count — Twitter/X spec compliant."""

    def generate(self, data_type: str, **kwargs):
        dt = data_type.lower().strip()

        if dt == 'username':
            return self._username()
        if dt == 'handle':
            return '@' + self._username()
        if dt == 'hashtag':
            return self._hashtag()
        if dt == 'bio':
            return random.choice(_BIO_TEMPLATES)
        if dt == 'follower_count':
            return str(self._follower_count())

        raise UnknownDataTypeError(f"Unknown DataType '{dt}'")

    # ── Username ──────────────────────────────────────────────────────────────

    def _username(self) -> str:
        """Twitter/X compliant: 4-15 chars, [a-z0-9_], no leading/trailing underscore."""
        # Letters are clipped so that the digits always fit: usernames are used as unique keys.
        if random.randrange(2) == 0:
            # noun + 7 digits: e.g. "coder4820931"
            return random.choice(_NOUNS)[:8] + f"{random.randrange(10 ** 7):07d}"
        # adj + noun + 5 digits: e.g. "boldcoder77120"
        return (random.choice(_ADJECTIVES) + random.choice(_NOUNS))[:10] + f"{random.randrange(10 ** 5):05d}"

    # ── Hashtag ───────────────────────────────────────────────────────────────

    def _hashtag(self) -> str:
        """# + topic word + optional digits. Only [a-zA-Z0-9], starts with letter."""
        topic = random.choice(_TOPICS)
        if random.randrange(2) == 0:
            suffix = str(random.randrange(9000) + 1000)
            return '#' + topic + suffix
        return '#' + topic

    # ── Follower count ────────────────────────────────────────────────────────

    def _follower_count(self) -> int:
        """Realistic power-law distribution: most accounts small, few large."""
        tier = random.randrange(100)
        if tier < 40:
            return random.randint(1, 499)          # 1–499 (micro)
        if tier < 65:
            return random.randrange(4500) + 500    # 500–4999
        if tier < 80:
            return random.randrange(45000) + 5000  # 5k–49k
        if tier < 92:
            return random.randrange(450000) + 50000    # 50k–499k
        if tier < 98:
            return random.randrange(4500000) + 500000  # 500k–4.99M
        return random.randrange(45000000) + 5000000    # 5M–49M
