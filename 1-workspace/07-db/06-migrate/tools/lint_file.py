"""SQL のファイルを、あなたの lint.py で検査する。

    python 07-db/06-migrate/tools/lint_file.py 07-db/06-migrate/review/yamada_migration.sql

-- で始まる行を除き、; で文に分けてから lint() に渡す。
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import lint  # noqa: E402


def statements(text):
    body = "\n".join(line for line in text.splitlines() if not line.strip().startswith("--"))
    return [s.strip() for s in body.split(";") if s.strip()]


def main(path):
    stmts = statements(Path(path).read_text(encoding="utf-8"))
    found = lint.lint(stmts)
    for i, sql in enumerate(stmts):
        marks = [f.code for f in found if f.index == i]
        print(f"{i:2}  {' '.join(sql.split())[:70]}")
        for f in found:
            if f.index == i:
                print(f"      ⚠ {f.code}：{f.message}")
        if not marks:
            print("      ✓")


if __name__ == "__main__":
    main(sys.argv[1])
