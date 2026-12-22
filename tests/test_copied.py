"""Messages the user copies from WhatsApp Web by hand."""
from faisla.parser import parse


def test_copied_messages_read_like_an_export():
    copied = parse("[9:41 pm, 13/12/2026] Asha: mera budget 15k max\ndo line\n[21:42, 13/12/2026] Dev: ok")
    export = parse("13/12/26, 9:41 pm - Asha: mera budget 15k max\ndo line\n13/12/26, 21:42 - Dev: ok")
    assert copied.messages == export.messages


def test_batches_pasted_out_of_order_and_overlapping():
    a = "[9:41 pm, 13/12/2026] Asha: budget 18k max\n[9:50 pm, 13/12/2026] Asha: hi"
    b = "[9:50 pm, 13/12/2026] Asha: hi\n[8:00 am, 14/12/2026] Asha: budget 12k max"
    chat = parse(b + "\n" + a)
    assert [m.text for m in chat.messages] == ["budget 18k max", "hi", "budget 12k max"]


def test_user_is_told_a_copy_may_be_partial():
    assert any("copied" in w for w in parse("[9:41 pm, 13/12/2026] Asha: hi").warnings)
