"""A01-VIRT-005-H2 のチェック内容。"""

import json

from helpers import TARGET, load

DEP = """
apiVersion: apps/v1
kind: Deployment
metadata: {name: api}
spec:
  replicas: 2
  template:
    metadata: {labels: {app: api}}
    spec:
      containers:
        - name: api
          image: shop/api:1.4.2
          env:
            - {name: MODE, value: prod}
          resources: {requests: {cpu: 100m}}
          readinessProbe: {httpGet: {path: /, port: 80}}
"""
HPA = """
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: {name: api}
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: api}
  minReplicas: 2
  maxReplicas: 5
  metrics:
    - type: Resource
      resource: {name: cpu, target: {type: Utilization, averageUtilization: 60}}
"""


def test_1_読み込みと小さな例():
    c = load("chart_lint")
    docs = c.load_docs("---\n" + DEP + "\n---\n\n---\n" + HPA)
    assert [d["kind"] for d in docs] == ["Deployment", "HorizontalPodAutoscaler"], "空の文書は除く"
    assert c.lint(docs) == [("replicas-with-hpa", "api")], "HPA の対象に spec.replicas がある"
    assert c.lint(c.load_docs(DEP)) == [], "HPA がなければ replicas があってよい"


def test_2_ひとつずつの問題():
    c = load("chart_lint")
    bad = (DEP.replace("image: shop/api:1.4.2", "image: shop/api")
              .replace("resources: {requests: {cpu: 100m}}", "resources: {limits: {cpu: 500m}}")
              .replace("readinessProbe: {httpGet: {path: /, port: 80}}", "")
              .replace("- {name: MODE, value: prod}",
                       "- {name: DB_PASSWORD, value: x}\n            - {name: G, valueFrom: {configMapKeyRef: {name: c, key: g}}}"))
    ids = [i for i, _ in c.lint(c.load_docs(bad + "\n---\n" + HPA))]
    for want in ("hpa-no-requests", "replicas-with-hpa", "secret-in-plain", "config-no-rollout", "no-readiness", "latest-tag"):
        assert want in ids, f"{want} が見つからない"
    assert len(ids) == len(set(ids)), "同じ問題は1回だけ"
    ok = bad.replace("{name: DB_PASSWORD, value: x}", "{name: DB_PASSWORD, valueFrom: {secretKeyRef: {name: s, key: p}}}")
    assert "secret-in-plain" not in [i for i, _ in c.lint(c.load_docs(ok))], "secretKeyRef なら問題ない"
    tagged = DEP.replace("shop/api:1.4.2", "registry.local:5000/shop/api")
    assert ("latest-tag", "api") in c.lint(c.load_docs(tagged)), "ポート番号の : はタグではない"


def test_3_本物のチャート():
    c = load("chart_lint")
    fx = TARGET / "fixtures"
    assert c.lint(c.load_docs((fx / "rendered_fixed.yaml").read_text(encoding="utf-8"))) == [], "直した値には問題がない"
    found = {i for i, _ in c.lint(c.load_docs((fx / "rendered_yamada.yaml").read_text(encoding="utf-8")))}
    assert found == {"hpa-no-requests", "replicas-with-hpa", "secret-in-plain", "config-no-rollout", "no-readiness",
                     "latest-tag"}, f"山田さんの値で見つかったもの：{sorted(found)}"


def test_4_設定の反映():
    c = load("chart_lint")
    d = json.loads((TARGET / "fixtures" / "k8s_measured.json").read_text(encoding="utf-8"))["config"]
    a, b = c.config_timeline(d["no_checksum"]), c.config_timeline(d["checksum"])
    assert a["file_all_new"] is not None and a["env_all_new"] is None and not a["pods_replaced"], \
        "注釈なし：ファイルはいずれ変わるが、環境変数は変わらず、Pod も同じ"
    assert b["env_all_new"] is not None and b["pods_replaced"], "注釈あり：Pod が入れかわり、環境変数も新しくなる"
    assert b["env_all_new"] < 30, "注釈ありでは、入れかえが終わればすぐ新しくなる"
