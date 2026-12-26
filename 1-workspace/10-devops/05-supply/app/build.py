"""10-03 の CI のビルドのかわり（コンテナの中で動かす）。

アプリを tar.gz にまとめ、SHA-256 を計算し、来歴（in-toto の Statement と SLSA の来歴の形）を書いて、
ビルドの鍵（Ed25519）で署名する。署名は openssl で行う。

    python build.py <出力フォルダ> <リポジトリ> <コミット> <ビルドする側の ID> <鍵のファイル>
"""

import base64
import hashlib
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

out, repo, commit, builder, key = sys.argv[1:6]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.PAX_FORMAT) as tar:
    for p in sorted(Path("/app/src").rglob("*.py")):
        info = tar.gettarinfo(str(p), arcname=str(p.relative_to("/app")))
        info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
        with open(p, "rb") as f:
            tar.addfile(info, f)
art = buf.getvalue()
(out / "komorebi_shop-2.4.0.tar.gz").write_bytes(art)
statement = {
    "_type": "https://in-toto.io/Statement/v1",
    "subject": [{"name": "komorebi_shop-2.4.0.tar.gz", "digest": {"sha256": hashlib.sha256(art).hexdigest()}}],
    "predicateType": "https://slsa.dev/provenance/v1",
    "predicate": {
        "buildDefinition": {
            "buildType": "https://example.com/komorebi/build/v1",
            "externalParameters": {"repository": repo, "ref": "refs/heads/main", "commit": commit},
            "resolvedDependencies": [{"uri": f"git+{repo}@{commit}", "digest": {"gitCommit": commit}}],
        },
        "runDetails": {"builder": {"id": builder}},
    },
}
payload = json.dumps(statement, separators=(",", ":"), sort_keys=True).encode()
(out / "statement.json").write_bytes(payload)
sig = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", key, "-rawin", "-in", str(out / "statement.json")],
                     capture_output=True, check=True).stdout
pub = subprocess.run(["openssl", "pkey", "-in", key, "-pubout", "-outform", "DER"], capture_output=True, check=True).stdout[-32:]
envelope = {"payloadType": "application/vnd.in-toto+json", "payload": base64.b64encode(payload).decode(),
            "signatures": [{"keyid": hashlib.sha256(pub).hexdigest()[:16], "sig": base64.b64encode(sig).decode()}]}
(out / "provenance.json").write_text(json.dumps(envelope, indent=1))
(out / "public.key").write_bytes(pub)
print(hashlib.sha256(art).hexdigest())
