"""A01-VIRT-001-H1 のチェック内容。fixtures/overlay_upper.json は、実験室で本物の overlayfs を操作したあとの中身。"""

import json

from helpers import TARGET, load

BASE = {"etc": "dir", "etc/menu.txt": "file blend 450", "etc/hours.txt": "file 8:00-20:00", "data": "dir",
        "data/photos.bin": "file 67108864 bytes", "logs": "dir", "logs/old1.log": "file old", "logs/old2.log": "file old"}
APP = {"etc": "dir", "etc/menu.txt": "file blend 480", "app.py": "file print('hello')"}


def real():
    return json.loads((TARGET / "fixtures" / "overlay_upper.json").read_text(encoding="utf-8"))


def lab(o):
    ov = o.Overlay([APP, BASE])
    ov.append("etc/hours.txt", "sun closed")
    ov.write_inplace("data/photos.bin")
    ov.delete("etc/menu.txt")
    ov.rmtree("logs")
    ov.mkdir("logs")
    ov.write("logs/today.log", "new")
    ov.write("notes.txt", "c1 only")
    return ov


def test_1_重ねて見る():
    o = load("overlay")
    assert o.merge([{}, APP, BASE]) == real()["merged_c2"], "上の層（APP）のメニューが勝つ"
    assert o.merge([{"a": "char 0,0"}, {"a": "dir", "a/x": "file 1"}]) == {}, "消した印は、下の層のディレクトリの中身も隠す"
    assert o.merge([{"a": "dir opaque", "a/n": "file 2"}, {"a": "dir", "a/x": "file 1"}]) == {"a": "dir", "a/n": "file 2"}
    assert o.merge([{"a": "file f"}, {"a": "dir", "a/x": "file 1"}]) == {"a": "file f"}
    assert o.merge([{}, {"b": "char 0,0"}, {"b": "file old"}, ]) == {}
    assert o.merge([{"b": "file new"}, {"b": "char 0,0"}, {"b": "file old"}]) == {"b": "file new"}, "印は、それより下だけを隠す"


def test_2_本物と同じ():
    o = load("overlay")
    ov = lab(o)
    assert ov.upper == real()["upper_c1"], "upper の中身（消した印・opaque も）が、本物の overlayfs と同じ"
    assert ov.view() == real()["merged_c1"]
    assert ov.copy_ups == ["etc/hours.txt", "data/photos.bin"], "下の層のファイルは、書いたときに丸ごと写す"
    assert BASE["etc/menu.txt"] == "file blend 450" and "etc/hours.txt" not in APP, "下の層は変えない"


def test_3_まちがった操作():
    o = load("overlay")
    ov = o.Overlay([APP, BASE])
    for f, args in ((ov.read, ("nope.txt",)), (ov.delete, ("nope.txt",)), (ov.write, ("no/dir/x", "1"))):
        try:
            f(*args)
            raise AssertionError(f"{f.__name__}{args} は FileNotFoundError")
        except FileNotFoundError:
            pass
    try:
        ov.mkdir("etc")
        raise AssertionError("あるディレクトリの mkdir は FileExistsError")
    except FileExistsError:
        pass
    ov.write("new.txt", "a")
    ov.delete("new.txt")
    assert ov.upper == {}, "upper にしかないファイルは、消した印を残さずに消える"


def test_4_イメージの層():
    o = load("overlay")
    layer = o.to_oci(lab(o).upper)
    assert layer["etc/.wh.menu.txt"] == "file " and "etc/menu.txt" not in layer
    assert layer["logs/.wh..wh..opq"] == "file " and layer["logs"] == "dir"
    assert all(not v.startswith("char") and v != "dir opaque" for v in layer.values())


def test_5_層を積んでイメージを作る():
    o = load("overlay")
    img = o.apply_oci(o.apply_oci({}, BASE), APP)
    assert img == real()["merged_c2"]
    assert o.apply_oci(img, o.to_oci(lab(o).upper)) == real()["merged_c1"], "docker の commit や build の層と同じ考え方"
    assert o.apply_oci({"a": "dir", "a/x": "file 1"}, {"a": "dir", "a/.wh..wh..opq": "file ", "a/y": "file 2"}) == \
        {"a": "dir", "a/y": "file 2"}, "opaque は下の中身を消すが、同じ層の中身は残す"
