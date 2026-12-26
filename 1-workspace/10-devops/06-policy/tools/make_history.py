"""影の運用の練習用の記録を作る（最初からある。fixtures/history.json は、これで作ったもの）。

過去 150 件の PR のワークフローと、レビューで「本当に問題だった」と分かった種類（problems）。
数字や名前は練習用の値。
"""

import json
import random
from pathlib import Path

L = Path(__file__).resolve().parent.parent
SHA = "1111111111111111111111111111111111111111"


def one(rng, i):
    problems = set()
    trig = rng.choices(["push", "pull_request", "pull_request_target", "workflow_dispatch"], [35, 35, 20, 10])[0]
    doc = {"on": [trig] if trig != "pull_request_target" else "pull_request_target"}
    perm = rng.choices(["missing", "read", "write-all", "specific"], [30, 40, 10, 20])[0]
    if perm == "missing":
        problems.add("permissions-missing")
    elif perm == "read":
        doc["permissions"] = {"contents": "read"}
    elif perm == "write-all":
        doc["permissions"] = "write-all"
        problems.add("write-all")
    else:
        doc["permissions"] = {"contents": "read", "pull-requests": "write"}
    steps = []
    for _ in range(rng.randint(1, 3)):
        u = rng.choices(["actions/checkout@v4", f"actions/checkout@{SHA}", "./.github/actions/setup",
                         "someone/tool@v1", f"someone/tool@{SHA}", "someone/tool@a1b2c3d", "docker://alpine:3.20"],
                        [20, 30, 25, 10, 15, 3, 3])[0]
        if not u.startswith("./") and not u.endswith(SHA):
            problems.add("unpinned-third-party")
        steps.append({"uses": u})
    if trig == "pull_request_target" and rng.random() < 0.4:
        ref = rng.choice(["${{ github.event.pull_request.head.sha }}", "${{ github.event.pull_request.head.ref }}",
                          "refs/pull/${{ github.event.number }}/merge"])
        steps.append({"uses": f"actions/checkout@{SHA}", "with": {"ref": ref}})
        problems.add("prt-head-checkout")
    run = "pytest"
    if rng.random() < 0.05:
        run = "echo ${{ secrets.TOKEN }} > token.txt && ./upload.sh"
        problems.add("secret-in-run")
    steps.append({"run": run})
    job = {"runs-on": "ubuntu-latest", "steps": steps}
    if rng.random() < 0.15:
        if isinstance(doc.get("permissions"), dict):
            doc["permissions"]["id-token"] = "write"
        else:
            doc["permissions"] = {"contents": "read", "id-token": "write"}
            problems.discard("permissions-missing")
            problems.discard("write-all")
        if rng.random() < 0.5:
            job["environment"] = "prod"
        else:
            problems.add("idtoken-no-env")
    # job の中にだけ permissions を書く（これでも権限はしぼれている）
    if "permissions" not in doc and rng.random() < 0.3:
        job["permissions"] = {"contents": "read"}
        problems.discard("permissions-missing")
    doc["jobs"] = {"build": job}
    # 別のワークフローを job ごと呼ぶ（job の uses）。タグなら固定していない
    if rng.random() < 0.08:
        doc["jobs"]["shared"] = {"uses": "komorebi/workflows/.github/workflows/lint.yml@v1"}
        problems.add("unpinned-third-party")
    return {"pr": 1000 + i, "kind": "workflow", "doc": doc, "problems": sorted(problems)}


def main():
    rng = random.Random(11)
    hist = [one(rng, i) for i in range(150)]
    (L / "fixtures" / "history.json").write_text(json.dumps(hist, indent=1) + "\n")
    print(len(hist), "件")


if __name__ == "__main__":
    main()
