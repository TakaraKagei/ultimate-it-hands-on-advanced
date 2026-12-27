"""A01-AIDEV-006-H1 模範解答：5 つの層の設定を、Claude Code の説明どおりに重ねる。

強い順：managed → command line（cli）→ project local（local）→ shared project（project）→ user。
1 つの値は強い層が勝つ。リスト（permissions.allow など）は、層をまたいでつなげる（重なりは 1 つに）。
"""

import copy
import json
from pathlib import Path

LAYERS = ["user", "project", "local", "cli", "managed"]   # 弱い順
PERM_LISTS = ("allow", "ask", "deny")


def load_layers(folder):
    """{層の名前: 設定}。ファイルがない層は {}。"""
    out = {}
    for name in LAYERS:
        p = Path(folder) / f"{name}.json"
        out[name] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return out


def _merge(dst, src, layer, origin, prefix=""):
    for k, v in src.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            node = dst.setdefault(k, {})
            if not isinstance(node, dict):
                node = dst[k] = {}
            _merge(node, v, layer, origin, key + ".")
        elif isinstance(v, list):
            cur = dst.setdefault(k, [])
            for item in v:
                if item not in cur:
                    cur.append(copy.deepcopy(item))
                    origin.setdefault(key, []).append((json.dumps(item, ensure_ascii=False) if not isinstance(item, str) else item, layer))
        else:
            dst[k] = v
            origin[key] = layer


def merge(layers):
    """(重ねた設定, 出どころ)。出どころは、1 つの値は {キー: 層}、リストは {キー: [(値, 層), ...]}。"""
    layers = {k: copy.deepcopy(layers.get(k, {})) for k in LAYERS}
    managed = layers["managed"]
    if managed.get("allowManagedPermissionRulesOnly") is True:
        for name in LAYERS[:-1]:
            for lst in PERM_LISTS:
                layers[name].get("permissions", {}).pop(lst, None)
    if managed.get("allowManagedHooksOnly") is True:
        for name in LAYERS[:-1]:
            layers[name].pop("hooks", None)
    out, origin = {}, {}
    for name in LAYERS:
        _merge(out, layers[name], name, origin)
    return out, origin


def explain(key, layers):
    """キー（例："env.KOMOREBI_ENV"）について、層ごとの値と、最後に決まった値を行のリストで返す。"""
    merged, origin = merge(layers)
    lines = []
    for name in reversed(LAYERS):
        node = layers.get(name, {})
        for part in key.split("."):
            node = node.get(part) if isinstance(node, dict) else None
        lines.append(f"{name:<8} {json.dumps(node, ensure_ascii=False) if node is not None else '—'}")
    node = merged
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    src = origin.get(key)
    where = src if isinstance(src, str) else "（リストをつなげた）" if src else "（どの層にもない）"
    lines.append(f"→ {json.dumps(node, ensure_ascii=False)}  {where}")
    return lines
