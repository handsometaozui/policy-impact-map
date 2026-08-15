from scripts.sync_companies import make_full_code


def test_make_full_code():
    assert make_full_code("600519") == "600519.SH"
    assert make_full_code("300750") == "300750.SZ"
    assert make_full_code("000001") == "000001.SZ"
    assert make_full_code("430047") == "430047.BJ"
    assert make_full_code("920001") == "920001.BJ"
