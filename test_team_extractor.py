import pytest
from team_extractor import extract_teams, find_duplicates

EXPECTED_12 = ["OGXINFINITY", "Egoist", "ARISE ESPORTS", "ASTRAVALOR 2", "Ultimates", "ASG TEAM ESPORTS",
               "UNDEAD E-SPORTS", "Mt eSports", "HS ESPORTS", "Sky esp", "TeamxElite", "TAG ESP"]

BUG_REPORT_CHAT = """\
[29/11, 10:03 am] ranjitsinh darekar: OGXINFINITY
[29/11, 10:43 am] ranjitsinh darekar: Egoist
[29/11, 10:44 am] ranjitsinh darekar: ARISE ESPORTS
[29/11, 10:57 am] ranjitsinh darekar: ASTRAVALOR 2
[29/11, 11:03 am] ranjitsinh darekar: Ultimates
[29/11, 11:05 am] ranjitsinh darekar: ASG TEAM ESPORTS
[29/11, 11:20 am] ranjitsinh darekar: Team name UNDEAD E-SPORTS
[29/11, 11:23 am] ranjitsinh darekar: Mt eSports
[29/11, 11:40 am] ranjitsinh darekar: HS ESPORTS
[29/11, 11:41 am] ranjitsinh darekar: Sky esp
[29/11, 11:43 am] ranjitsinh darekar: TeamxElite
[29/11, 11:46 am] ranjitsinh darekar: Team name - TAG ESP
"""

def teams(raw): return extract_teams(raw)["teams"]


def test_report_chat_gives_exactly_12_in_order():
    assert teams(BUG_REPORT_CHAT) == EXPECTED_12


def test_the_five_verbatim_report_lines():
    raw = """[29/11, 10:03 am] ranjitsinh darekar: OGXINFINITY
[29/11, 10:43 am] ranjitsinh darekar: Egoist
[29/11, 10:44 am] ranjitsinh darekar: ARISE ESPORTS
[29/11, 11:20 am] ranjitsinh darekar: Team name UNDEAD E-SPORTS
[29/11, 11:46 am] ranjitsinh darekar: Team name - TAG ESP"""
    assert teams(raw) == ["OGXINFINITY", "Egoist", "ARISE ESPORTS", "UNDEAD E-SPORTS", "TAG ESP"]


@pytest.mark.parametrize("raw", [
    "[29/11, 10:03 am] Name: FALCON SQUAD",
    "[29/11/2026, 10:03:45 AM] Name: FALCON SQUAD",
    "[29/11/26, 22:03:45] Name: FALCON SQUAD",
    "[2026-11-29, 10:03] Name: FALCON SQUAD",
    "29/11/2026, 10:03 - Name: FALCON SQUAD",
    "29/11/2026, 10:03 am - Name: FALCON SQUAD",
    "11/29/26, 10:03 PM - Name: FALCON SQUAD",
    "Name: FALCON SQUAD",
    "+91 98765 43210: FALCON SQUAD",
    "Team name - FALCON SQUAD",
    "Team name: FALCON SQUAD",
    "Team Name FALCON SQUAD",
    "TEAMNAME - FALCON SQUAD",
    "Team name is FALCON SQUAD",
    "[29/11, 10:03 am] Name: Team name - FALCON SQUAD",
    "[29/11, 10:03 am] FALCON SQUAD",                        # timestamp, no sender
    "FALCON SQUAD",
    "  FALCON   SQUAD  ",                                    # extra spaces
    "[29/11, 10:03\u202fam] Name: FALCON SQUAD",             # iOS narrow no-break space
    "\u200e[29/11, 10:03 am] Name: \u200eFALCON SQUAD",      # invisible LRM marks
    "[29/11, 10:03 am] Name: FALCON SQUAD <This message was edited>",
])
def test_every_supported_format(raw):
    assert teams(raw) == ["FALCON SQUAD"]


def test_preserves_names_numbers_and_special_chars():
    raw = "\n".join(["[29/11, 10:03 am] a: Team name - ASTRAVALOR 2", "[29/11, 10:04 am] a: K!NG$ #1",
                      "[29/11, 10:05 am] a: Team-X 99", "[29/11, 10:06 am] a: Team Soul",
                      "[29/11, 10:07 am] a: TeamxElite", "[29/11, 10:08 am] a: Mt eSports",
                      "[29/11, 10:09 am] a: Alpha: Beta"])
    assert teams(raw) == ["ASTRAVALOR 2", "K!NG$ #1", "Team-X 99", "Team Soul", "TeamxElite", "Mt eSports", "Alpha: Beta"]


def test_messages_merged_on_one_line():
    one_line = ("[29/11, 10:03 am] ranjitsinh darekar: OGXINFINITY [29/11, 10:43 am] ranjitsinh darekar: Egoist "
                "29/11/2026, 10:44 - ranjitsinh darekar: Team name - ARISE ESPORTS")
    assert teams(one_line) == ["OGXINFINITY", "Egoist", "ARISE ESPORTS"]


def test_mixed_formats_in_one_paste():
    raw = """[29/11, 10:03 am] A: OGXINFINITY
29/11/2026, 10:43 - B: Egoist
Team name - ARISE ESPORTS
Plain Squad

C: Last Team"""
    assert teams(raw) == ["OGXINFINITY", "Egoist", "ARISE ESPORTS", "Plain Squad", "Last Team"]


def test_noise_is_skipped_and_reported():
    raw = """[29/11, 9:00 am] Messages and calls are end-to-end encrypted. No one outside of this chat can read them.
[29/11, 9:01 am] Ranjit created group "Scrims"
[29/11, 10:03 am] A: <Media omitted>
[29/11, 10:04 am] A: This message was deleted
-----------
=====
[29/11, 10:05 am] A: Real Team
"""
    r = extract_teams(raw)
    assert r["teams"] == ["Real Team"]
    assert {s["reason"] for s in r["skipped"]} >= {"system message", "media/deleted message", "separator"}


def test_empty_input_and_blank_lines():
    assert teams("") == [] and teams("\n\n   \n") == [] and teams(None) == []


def test_similar_names_are_kept_and_flagged_not_discarded():
    t = teams("Alpha Squad\nALPHA SQUAD\nUndead E-Sports\nUNDEAD ESPORTS\nUnique")
    assert t == ["Alpha Squad", "ALPHA SQUAD", "Undead E-Sports", "UNDEAD ESPORTS", "Unique"]
    assert find_duplicates(t) == [[0, 1], [2, 3]]


def test_report_list_has_no_duplicates():
    assert find_duplicates(EXPECTED_12) == []
