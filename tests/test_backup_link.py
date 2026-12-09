from bzd import backup_link as BL


def test_latest_and_message(tmp_path, monkeypatch):
    monkeypatch.setenv("BZD_BACKUP_DIR", str(tmp_path))
    assert BL.latest() is None
    for n in ("bzd-data-20261207T033005Z.tar", "bzd-data-20261209T033001Z.tar"):
        (tmp_path / n).write_bytes(b"x" * 10)
    assert BL.latest().name == "bzd-data-20261209T033001Z.tar"
    m = BL.message(BL.latest())
    assert "/backup/ultimo" in m and "Tailscale" in m
