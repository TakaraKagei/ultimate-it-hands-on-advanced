"""A01-VIRT-005-H2 の模範解答：helm template の結果を点検し、設定の反映の実験を読む。"""

import re

import yaml

SECRET_NAME = re.compile(r"PASSWORD|SECRET|TOKEN|API_KEY", re.I)


def load_docs(text):
    """--- で区切った YAML の、空でない文書の一覧。"""
    return [d for d in yaml.safe_load_all(text) if d]


def _containers(dep):
    return dep["spec"]["template"]["spec"].get("containers", [])


def lint(docs):
    """問題の一覧 [(id, 対象の名前)]（見つけた順。重ならない）。
    hpa-no-requests：HPA が CPU の使用率を見るのに、対象の Deployment のコンテナに requests.cpu がない
    replicas-with-hpa：HPA の対象の Deployment に spec.replicas がある（helm upgrade のたびに台数が戻る）
    secret-in-plain：env の value に、名前が PASSWORD などの値が直接書いてある
    config-no-rollout：ConfigMap を env で使うのに、Pod の注釈に checksum/config がない
    no-readiness：readinessProbe がないコンテナ
    latest-tag：イメージのタグが latest か、タグがない"""
    deps = {d["metadata"]["name"]: d for d in docs if d.get("kind") == "Deployment"}
    out = []

    def add(x):
        if x not in out:
            out.append(x)
    for h in (d for d in docs if d.get("kind") == "HorizontalPodAutoscaler"):
        dep = deps.get(h["spec"]["scaleTargetRef"]["name"])
        if not dep:
            continue
        cpu = any(m.get("resource", {}).get("name") == "cpu" and m["resource"]["target"].get("type") == "Utilization"
                  for m in h["spec"].get("metrics", []))
        if cpu and any(not c.get("resources", {}).get("requests", {}).get("cpu") for c in _containers(dep)):
            add(("hpa-no-requests", dep["metadata"]["name"]))
        if "replicas" in dep["spec"]:
            add(("replicas-with-hpa", dep["metadata"]["name"]))
    for name, dep in deps.items():
        ann = dep["spec"]["template"]["metadata"].get("annotations") or {}
        for c in _containers(dep):
            image = c.get("image", "")
            tag = image.rsplit(":", 1)[1] if ":" in image.rsplit("/", 1)[-1] else ""
            if tag in ("", "latest"):
                add(("latest-tag", name))
            for e in c.get("env", []):
                if "value" in e and SECRET_NAME.search(e["name"]):
                    add(("secret-in-plain", name))
                if "configMapKeyRef" in (e.get("valueFrom") or {}) and "checksum/config" not in ann:
                    add(("config-no-rollout", name))
            if "readinessProbe" not in c:
                add(("no-readiness", name))
    return out


def config_timeline(rows, old="いらっしゃいませ"):
    """設定の反映の記録から {"file_all_new": すべての Pod のファイルが新しくなった最初の時刻（なければ None）,
    "env_all_new": すべての Pod の環境変数が新しくなった最初の時刻（なければ None）,
    "pods_replaced": 最後の行で Pod が入れかわっていたか}。"""
    def first(key):
        for r in rows:
            if r["pods"] and all(p[key] not in (None, old) for p in r["pods"]):
                return r["t"]
        return None
    return {"file_all_new": first("file"), "env_all_new": first("env"), "pods_replaced": not rows[-1]["same_pods"]}
