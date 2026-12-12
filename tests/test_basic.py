import re
def test_select_only_regex():
    bad = re.search(r"(?i)\b(insert|update|delete|drop)\b", "DROP TABLE x")
    assert bad