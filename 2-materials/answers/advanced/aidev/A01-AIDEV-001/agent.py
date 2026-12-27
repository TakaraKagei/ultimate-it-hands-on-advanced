"""A01-AIDEV-001-H1 模範解答：道具を使うループ（エージェント）を作る。"""

TYPES = {"string": str, "integer": int, "boolean": bool, "object": dict, "array": list, "number": (int, float)}


def validate(schema, data):
    """input_schema に合わない点のリスト（空なら合っている）。"""
    errs = []
    if not isinstance(data, dict):
        return ["入力は object にしてください"]
    props = schema.get("properties", {})
    for k in schema.get("required", []):
        if k not in data:
            errs.append(f"'{k}' がありません")
    for k, v in data.items():
        if k not in props:
            if schema.get("additionalProperties") is False:
                errs.append(f"'{k}' は使えない項目です")
            continue
        t = props[k].get("type")
        py = TYPES.get(t)
        if py and (not isinstance(v, py) or (t in ("integer", "number") and isinstance(v, bool))):
            errs.append(f"'{k}' は {t} にしてください")
    return errs


def tool_specs(tools):
    """モデルに渡す道具の説明（名前・説明・input_schema）。中身のコードは渡さない。"""
    return [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools.values()]


def call_tool(tools, block):
    """1 つの tool_use を動かし、tool_result を返す。失敗しても止めず、is_error で返す。"""
    res = {"type": "tool_result", "tool_use_id": block["id"]}
    tool = tools.get(block["name"])
    if tool is None:
        return {**res, "content": f"'{block['name']}' という道具はありません。使える道具：{sorted(tools)}", "is_error": True}
    errs = validate(tool.input_schema, block.get("input", {}))
    if errs:
        return {**res, "content": "入力が正しくありません：" + "、".join(errs), "is_error": True}
    try:
        return {**res, "content": str(tool.fn(**block.get("input", {})))}
    except Exception as e:  # 道具の失敗は、モデルに伝えて次の手を考えさせる
        return {**res, "content": f"{type(e).__name__}: {e}", "is_error": True}


def run(model, tools, task, max_turns=20, system=None):
    """モデルが道具を使い終わるまで、ループを回す。"""
    messages = [{"role": "user", "content": task}]
    specs = tool_specs(tools)
    log = {"messages": messages, "turns": 0, "requests": [], "tool_calls": [], "stop": None,
           "usage": {"input_chars": 0, "output_chars": 0}}
    while True:
        if log["turns"] >= max_turns:
            log["stop"] = "max_turns"
            return log
        resp = model.create(messages=messages, tools=specs, system=system)
        log["turns"] += 1
        u = resp.get("usage", {})
        log["requests"].append(u.get("input_chars", 0))
        for k in ("input_chars", "output_chars"):
            log["usage"][k] += u.get(k, 0)
        messages.append({"role": "assistant", "content": resp["content"]})  # そのまま付け足す
        if resp["stop_reason"] != "tool_use":
            log["stop"] = resp["stop_reason"]
            return log
        results = []
        for block in resp["content"]:
            if block.get("type") == "tool_use":
                r = call_tool(tools, block)
                results.append(r)
                log["tool_calls"].append((block["name"], bool(r.get("is_error"))))
        messages.append({"role": "user", "content": results})  # 結果は 1 つの user のメッセージにまとめる
