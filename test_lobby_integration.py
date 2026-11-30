"""End-to-end API tests for the standalone Flask application."""
import pytest
import app as gwe
from test_team_extractor import BUG_REPORT_CHAT, EXPECTED_12

@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr(gwe, "DB_PATH", str(db_path))
    gwe.init_db()
    c = gwe.app.test_client()
    return c

def test_extract_endpoint_returns_expected_teams(client):
    r = client.post("/api/teams/extract", json={"text": BUG_REPORT_CHAT})
    assert r.status_code == 200
    assert r.get_json()["teams"] == EXPECTED_12
    assert r.get_json()["count"] == 12

def test_extract_rejects_empty_input(client):
    assert client.post("/api/teams/extract", json={"text":" "}).status_code == 400

@pytest.mark.parametrize("lt,size,count", [("B2B3",4,3),("B2B4",6,2),("B2B6",12,1)])
def test_lobby_generation_uses_only_matching_type_links(client,lt,size,count):
    for i in range(1,4):
        r=client.post("/api/channels",json={"lobby_type":lt,"name":f"Channel {i}","url":f"https://example.test/{lt}/{i}"})
        assert r.status_code==201
    teams=client.post("/api/teams/extract",json={"text":BUG_REPORT_CHAT}).get_json()["teams"]
    out=client.post("/api/lobbies/generate",json={"lobby_type":lt,"teams":teams,"teams_per_lobby":size}).get_json()
    assert len(out["lobbies"])==count
    assert [t for lobby in out["lobbies"] for t in lobby["teams"]]==EXPECTED_12
    assert len(out["must_join_channels"]) == 7  # 4 permanent + 3 selected-type channels
    assert [c["name"] for c in out["must_join_channels"][:4]] == ["MAIN", "MINI", "TEAM FINDING", "EXP TOURNAMENT"]
    assert all(c["name"].startswith("Channel ") for c in out["must_join_channels"][4:])

def test_every_lobby_gets_all_selected_type_must_join_links(client):
    for i, name in enumerate(["MAIN CHANNEL", "EXP TOURNAMENT", "GWE MINI LOBBY"], 1):
        client.post("/api/channels", json={"lobby_type":"B2B3", "name":name,
            "url":f"https://example.test/must-join/{i}"})
    payload={"lobby_type":"B2B3","teams":["A","B","C","D","E"],"teams_per_lobby":2}
    out=client.post("/api/lobbies/generate",json=payload).get_json()
    assert len(out["lobbies"]) == 3
    assert len(out["must_join_channels"]) == 7  # fixed links cannot be removed
    assert len(out["social_links"]) == 2

def test_permanent_links_are_returned_for_every_lobby_type(client):
    expected = [
        ("MAIN", "https://whatsapp.com/channel/0029Vb6HUx4FnSz3UeuKme3R"),
        ("MINI", "https://whatsapp.com/channel/0029VbDxzYHIt5s0wbIZ8J2x"),
        ("TEAM FINDING", "https://whatsapp.com/channel/0029VbDxzYHIt5s0wbIZ8J2x"),
        ("EXP TOURNAMENT", "https://whatsapp.com/channel/0029Vb939uj2kNFuB6NJZ93A"),
    ]
    for lt in ("B2B3", "B2B4", "B2B6"):
        out = client.post("/api/lobbies/generate", json={
            "lobby_type": lt, "teams": ["TEAM A", "TEAM B"], "teams_per_lobby": 12
        }).get_json()
        assert [(c["name"], c["url"]) for c in out["must_join_channels"][:4]] == expected
        assert out["social_links"] == gwe.PERMANENT_SOCIALS

def test_app_is_password_free():
    c=gwe.app.test_client()
    assert c.get("/").status_code == 200
    assert c.get("/api/channels").status_code == 200
    assert c.post("/api/teams/extract", json={"text": BUG_REPORT_CHAT}).status_code == 200

def test_names_keep_original_case_in_output(client):
    client.post("/api/channels",json={"lobby_type":"B2B6","name":"MAIN CHANNEL","url":"https://example.test/main"})
    r=client.post("/api/lobbies/generate",json={"lobby_type":"B2B6","teams":["Mt eSports","Sky esp"],"teams_per_lobby":12})
    data=r.get_json()
    assert data["lobbies"][0]["teams"]==["Mt eSports","Sky esp"]
    assert data["must_join_channels"][0]["name"] == "MAIN"
