"""A01-OS-005-H2 のチェック内容。期待する判定は、sudo 1.9.16p2 の sudo -l -U で確かめたもの。"""

from helpers import TARGET, load

YAMADA = (TARGET / "review" / "yamada_sudoers").read_text()
DATA = ["suzuki", "data"]


def test_1_読む():
    s = load("sudoers")
    rules = s.parse(YAMADA)
    cmds = [(r.who, r.command, r.nopasswd) for r in rules]
    assert ("yamada", "ALL", True) in cmds
    assert ("%data", "/usr/bin/less /var/log/*", False) in cmds, "Cmnd_Alias を展開する"
    assert ("%data", "/usr/bin/find", True) in cmds
    assert [r.runas for r in rules if r.who == "%store"] == ["root"]


def test_2_本物と同じ判定():
    s = load("sudoers")
    rules = s.parse(YAMADA)
    cases = [
        ("suzuki", DATA, "/usr/bin/systemctl restart nightly.service ssh.service", True),
        ("suzuki", DATA, "/usr/bin/less /var/log/../../etc/shadow", True),
        ("suzuki", DATA, "/usr/bin/find /etc -name shadow", True),
        ("tanaka", ["tanaka", "store"], "/srv/scripts/backup.sh", True),
        ("tanaka", ["tanaka", "store"], "/usr/local/sbin/uitho-backup", False),
        ("yamada", ["yamada", "data"], "/usr/bin/bash", True),
    ]
    for user, gs, cmd, want in cases:
        assert s.allowed(rules, user, gs, cmd)[0] is want, cmd
    assert s.allowed(rules, "suzuki", DATA, "/usr/bin/find /etc") == (True, True)


def test_3_引数の決まり():
    s = load("sudoers")
    assert s.command_matches("/usr/bin/id", "/usr/bin/id -u") is True
    assert s.command_matches('/usr/local/sbin/uitho-backup ""', "/usr/local/sbin/uitho-backup") is True
    assert s.command_matches('/usr/local/sbin/uitho-backup ""', "/usr/local/sbin/uitho-backup --dest /etc") is False
    assert s.command_matches("/usr/bin/systemctl restart nightly.service", "/usr/bin/systemctl restart nightly.service --now") is False
    assert s.command_matches("/usr/bin/systemctl * nightly*", "/usr/bin/systemctl stop nightly.service --now") is True


def test_4_危ない書き方と役割の決まり():
    s = load("sudoers")
    assert s.audit(YAMADA) == [(5, "nopasswd-all"), (6, "shell-escape"), (6, "wildcard-args"), (7, "shell-escape"),
                               (8, "writable-path"), (9, "all-commands")]
    text = s.render({"data": ["/usr/bin/systemctl restart nightly.service", "sudoedit /etc/uitho/nightly.conf"],
                     "store": ['/usr/local/sbin/uitho-backup ""']})
    assert s.audit(text) == []
    rules = s.parse(text)
    assert s.allowed(rules, "suzuki", DATA, "/usr/bin/systemctl restart nightly.service") == (True, False)
    assert s.allowed(rules, "suzuki", DATA, "/usr/bin/systemctl stop nightly.service")[0] is False
    assert s.allowed(rules, "tanaka", ["tanaka", "store"], "/usr/local/sbin/uitho-backup")[0] is True
