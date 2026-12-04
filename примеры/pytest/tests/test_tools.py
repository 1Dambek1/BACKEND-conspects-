import json
import os


def test_environment(monkeypatch):
    monkeypatch.setenv("DELIVERY_CITY", "Irkutsk")
    assert os.getenv("DELIVERY_CITY") == "Irkutsk"


def test_temporary_file(tmp_path):
    path = tmp_path / "order.json"
    path.write_text('{"pizza_id": 1}', encoding="utf-8")
    assert json.loads(path.read_text(encoding="utf-8")) == {"pizza_id": 1}
