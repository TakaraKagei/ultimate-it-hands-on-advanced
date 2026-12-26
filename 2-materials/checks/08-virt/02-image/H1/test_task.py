"""A01-VIRT-002-H1 のチェック内容。docker save と同じ形の tar をその場で作り、実験の leak-copy と同じ層の並びを再現して確かめる。"""

import io
import json
import tarfile
import tempfile
from pathlib import Path

from helpers import load

TOKEN = b"API_TOKEN=uitho-dummy-token-7f3a9c\n"


def layer_tar(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files:
            info = tarfile.TarInfo(name)
            if data is None:
                info.type = tarfile.DIRTYPE
                t.addfile(info)
            else:
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def image_tar(path, layers, history):
    with tarfile.open(path, "w") as t:
        names = []
        for i, files in enumerate(layers):
            data = layer_tar(files)
            name = f"blobs/sha256/layer{i}"
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
            names.append(name)
        cfg = json.dumps({"config": {"User": ""}, "history": [{"created_by": h} for h in history]}).encode()
        for name, data in (("blobs/sha256/config", cfg),
                           ("manifest.json", json.dumps([{"Config": "blobs/sha256/config", "Layers": names}]).encode())):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))


LAYERS = [
    [("etc", None), ("etc/os-release", b"debian 13\n"), ("usr/bin/python3", b"\x7fELF...")],
    [("etc/ssl", None), ("etc/ssl/certs.pem", b"-----BEGIN CERTIFICATE-----\n")],
    [("tmp", None), ("tmp/build.log", b"ok\n")],
    [("app", None)],
    [("app", None), ("app/secret.env", TOKEN)],
    [("app", None), ("app/.wh.secret.env", b""), ("tmp/.wh..wh..opq", b"")],
    [("app/app.py", b"print('hello')\n"), ("app/.env.example", b"API_TOKEN=\n")],
]
HISTORY = ["ADD rootfs", "RUN install certs", "RUN build", "WORKDIR /app", "COPY secret.env /app/secret.env",
           "|1 API_TOKEN=uitho-dummy-token-7f3a9c /bin/sh -c rm /app/secret.env", "COPY app.py /app/app.py"]


def image(m):
    d = tempfile.mkdtemp()
    p = Path(d) / "img.tar"
    image_tar(p, LAYERS, HISTORY)
    return m.read_image(p)


def test_1_読む():
    m = load("layers")
    img = image(m)
    assert len(img["layers"]) == 7
    assert img["layers"][4]["app/secret.env"] == TOKEN
    assert img["layers"][0]["etc"] is None, "ディレクトリは None"
    assert img["config"]["history"][3]["created_by"] == "WORKDIR /app"


def test_2_重ねる():
    m = load("layers")
    v = m.merged(image(m))
    assert "app/secret.env" not in v, "上の層の .wh. で消える"
    assert "tmp/build.log" not in v and "tmp" in v, "opaque で下の中身が隠れる（ディレクトリは残る）"
    assert v["app/app.py"] == b"print('hello')\n"
    assert not any(".wh." in p for p in v), "印のファイルは結果に入れない"
    assert list(v) == sorted(v)


def test_3_消したはずの秘密():
    m = load("layers")
    found = m.find_secrets(image(m))
    hits = [(f["layer"], f["path"], f["visible"]) for f in found]
    assert (4, "app/secret.env", False) in hits, "重ねた結果には見えないが、層4には残っている"
    assert not any(p == "app/.env.example" for _, p, _ in hits), "値が空の見本は秘密ではない"
    assert not any(p == "etc/ssl/certs.pem" for _, p, _ in hits), "証明書（公開されるもの）は秘密の鍵ではない"


def test_4_パターン():
    m = load("layers")
    img = {"config": {}, "layers": [{"a.txt": b"key AKIAABCDEFGHIJKLMNOP here", "k.pem": b"-----BEGIN OPENSSH PRIVATE KEY-----\n",
                                     "b.txt": b"password: hunter2", "c.txt": b"nothing"}]}
    paths = sorted({f["path"] for f in m.find_secrets(img)})
    assert paths == ["a.txt", "b.txt", "k.pem"]
    assert all(f["visible"] for f in m.find_secrets(img))
    assert m.find_secrets(img, [r"hunter\d"])[0]["path"] == "b.txt"


def test_5_履歴():
    m = load("layers")
    h = m.history_secrets(image(m))
    assert [x["step"] for x in h] == [5], "ビルドの引数は、履歴に値が残る"
