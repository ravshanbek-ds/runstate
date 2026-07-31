from runstate import Checkpoint


def test_missing_file_loads_as_empty(tmp_path):
    assert Checkpoint(tmp_path / "none.json").load() == {}


def test_corrupt_file_loads_as_empty(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{ this is not json", encoding="utf-8")
    assert Checkpoint(path).load() == {}


def test_save_and_load_round_trip(tmp_path):
    cp = Checkpoint(tmp_path / "state.json")
    cp.save({"cursor": 42, "done": ["a"]})
    assert cp.load() == {"cursor": 42, "done": ["a"]}


def test_parent_directory_is_created(tmp_path):
    cp = Checkpoint(tmp_path / "nested" / "deeper" / "state.json")
    cp.save({"cursor": 1})
    assert cp.path.exists()


def test_pending_skips_completed_keys_and_keeps_order(tmp_path):
    cp = Checkpoint(tmp_path / "state.json")
    cp.mark_done("b")
    assert cp.pending(["a", "b", "c"]) == ["a", "c"]


def test_mark_done_is_idempotent(tmp_path):
    cp = Checkpoint(tmp_path / "state.json")
    cp.mark_done("a")
    cp.mark_done("a")
    assert cp.load()["done"] == ["a"]


def test_clear_removes_the_file(tmp_path):
    cp = Checkpoint(tmp_path / "state.json")
    cp.save({"cursor": 1})
    cp.clear()
    assert not cp.path.exists()
    cp.clear()  # second call must not raise
