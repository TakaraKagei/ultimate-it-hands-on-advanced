"""A01-WEB-007-H1 模範解答：JSON Schema から TypeScript の型を作り、API の変更で壊れるところを見つける。"""

import json

PRIMS = {"string": "string", "integer": "number", "number": "number", "boolean": "boolean", "null": "null"}


def ts_type(schema):
    """1 つの schema を、TypeScript の型の文字列にする。"""
    if "$ref" in schema:
        return schema["$ref"].rsplit("/", 1)[-1]
    if "enum" in schema:
        return " | ".join(json.dumps(v, ensure_ascii=False) for v in schema["enum"])
    t = schema.get("type")
    if isinstance(t, list):
        return " | ".join(ts_type({**schema, "type": x}) for x in t)
    if t == "array":
        inner = ts_type(schema.get("items", {}))
        return f"({inner})[]" if "|" in inner else f"{inner}[]"
    if t == "object":
        return "{ " + " ".join(_fields(schema, inline=True)) + " }"
    return PRIMS.get(t, "unknown")


def _fields(schema, inline=False):
    req = set(schema.get("required", []))
    out = []
    for name, sub in schema.get("properties", {}).items():
        opt = "" if name in req else "?"
        out.append(f"{name}{opt}: {ts_type(sub)};")
    return out


def to_typescript(schema):
    """ルートと $defs を、名前の順の export interface にする。"""
    blocks = {schema.get("title", "Root"): schema}
    blocks.update(schema.get("$defs", {}))
    out = ["// このファイルは schema から作った。手で直さない。"]
    for name in sorted(blocks):
        out.append(f"export interface {name} {{")
        out += [f"  {line}" for line in _fields(blocks[name])]
        out.append("}")
    return "\n".join(out) + "\n"


def _objects(schema):
    objs = {schema.get("title", "Root"): schema}
    objs.update(schema.get("$defs", {}))
    return objs


def breaking_changes(old, new):
    """古い型で読んでいる画面が壊れる変更を、(型, 項目, 種類) のリストにする。
    応答に項目が増えるだけなら、読む側は壊れないので数えない。"""
    out = []
    o_objs, n_objs = _objects(old), _objects(new)
    for name, o in sorted(o_objs.items()):
        n = n_objs.get(name)
        if n is None:
            out.append((name, "", "removed-type"))
            continue
        o_req, n_req = set(o.get("required", [])), set(n.get("required", []))
        for field, sub in o.get("properties", {}).items():
            if field not in n.get("properties", {}):
                out.append((name, field, "removed"))
            elif ts_type(sub) != ts_type(n["properties"][field]):
                out.append((name, field, "type-changed"))
            elif field in o_req and field not in n_req:
                out.append((name, field, "became-optional"))
    return out
