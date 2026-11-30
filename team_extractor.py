"""Extract clean team names from pasted WhatsApp chats or plain text.

Pure functions, no Flask/Mongo imports, so they are trivial to unit-test.

Handles:
  [29/11, 10:03 am] Sender: TEAM            (Android/iOS bracket style, year optional)
  [29/11/2026, 10:03:45 AM] Sender: TEAM
  29/11/2026, 10:03 - Sender: TEAM          (Android export style, 12h or 24h)
  Sender: TEAM
  Team name - TEAM / Team name: TEAM / Team Name TEAM
  TEAM                                      (plain lines)
  several messages pasted onto ONE line
"""
import re
import unicodedata

# Invisible direction marks WhatsApp injects, and exotic spaces (iOS puts U+202F before AM/PM)
_TRANS = {ord(c): None for c in "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"}
_TRANS.update({0x00A0: " ", 0x202F: " ", 0x2009: " ", 0x2007: " "})

_DATE = r"(?:\d{4}[/.\-]\d{1,2}[/.\-]\d{1,2}|\d{1,2}[/.\-]\d{1,2}(?:[/.\-]\d{2,4})?)"
_TIME = r"\d{1,2}[:.]\d{2}(?::\d{2})?\s*(?:[ap]\.?\s?m\.?)?"
_BRACKET_TS = r"\[\s*" + _DATE + r",?\s*" + _TIME + r"\s*\]"
_DASH_TS = _DATE + r",?\s+" + _TIME + r"\s*[-\u2013\u2014]\s"

_TS_START = re.compile(r"^\s*(?:" + _BRACKET_TS + "|" + _DASH_TS + r")\s*", re.I)
# Start of a timestamp anywhere (preceded by whitespace/start) - used to split merged messages
_TS_SPLIT = re.compile(r"(?<!\S)(?=(?:" + _BRACKET_TS + "|" + _DASH_TS + "))", re.I)

_SENDER = re.compile(r"^([^:\n]{1,60}):\s*(.*)$")
_TEAM_PREFIX = re.compile(r"^team\s*name\b\s*(?:is\b)?\s*[:\-\u2013\u2014=]*\s*", re.I)
_SEPARATOR = re.compile(r"^[\s\-\u2013\u2014_=*~#.\u2022\u00b7]{3,}$")
_EDITED = re.compile(r"\s*(?:<this message was edited>|\(edited\))\s*$", re.I)
_WS = re.compile(r"\s+")
_PHONE = re.compile(r"^\+?[\d\s\-()]{7,}$")
_NOISE = re.compile(
    r"^(?:<?media omitted>?|<attached:[^>]*>|(?:image|video|audio|sticker|gif|document|contact card) omitted"
    r"|this message was deleted|you deleted this message|waiting for this message.*)$", re.I)
_SYSTEM = re.compile(
    r"(?:end-to-end encrypted|created (?:this )?group|changed (?:the |this )?group|changed the subject"
    r"|security code changed|joined using|(?:was|were) (?:added|removed)|\badded\b.+|\bremoved\b.+|\bleft$)", re.I)


def _looks_like_sender(text):
    """A name (has a letter) or an unsaved contact shown as a phone number (+91 98765 43210)."""
    return bool(re.search(r"[^\W\d_]", text) or _PHONE.match(text.strip()))


def _parse_line(line):
    """Return (team_name, None) or (None, skip_reason)."""
    m = _TS_START.match(line)
    body = (line[m.end():] if m else line).strip()

    if _SEPARATOR.match(body):
        return None, "separator"

    if m:                                    # timestamped -> WhatsApp always has "Sender: text"
        s = _SENDER.match(body)
        if s:
            body = s.group(2).strip()
        elif _SYSTEM.search(body):
            return None, "system message"
    elif not _TEAM_PREFIX.match(body):       # "Name: TEAM", but never eat "Team name: TEAM" as a sender
        s = _SENDER.match(body)
        if s and s.group(2).strip() and _looks_like_sender(s.group(1)):
            body = s.group(2).strip()

    body = _TEAM_PREFIX.sub("", body, count=1)
    body = _EDITED.sub("", body)
    body = _WS.sub(" ", body).strip()

    if not body:
        return None, "no team name"
    if _NOISE.match(body):
        return None, "media/deleted message"
    return body, None


def extract_teams(raw):
    """Return {"teams": [...], "skipped": [{"line":..., "reason":...}]}. Never drops look-alike names."""
    text = (raw or "").translate(_TRANS).replace("\r\n", "\n").replace("\r", "\n")
    text = _TS_SPLIT.sub("\n", text)         # messages pasted together on one line
    teams, skipped = [], []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        name, reason = _parse_line(line)
        if reason:
            skipped.append({"line": line, "reason": reason})
        else:
            teams.append(name)
    return {"teams": teams, "skipped": skipped}


def dup_key(name):
    """Case/space/punctuation-insensitive key: 'Undead E-Sports' and 'UNDEAD ESPORTS' collide."""
    k = re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", name)).casefold()
    return k or name.casefold()


def find_duplicates(teams):
    """Groups of indices whose names look alike. Informational only - nothing is removed."""
    groups = {}
    for i, t in enumerate(teams):
        groups.setdefault(dup_key(t), []).append(i)
    return [g for g in groups.values() if len(g) > 1]
