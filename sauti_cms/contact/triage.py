"""
Spot contact-form messages that may be requests for help.

This is a safety net, not a diagnosis: it only decides which messages are
highlighted and emailed to staff straight away. Everything else still lands in
General Feedback and still has to be read. It is tuned to over-flag, because a
missed disclosure costs far more than an extra look.
"""
import re

_PATTERNS = [
    # Self-harm
    r'suicid', r'kill(ing)? (my|him|her)self', r'end (my|it) (life|all)', r'want(ed|s)? to die',
    r'wanna die', r'self[- ]?harm', r'(hurt|harm|cut)(ting|ing)? (my|him|her)self', r'take my (own )?life',
    r"(don'?t|do not) want to (live|be alive)",
    # Violence and abuse
    r'\babus', r'\brap(e|ed|es|ing|ist)\b', r'\bdefil', r'molest', r'sexual', r'assault', r'\bviolen',
    r'\b(beat|beats|beaten|beating)\b', r'\b(hits?|hitting|slaps?|burn(s|t|ed)?|tortur\w*) (me|us|him|her|my)\b',
    r'touch(es|ed|ing)? me', r'threaten', r'forced? (me|to|into)', r'harass', r'exploit', r'traffick',
    r'kidnap', r'child (labou?r|marriage)', r'early marriage', r'marry (me )?off', r'\bfgm\b',
    # Neglect and being in danger
    r'neglect', r'abandon', r'(left|live|living|stay|staying|home|am|all) alone', r'no ?(food|where to)',
    r'starv', r'ran away', r'run(ning)? away', r'chased (me|us|away)', r'missing (child|boy|girl|person)',
    r'\bdanger', r'\b(scared|afraid|unsafe|not safe)\b', r'pregnan',
    # Plain appeals for help
    r'(please|plz|pls|kindly|need|someone|urgent|can you|can u) (to )?(urgent(ly)? )?(help|rescue|save)',
    r'help (me|us|my|him|her|this|a child)', r'\bemergenc', r'\brescue',
    # Luganda / Swahili
    r'nyamba', r'mumpambe', r'bankuba', r'ankuba', r'yankuba', r'\bobuyambi\b', r'okutulugunya',
    r'nisaidie', r'tusaidie', r'msaada', r'ananipiga', r'wananipiga', r'kubakwa', r'kujiua', r'unyanyas',
]
_HELP_RE = re.compile('|'.join(f'(?:{p})' for p in _PATTERNS), re.IGNORECASE)


def looks_like_help_request(text):
    # Phone keyboards type a curly apostrophe; match it like a straight one.
    return bool(_HELP_RE.search((text or '').replace('\u2019', "'")))
