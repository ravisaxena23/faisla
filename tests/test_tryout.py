import io

from faisla import tryout


def test_example_goes_from_open_to_agreed(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("3\nexample\nhello\nquit\n"))
    tryout.main()
    out = capsys.readouterr().out
    assert "Manali costs ₹14,500 but Dev's limit is ₹12,000." in out
    dates = f"{tryout.day(11)} to {tryout.day(15)}".title().replace("To", "to")
    assert f"Manali, {dates}, ₹11,900" in out and "Book karein?" in out
    assert "Start with a name" in out
