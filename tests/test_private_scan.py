from scripts.check_private import problems


def test_finds_keys_phones_and_chats_and_allows_invented_ones():
    # Built from pieces so this file does not trip the scan itself.
    assert problems("a.py", "key = '" + "AIza" + "x" * 35 + "'")
    assert problems("a.env", "123456789:" + "A" * 35)  # Telegram
    assert problems("a.md", "call 91234 " + "56789")
    chat = "13/12/26, 9:41 pm - Asha: hi\n" * 5
    assert problems("notes.txt", chat)
    assert not problems("evals/cases/x.json", chat)
    assert not problems("a.md", "call 98765 43210, budget 10000-15000")
