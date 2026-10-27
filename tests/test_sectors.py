from src.sectors import Sector, classify_sector, is_railroad


def test_classify_sector(cfg):
    assert classify_sector(4011, cfg) is Sector.INDUSTRIAL   # railroad -> industrial (Q12b)
    assert classify_sector(4911, cfg) is Sector.UTILITY
    assert classify_sector(6021, cfg) is Sector.FINANCIAL
    assert classify_sector(None, cfg) is Sector.INDUSTRIAL


def test_is_railroad(cfg):
    assert is_railroad(4011, cfg) and is_railroad(4013, cfg)
    assert not is_railroad(4911, cfg) and not is_railroad(None, cfg)
