"""A01-VIRT-003-H1 の模範解答：Compose のファイルを重ね、変数を埋め、プロファイルで選ぶ。

決まりは Compose Specification の Merge と Interpolation のページに合わせた（!reset・!override は扱わない）。
"""

import copy
import re


class InterpolationError(ValueError):
    pass


def parse_env(text):
    """KEY=VALUE の行を辞書に。空行と # の行は飛ばす。値の両側の " か ' は外す。"""
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        out[k.strip()] = v
    return out


NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _braced(s, i):
    """s[i] が '{' の次。対応する '}' までを返す（入れ子の ${…} を数える）。"""
    depth, j = 1, i
    while j < len(s):
        if s.startswith("${", j):
            depth += 1
            j += 2
            continue
        if s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i:j], j + 1
        j += 1
    raise InterpolationError(f"閉じていない ${{: {s}")


def interpolate(s, env, warnings=None):
    """${VAR}・$VAR・${VAR:-d}・${VAR-d}・${VAR:?msg}・${VAR?msg}・${VAR:+r}・${VAR+r}・$$ を埋める。

    決まっていない変数（既定の値もない）は空の文字列にし、warnings に名前を足す。
    """
    out, i = [], 0
    while i < len(s):
        if s.startswith("$$", i):
            out.append("$")
            i += 2
        elif s.startswith("${", i):
            body, i = _braced(s, i + 2)
            m = NAME.match(body)
            if not m:
                raise InterpolationError(f"変数の名前がない: ${{{body}}}")
            name, rest = m.group(), body[m.end():]
            is_set = name in env
            nonempty = is_set and env[name] != ""
            if rest == "":
                if not is_set and warnings is not None:
                    warnings.append(name)
                out.append(env.get(name, ""))
                continue
            for op in (":-", "-", ":?", "?", ":+", "+"):
                if rest.startswith(op):
                    arg = rest[len(op):]
                    ok = nonempty if op.startswith(":") else is_set
                    if op.endswith("-"):
                        out.append(env[name] if ok else interpolate(arg, env, warnings))
                    elif op.endswith("?"):
                        if not ok:
                            raise InterpolationError(f"{name}: {interpolate(arg, env, warnings) or '決まっていません'}")
                        out.append(env[name])
                    else:
                        out.append(interpolate(arg, env, warnings) if ok else "")
                    break
            else:
                raise InterpolationError(f"分からない書き方: ${{{body}}}")
        elif s[i] == "$" and NAME.match(s, i + 1):
            name = NAME.match(s, i + 1).group()
            if name not in env and warnings is not None:
                warnings.append(name)
            out.append(env.get(name, ""))
            i += 1 + len(name)
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def interpolate_all(obj, env, warnings=None):
    """辞書・リストの中の文字列の値を全部埋める（キーは埋めない）。"""
    if isinstance(obj, dict):
        return {k: interpolate_all(v, env, warnings) for k, v in obj.items()}
    if isinstance(obj, list):
        return [interpolate_all(v, env, warnings) for v in obj]
    if isinstance(obj, str):
        return interpolate(obj, env, warnings)
    return obj


def env_dict(value):
    """environment・labels の2つの書き方（辞書と ["K=V"]）を辞書にそろえる。"K" だけなら値は None。"""
    if isinstance(value, dict):
        return dict(value)
    out = {}
    for item in value or []:
        k, _, v = item.partition("=")
        out[k] = v if "=" in item else None
    return out


def port_key(p):
    """ports の1つを、重なりを見分けるキー (ip, published, target, protocol) に。"""
    if isinstance(p, dict):
        return (p.get("host_ip", ""), str(p.get("published", "")), str(p["target"]), p.get("protocol", "tcp"))
    s, proto = (str(p).split("/") + ["tcp"])[:2]
    parts = s.rsplit(":", 2) if s.count(":") >= 2 else s.split(":")
    if len(parts) == 3:
        return (parts[0], parts[1], parts[2], proto)
    if len(parts) == 2:
        return ("", parts[0], parts[1], proto)
    return ("", "", parts[0], proto)


def volume_key(v):
    """volumes の1つの、コンテナの中のパス。"""
    if isinstance(v, dict):
        return v["target"]
    return str(v).split(":")[1] if ":" in str(v) else str(v)


REPLACE = {("command",), ("entrypoint",), ("healthcheck", "test")}


def _merge_list(key, a, b):
    keyf = {"ports": port_key, "volumes": volume_key}.get(key)
    if keyf is None:
        return a + b
    out = {keyf(x): x for x in a}
    for x in b:
        out[keyf(x)] = x
    return list(out.values())


def _merge(a, b, path):
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k, v in b.items():
            p = path + (k,)
            if k in ("environment", "labels") and len(path) == 2 and path[0] == "services":
                out[k] = {**env_dict(a.get(k)), **env_dict(v)}
            elif k in a and p[2:] not in REPLACE:
                out[k] = _merge(a[k], v, p)
            else:
                out[k] = copy.deepcopy(v)
        return out
    if isinstance(a, list) and isinstance(b, list):
        return _merge_list(path[-1], a, b)
    return copy.deepcopy(b)


def merge(base, over):
    """2つの Compose の内容を重ねる。辞書は足し合わせ、値は後ろが勝つ。リストは後ろを足す。
    ports と volumes はキーが同じものを後ろで置きかえる。command・entrypoint・healthcheck.test は置きかえ。
    サービスの environment と labels は辞書にそろえて、名前ごとに後ろが勝つ。"""
    return _merge(base, over, ())


def deps(svc):
    """depends_on を {名前: {"condition", "required"}} にそろえる（短い書き方は service_started・必須）。"""
    d = svc.get("depends_on") or {}
    if isinstance(d, list):
        return {n: {"condition": "service_started", "required": True} for n in d}
    return {n: {"condition": (o or {}).get("condition", "service_started"), "required": (o or {}).get("required", True)}
            for n, o in d.items()}


def effective(docs, env, profiles=()):
    """docs（読んだ順の辞書）を重ねて埋め、使うサービスを選ぶ。

    返すのは {"name", "services", "volumes", "warnings", "errors"}。
    services：profiles がないサービスと、profiles に有効なものを含むサービス。environment・labels は辞書にそろえる。
    errors：使うサービスが、使わないサービスに required で依存している組 [サービス, 依存先]。
    warnings：決まっていない変数の名前と、required: false で外れた依存（"worker -> migrate"）。
    """
    merged = {}
    for d in docs:
        merged = merge(merged, d)
    warnings = []
    merged = interpolate_all(merged, env, warnings)
    allsvc = merged.get("services", {})
    for s in allsvc.values():
        for k in ("environment", "labels"):
            if k in s:
                s[k] = env_dict(s[k])
    on = {n: s for n, s in allsvc.items() if not s.get("profiles") or set(s["profiles"]) & set(profiles)}
    errors = []
    for n, s in on.items():
        for dn, o in deps(s).items():
            if dn not in on:
                if o["required"]:
                    errors.append([n, dn])
                else:
                    warnings.append(f"{n} -> {dn}")
    return {"name": merged.get("name"), "services": dict(sorted(on.items())), "volumes": merged.get("volumes", {}),
            "warnings": warnings, "errors": sorted(errors)}
