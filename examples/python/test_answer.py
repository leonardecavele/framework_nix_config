from answer import doubled


def test_positive() -> None:
    assert doubled(21) == 42


def test_negative() -> None:
    assert doubled(-3) == -6
