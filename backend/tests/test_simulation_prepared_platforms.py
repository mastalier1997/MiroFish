import json

from app.api.simulation import _check_simulation_prepared
from app.config import Config


def _write_sim(root, state, files, simulation_id="sim_platforms"):
    sim_dir = root / simulation_id
    sim_dir.mkdir(parents=True)
    (sim_dir / "state.json").write_text(
        state if isinstance(state, str) else json.dumps(state), encoding="utf-8"
    )
    (sim_dir / "simulation_config.json").write_text("{}", encoding="utf-8")
    for name, content in files.items():
        (sim_dir / name).write_text(content, encoding="utf-8")
    return simulation_id


def _state(**flags):
    return {"status": "stopped", "config_generated": True, **flags}


def test_reddit_only_does_not_require_twitter_profiles(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "OASIS_SIMULATION_DATA_DIR", str(tmp_path))
    sim_id = _write_sim(
        tmp_path,
        _state(enable_reddit=True, enable_twitter=False),
        {"reddit_profiles.json": json.dumps([{"name": "a"}, {"name": "b"}])},
    )

    is_prepared, info = _check_simulation_prepared(sim_id)

    assert is_prepared
    assert info["profiles_count"] == 2


def test_twitter_only_counts_csv_profiles(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "OASIS_SIMULATION_DATA_DIR", str(tmp_path))
    sim_id = _write_sim(
        tmp_path,
        _state(enable_reddit=False, enable_twitter=True),
        {"twitter_profiles.csv": "user_id,name\n0,a\n1,b\n2,c\n"},
    )

    is_prepared, info = _check_simulation_prepared(sim_id)

    assert is_prepared
    assert info["profiles_count"] == 3


def test_missing_flags_require_both_platforms(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "OASIS_SIMULATION_DATA_DIR", str(tmp_path))
    sim_id = _write_sim(tmp_path, _state(), {"reddit_profiles.json": "[]"})

    is_prepared, info = _check_simulation_prepared(sim_id)

    assert not is_prepared
    assert info["missing_files"] == ["twitter_profiles.csv"]


def test_non_object_state_is_not_prepared(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "OASIS_SIMULATION_DATA_DIR", str(tmp_path))
    sim_id = _write_sim(
        tmp_path, "[]", {"reddit_profiles.json": "[]", "twitter_profiles.csv": ""}
    )

    is_prepared, _ = _check_simulation_prepared(sim_id)

    assert not is_prepared
