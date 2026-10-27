def test_config_has_rules_values(cfg):
    assert cfg["ch14"]["max_pe_avg3"] == 15
    assert cfg["ch14"]["max_pe_x_pb"] == 22.5
    assert cfg["allocation"]["min_stock"] == 0.25 and cfg["allocation"]["max_stock"] == 0.75
    assert cfg["portfolio"]["size"] == 50000
    assert cfg["allocation"]["rebalance_dates"] == ["01-01", "07-04"]

def test_load_config_missing_file_raises(tmp_path):
    import pytest
    from src.config import load_config
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nope.yaml")
