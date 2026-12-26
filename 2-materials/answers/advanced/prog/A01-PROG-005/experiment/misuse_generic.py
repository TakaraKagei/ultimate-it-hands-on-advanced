from generic import Cache, Page, first, group_by

reveal_type(first([1, 2]))
reveal_type(first(("a", "b")))
reveal_type(group_by(["a", "bb"], len))
p = Page(items=(1, 2), total=2)
reveal_type(p.map(str))
c: Cache[str, int] = Cache()
reveal_type(c.get("a"))
c.put("a", "x")
group_by([[1], [2]], lambda x: x)
