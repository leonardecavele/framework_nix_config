from answer import doubled


def main() -> None:
    value: int = doubled(21)
    assert value == 42
    print(value)


if __name__ == "__main__":
    main()
