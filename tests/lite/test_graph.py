from tests.lite.test_evidence import CASE, EVIDENCE, capture, evidence_app, observe

GRAPH = CASE + "/graph"


def test_graph_projects_explicit_data_without_fusing_names_and_updates_support(evidence_app):
    client, db = evidence_app
    first = observe(db, "a", data={"person": "Pat Example", "alias": "pat"})
    other = observe(db, "b", url="https://else.example.test/pat", data={"person": "Pat Example", "alias": "pat"})
    capture(client, description="Ownership? Pat Example and example.test")
    projected = client.get(GRAPH).json()
    assert len([n for n in projected["nodes"] if n["kind"] == "person"]) == 2
    assert len([n for n in projected["nodes"] if n["kind"] == "alias"]) == 2
    assert {e["label"] for e in projected["edges"]} <= {"Observado en", "Referenciado por", "Enlaza a"}
    assert any(e["support_ids"] == [first] for e in projected["edges"])
    assert any(e["support_ids"] == [other] for e in projected["edges"])
    client.post(f"{EVIDENCE}/{first}/state", json={"state": "validated", "method": "manual"})
    assert any(e["state"] == "validated" and e["support_ids"] == [first] for e in client.get(GRAPH).json()["edges"])
    client.post(f"{EVIDENCE}/{first}/state", json={"state": "discarded"})
    assert all(first not in e["support_ids"] for e in client.get(GRAPH).json()["edges"])
    assert any(e["state"] == "discarded" and first in e["support_ids"]
               for e in client.get(GRAPH, params={"show_discarded": True}).json()["edges"])


def test_graph_override_support_and_reversible_groups(evidence_app):
    client, db = evidence_app
    first = observe(db, "a", data={"alias": "same"})
    second = observe(db, "b", url="https://other.example.test/u", data={"alias": "same"})
    aliases = [n for n in client.get(GRAPH).json()["nodes"] if n["kind"] == "alias"]
    source, target = [n["id"] for n in aliases]
    amended = client.patch(f"{GRAPH}/elements/{source}", json={"label": "Alias revisado", "position": {"x": 70, "y": 90}})
    assert amended.status_code == 200, amended.text
    assert any(n["id"] == source and n["label"] == "Alias revisado" and n["position"]["x"] == 70
               for n in client.get(GRAPH).json()["nodes"])
    grouped = client.post(GRAPH + "/groups", json={"member_ids": [source, target], "label": "Grupo explícito"})
    assert grouped.status_code == 201, grouped.text
    group_id = grouped.json()["id"]
    assert not any(n["id"] == source for n in client.get(GRAPH).json()["nodes"])
    assert client.delete(f"{GRAPH}/groups/{group_id}").status_code == 204
    assert any(n["id"] == source for n in client.get(GRAPH).json()["nodes"])
    assert client.post(GRAPH + "/edges", json={"source_id": source, "target_id": target,
                                               "label": "Referencia manual", "support_ids": []}).status_code == 422
    made = client.post(GRAPH + "/edges", json={"source_id": source, "target_id": target,
                                               "label": "Referencia manual", "support_ids": [first, second]})
    assert made.status_code == 201, made.text
    manual_id = made.json()["id"]
    client.patch(f"{GRAPH}/elements/{source}", json={"hidden": True})
    assert all(n["id"] != source for n in client.get(GRAPH).json()["nodes"])
    client.patch(f"{GRAPH}/elements/{source}", json={"hidden": False})
    client.patch(f"{EVIDENCE}/{first}", json={"url": "https://changed.example.test/u"})
    removed = client.delete(f"{EVIDENCE}/{second}", params={"confirm": True})
    assert removed.status_code == 204
    assert all(e["id"] != manual_id for e in client.get(GRAPH).json()["edges"])
    review = client.get(GRAPH, params={"show_hidden": True}).json()
    assert any(e["id"] == manual_id and e["state"] == "unsupported" for e in review["edges"])
