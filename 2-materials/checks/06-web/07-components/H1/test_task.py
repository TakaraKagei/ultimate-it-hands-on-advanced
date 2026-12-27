"""A01-WEB-007-H1 のチェック内容。"""

import json

from helpers import TARGET, load

V1 = json.loads((TARGET / "api" / "menu.v1.schema.json").read_text())
V2 = json.loads((TARGET / "api" / "menu.v2.schema.json").read_text())


def test_1_型の対応():
    s = load("schema_ts")
    assert s.ts_type({"type": "integer"}) == "number"
    assert s.ts_type({"type": "array", "items": {"type": "string"}}) == "string[]"
    assert s.ts_type({"type": ["string", "null"]}) == "string | null"
    assert s.ts_type({"enum": ["S", "M", "L"]}) == '"S" | "M" | "L"'
    assert s.ts_type({"$ref": "#/$defs/MenuItem"}) == "MenuItem"
    assert s.ts_type({"type": "array", "items": {"type": ["string", "null"]}}) == "(string | null)[]"


def test_2_interfaceを作る():
    s = load("schema_ts")
    ts = s.to_typescript(V1)
    assert "export interface MenuItem {" in ts and "export interface MenuResponse {" in ts
    assert ts.index("interface MenuItem") < ts.index("interface MenuResponse"), "名前の順"
    for line in ["  price: number;", "  soldOut?: boolean;", "  note?: string | null;", "  items: MenuItem[];"]:
        assert line in ts.splitlines(), line


def test_3_壊れる変更():
    s = load("schema_ts")
    assert s.breaking_changes(V1, V2) == [("MenuItem", "price", "removed")]
    assert s.breaking_changes(V1, V1) == []
    v3 = json.loads(json.dumps(V1))
    v3["$defs"]["MenuItem"]["properties"]["id"] = {"type": "integer"}
    v3["$defs"]["MenuItem"]["required"].remove("name")
    assert s.breaking_changes(V1, v3) == [("MenuItem", "id", "type-changed"), ("MenuItem", "name", "became-optional")]
