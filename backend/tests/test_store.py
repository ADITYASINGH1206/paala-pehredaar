import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_farmer_roundtrip_and_indexes(store):
    store.put_farmer(
        {"farmerId": "f1", "telegramChatId": "111", "villageId": "hisar", "lat": 29.16, "acres": 4}
    )
    store.put_farmer({"farmerId": "f2", "telegramChatId": "222", "villageId": "hisar"})
    store.put_farmer(
        {"farmerId": "f3", "telegramChatId": "333", "villageId": "hansi", "active": False}
    )

    f1 = store.get_farmer("f1")
    assert f1["lat"] == 29.16 and isinstance(f1["acres"], int)
    assert store.farmer_by_chat("222")["farmerId"] == "f2"
    assert {f["farmerId"] for f in store.farmers_in_village("hisar")} == {"f1", "f2"}
    assert [f["farmerId"] for f in store.all_farmers()] == ["f1", "f2"]
    assert len(store.all_farmers(active_only=False)) == 3


def test_night_put_and_partial_update(store):
    store.put_night({"farmerId": "f1", "date": "2026-12-18", "risk": "FROST", "minTempC": 1.4})
    store.update_night("f1", "2026-12-18", {"reply": "cant", "escalated": True, "skip": None})
    night = store.get_night("f1", "2026-12-18")
    assert night["risk"] == "FROST" and night["reply"] == "cant" and night["escalated"] is True
    assert "skip" not in night
    assert [n["farmerId"] for n in store.nights_on("2026-12-18")] == ["f1"]


def test_token_claim_is_single_use(store):
    token_id = store.save_token(
        "a-very-long-step-functions-token" * 20, "f1", "2026-12-18", "evening"
    )
    assert len(token_id.encode()) <= 64  # fits Telegram callback_data with a prefix
    assert store.open_token_for("f1", "2026-12-18", "evening")["tokenId"] == token_id
    first = store.claim_token(token_id)
    assert first and first["taskToken"].startswith("a-very-long")
    assert store.claim_token(token_id) is None  # double tap / webhook retry
    assert store.claim_token("missing") is None
    assert store.open_token_for("f1", "2026-12-18", "evening") is None


def test_village_offset_history(store):
    store.put_village({"villageId": "hisar", "name": "Hisar", "offsetC": 0.0})
    store.set_village_offset("hisar", -0.5, {"date": "2026-12-19", "from": 0.0, "to": -0.5})
    store.set_village_offset("hisar", -1.0, {"date": "2026-12-20", "from": -0.5, "to": -1.0})
    v = store.get_village("hisar")
    assert v["offsetC"] == -1.0
    assert [c["to"] for c in v["offsetHistory"]] == [-0.5, -1.0]


def test_seed_is_idempotent_and_keeps_learned_offsets(ddb, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import seed

    for name in ("farmers", "villages", "nights", "tokens"):
        monkeypatch.setenv(f"{name.upper()}_TABLE", f"paala-{name}")
    seed.main(["--stage", "dev"])
    from common.store import Store

    store = Store(resource=ddb)
    store.set_village_offset("hisar", -1.5, {"date": "2026-12-19", "from": 0.0, "to": -1.5})
    seed.main(["--stage", "dev"])  # second run

    villages = json.loads((ROOT / "backend/seed/villages.json").read_text())
    farmers = json.loads((ROOT / "backend/seed/farmers.json").read_text())
    assert len(store.all_villages()) == len(villages)
    assert len(store.all_farmers()) == len([f for f in farmers if f.get("active", True)])
    assert len(store.all_farmers(active_only=False)) == len(farmers)
    assert store.get_village("hisar")["offsetC"] == -1.5
    assert all(f["demo"] for f in store.all_farmers())

    seed.main(["--stage", "dev", "--reset-offsets"])
    assert store.get_village("hisar")["offsetC"] == 0.0
