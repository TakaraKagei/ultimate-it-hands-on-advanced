"""A01-PROG-008-H1 のチェック内容。"""

import tempfile
from pathlib import Path

from helpers import load

FILES = {
    "shop/__init__.py": "",
    "shop/core/__init__.py": "from . import money\n",
    "shop/core/money.py": "import json\n",
    "shop/core/rules.py": "from .money import yen\nfrom shop.core import money\n",
    "shop/app.py": "import shop.core.rules\nfrom shop.core import rules as r, money\nimport os.path\n\n"
                   "def run():\n    from shop import db\n    return db\n",
    "shop/db.py": "from .app import run\nfrom shop.core.money import yen, cent\n",
    "shop/web/__init__.py": "",
    "shop/web/views.py": "from ..app import run\nfrom ..core import rules\nimport shop\n",
}


def build(tmp):
    for name, text in FILES.items():
        p = Path(tmp) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def edges(g):
    return sorted((e.src, e.dst, e.line, e.lazy) for e in g.edges)


def test_1_読む():
    D = load("deps")
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        g = D.scan(Path(tmp), "shop")
        assert g.modules == {"shop", "shop.core", "shop.core.money", "shop.core.rules", "shop.app", "shop.db",
                             "shop.web", "shop.web.views"}
        assert edges(g) == [
            ("shop.app", "shop.core.money", 2, False),
            ("shop.app", "shop.core.rules", 1, False),
            ("shop.app", "shop.core.rules", 2, False),
            ("shop.app", "shop.db", 6, True),
            ("shop.core", "shop.core.money", 1, False),
            ("shop.core.rules", "shop.core.money", 1, False),
            ("shop.core.rules", "shop.core.money", 2, False),
            ("shop.db", "shop.app", 1, False),
            ("shop.db", "shop.core.money", 2, False),
            ("shop.web.views", "shop", 3, False),
            ("shop.web.views", "shop.app", 1, False),
            ("shop.web.views", "shop.core.rules", 2, False),
        ], edges(g)
        assert g.deps("shop.app") == {"shop.core.money", "shop.core.rules", "shop.db"}


def test_2_循環():
    D = load("deps")
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        g = D.scan(Path(tmp), "shop")
        assert D.cycles(g) == [["shop.app", "shop.db"]]
        (Path(tmp) / "shop/core/money.py").write_text("from shop.web import views\n", encoding="utf-8")
        g = D.scan(Path(tmp), "shop")
        assert D.cycles(g) == [["shop.app", "shop.core.money", "shop.core.rules", "shop.db", "shop.web.views"]], D.cycles(g)


def test_3_層():
    D = load("deps")
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        g = D.scan(Path(tmp), "shop")
        layers = ["shop.web", "shop.app", "shop.db", "shop.core"]
        bad = sorted((e.src, e.dst, e.line, e.lazy) for e in D.check_layers(g, layers))
        assert bad == [("shop.db", "shop.app", 1, False)], bad
        bad = D.check_layers(g, ["shop.web", "shop.db", "shop.app", "shop.core"])
        assert sorted((e.src, e.dst, e.lazy) for e in bad) == [("shop.app", "shop.db", True)]
        assert D.check_layers(g, ["shop.web", "shop.core"]) == [], "views → shop は、shop がどの層にも入らないので見ない"
        bad = D.check_layers(g, ["shop.core.rules", "shop.core"])
        assert [(e.src, e.dst) for e in bad] == [], "いちばん長く一致する層に入れる（rules → money は上から下）"
        bad = D.check_layers(g, ["shop.core", "shop.core.rules"])
        assert sorted((e.src, e.dst, e.line) for e in bad) == [("shop.core.rules", "shop.core.money", 1),
                                                                ("shop.core.rules", "shop.core.money", 2)]


def test_4_影響と不安定さ():
    D = load("deps")
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        g = D.scan(Path(tmp), "shop")
        assert D.impact(g, "shop.core.money") == {"shop.core", "shop.core.rules", "shop.app", "shop.db",
                                                  "shop.web.views"}
        assert D.impact(g, "shop.web.views") == set()
        assert D.impact(g, "shop.app") == {"shop.db", "shop.web.views"}
        m = D.metrics(g)
        assert m["shop.core.money"] == (4, 0, 0.0)
        assert m["shop.web.views"] == (0, 3, 1.0)
        assert m["shop.app"] == (2, 3, 0.6)
        assert m["shop.web"] == (0, 0, 0.0)
