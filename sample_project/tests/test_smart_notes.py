from smart_notes import classify


def test_classify_learning():
    assert classify("学习 Transformer") == "学习"


def test_classify_code():
    assert classify("修复 Python 脚本") == "代码"

