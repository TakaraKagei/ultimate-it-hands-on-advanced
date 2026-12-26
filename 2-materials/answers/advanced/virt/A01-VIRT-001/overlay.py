"""A01-VIRT-001-H1 の模範解答：overlayfs と、イメージの層（OCI）を、辞書で作る。

層は {相対パス: 中身} の辞書。中身は実験室で見たときの書き方と同じ文字列：
  "dir"            ディレクトリ
  "dir opaque"     下の層の中身を隠すディレクトリ（overlayfs の opaque）
  "char 0,0"       消した印（overlayfs の whiteout。デバイス番号 0,0 の文字デバイス）
  "file 中身"      ファイル
"""

WHITEOUT, OPAQUE, DIR = "char 0,0", "dir opaque", "dir"
WH, OPQ = ".wh.", ".wh..wh..opq"


def parent(path):
    return path.rsplit("/", 1)[0] if "/" in path else ""


def ancestors(path):
    out, p = [], parent(path)
    while p:
        out.append(p)
        p = parent(p)
    return out


def merge(layers):
    """layers は上から順。上の層が勝つ。消した印と opaque は、それより下の層だけを隠す。"""
    result = {}
    hide_self_and_below, hide_below = set(), set()
    for layer in layers:
        new_self, new_below = set(), set()
        for path in sorted(layer):
            entry = layer[path]
            if path in hide_self_and_below or any(a in hide_self_and_below or a in hide_below for a in ancestors(path)):
                continue
            if entry == WHITEOUT:
                new_self.add(path)
                continue
            if path in result:
                continue
            result[path] = DIR if entry == OPAQUE else entry
            if entry == OPAQUE:
                new_below.add(path)
            elif not entry.startswith("dir"):
                new_below.add(path)          # ファイルの下に、下の層のディレクトリの中身は見えない
        hide_self_and_below |= new_self
        hide_below |= new_below
    return dict(sorted(result.items()))


class Overlay:
    """lowers（上から順）の上に、書きこみ用の upper を重ねる。copy_ups は、下の層から写したファイルのパス。"""

    def __init__(self, lowers):
        self.lowers = lowers
        self.upper = {}
        self.copy_ups = []

    def view(self):
        return merge([self.upper] + self.lowers)

    def _in_lower(self, path):
        return path in merge(self.lowers)

    def read(self, path):
        e = self.view().get(path)
        if e is None or not e.startswith("file "):
            raise FileNotFoundError(path)
        return e[5:]

    def _parents(self, path):
        v = self.view()
        for a in reversed(ancestors(path)):
            if v.get(a) != DIR:
                raise FileNotFoundError(a)
            self.upper.setdefault(a, DIR)

    def write(self, path, content):
        self._parents(path)
        if path not in self.upper and path in self.view():
            self.copy_ups.append(path)
        self.upper[path] = "file " + content

    def write_inplace(self, path):
        """中身を変えずに書く（1バイトの書きかえ）。それでも下の層のファイルは、まるごと upper に写る。"""
        self.write(path, self.read(path))

    def append(self, path, line):
        self.write(path, self.read(path) + "\n" + line)

    def _remove(self, path):
        if path not in self.view():
            raise FileNotFoundError(path)
        for p in [p for p in self.upper if p == path or p.startswith(path + "/")]:
            del self.upper[p]
        if self._in_lower(path):
            self._parents(path)
            self.upper[path] = WHITEOUT

    def delete(self, path):
        self._remove(path)

    def rmtree(self, path):
        self._remove(path)

    def mkdir(self, path):
        self._parents(path)
        if path in self.view():
            raise FileExistsError(path)
        self.upper[path] = OPAQUE if self.upper.get(path) == WHITEOUT else DIR


def to_oci(upper):
    """overlayfs の upper を、イメージの層（OCI の書き方）にする。消した印は .wh.名前、opaque は .wh..wh..opq。"""
    out = {}
    for path, e in upper.items():
        if e == WHITEOUT:
            p = parent(path)
            out[(p + "/" if p else "") + WH + path.rsplit("/", 1)[-1]] = "file "
        elif e == OPAQUE:
            out[path] = DIR
            out[path + "/" + OPQ] = "file "
        else:
            out[path] = e
    return dict(sorted(out.items()))


def apply_oci(view, layer):
    """view（重ねた結果）に、OCI の層を1枚かぶせる。印で消してから、層の中身を足す。"""
    v = dict(view)
    for path in layer:
        name, p = path.rsplit("/", 1)[-1], parent(path)
        if name == OPQ:
            for q in [q for q in v if q.startswith(p + "/")]:
                del v[q]
        elif name.startswith(WH):
            target = (p + "/" if p else "") + name[len(WH):]
            for q in [q for q in v if q == target or q.startswith(target + "/")]:
                del v[q]
    for path, e in layer.items():
        if not path.rsplit("/", 1)[-1].startswith(WH):
            v[path] = e
    return dict(sorted(v.items()))
