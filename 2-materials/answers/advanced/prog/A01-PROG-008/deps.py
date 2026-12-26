"""import の依存を調べる（A01-PROG-008-H1 の模範解答）。"""

import ast
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Edge:
    src: str
    dst: str
    line: int
    lazy: bool      # 関数の中の import（読み込んだときではなく、呼んだときに読む）


@dataclass
class Graph:
    modules: set[str] = field(default_factory=set)
    edges: list[Edge] = field(default_factory=list)

    def deps(self, m):
        return {e.dst for e in self.edges if e.src == m}


def _module_name(root, path):
    parts = list(path.relative_to(root).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _resolve(name, modules):
    """name か、その親で、いちばん長くモジュールとしてあるもの。"""
    while name and name not in modules:
        name = name.rpartition(".")[0]
    return name or None


def _imports(tree):
    """(node, lazy) を順に出す。"""
    def walk(node, lazy):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                yield child, lazy
            yield from walk(child, lazy or isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)))
    yield from walk(tree, False)


def scan(root, package):
    """root の中の package を読み、パッケージの中どうしの import のグラフを返す。"""
    root = Path(root)
    files = sorted((root / package).rglob("*.py"))
    g = Graph()
    names = {}
    for f in files:
        names[f] = _module_name(root, f)
        g.modules.add(names[f])
    seen = set()
    for f in files:
        me = names[f]
        is_pkg = f.name == "__init__.py"
        tree = ast.parse(f.read_text(encoding="utf-8"), filename=str(f))
        for node, lazy in _imports(tree):
            targets = []
            if isinstance(node, ast.Import):
                targets = [a.name for a in node.names]
            else:
                if node.level:
                    base = me if is_pkg else me.rpartition(".")[0]
                    for _ in range(node.level - 1):
                        base = base.rpartition(".")[0]
                    base = f"{base}.{node.module}" if node.module else base
                else:
                    base = node.module or ""
                for a in node.names:
                    sub = f"{base}.{a.name}"
                    targets.append(sub if sub in g.modules else base)
            for t in targets:
                if not (t == package or t.startswith(package + ".")):
                    continue
                dst = _resolve(t, g.modules)
                if dst is None or dst == me:
                    continue
                key = (me, dst, node.lineno)
                if key not in seen:
                    seen.add(key)
                    g.edges.append(Edge(me, dst, node.lineno, lazy))
    g.edges.sort(key=lambda e: (e.src, e.line, e.dst))
    return g


def cycles(g):
    """2つ以上のモジュールがお互いにたどり着ける集まり（強連結成分）。それぞれ名前順、全体も名前順。"""
    adj = {m: sorted(g.deps(m)) for m in g.modules}
    index, low, on, stack, out = {}, {}, set(), [], []
    counter = [0]

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in adj[v]:
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                out.append(sorted(comp))

    for m in sorted(g.modules):
        if m not in index:
            visit(m)
    return sorted(out)


def layer_of(module, layers):
    best = None
    for i, name in enumerate(layers):
        if module == name or module.startswith(name + "."):
            if best is None or len(name) > len(layers[best]):
                best = i
    return best


def check_layers(g, layers):
    """layers は上から下の順。下の層から上の層への import（Edge）を返す。どの層にも入らないモジュールは見ない。"""
    bad = []
    for e in g.edges:
        i, j = layer_of(e.src, layers), layer_of(e.dst, layers)
        if i is not None and j is not None and j < i:
            bad.append(e)
    return bad


def impact(g, module):
    """module を変えたとき、影響を受けうるモジュール（module を直接・間接に import するもの）。"""
    rev = {}
    for e in g.edges:
        rev.setdefault(e.dst, set()).add(e.src)
    out, todo = set(), [module]
    while todo:
        for s in rev.get(todo.pop(), ()):
            if s not in out and s != module:
                out.add(s)
                todo.append(s)
    return out


def metrics(g):
    """モジュールごとに (使われる数 Ca, 使う数 Ce, 不安定さ I = Ce / (Ca + Ce))。"""
    out = {}
    for m in g.modules:
        ce = len(g.deps(m))
        ca = len({e.src for e in g.edges if e.dst == m})
        out[m] = (ca, ce, round(ce / (ca + ce), 3) if ca + ce else 0.0)
    return out
