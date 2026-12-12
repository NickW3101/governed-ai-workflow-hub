
import json
from pathlib import Path

import pytest

from hub.coordination import decide, find_duplicate, title

BOOKS = json.loads((Path(__file__).resolve().parent.parent / "examples" / "shared_books.synthetic.json").read_text())


def d(who, action, **over):
    kw = dict(tasks=BOOKS["tasks"], calendar=BOOKS["calendar"], sent_mail=BOOKS["sent_mail"])
    kw.update(over)
    return decide(who, action, **kw)


def test_completed_task_closes_instead_of_reminding():
    assert d("Acme Builders", "send thank-you note").action == "close"


def test_sent_mail_counts_as_handled():
    assert d("Fabrikam", "survey submitted").action == "close"


def test_calendar_item_prevents_duplicate():
    assert d("Contoso Homes", "interview").action == "already_scheduled"


def test_open_task_is_reminded():
    assert d("Northwind Lending", "book prep call").action == "remind"


def test_unreadable_place_is_inconclusive_not_a_memory_reminder():
    assert d("Tailspin", "follow up", sent_mail=None).action == "inconclusive"


def test_check_before_create_finds_existing():
    new = title("Book prep call", "Northwind Lending", "Writer")
    assert find_duplicate(new, BOOKS["tasks"])["title"].startswith("Book prep call")


def test_title_format_is_enforced():
    with pytest.raises(ValueError):
        find_duplicate("random title", BOOKS["tasks"])



def test_partial_word_overlap_does_not_close_a_real_reminder():
    # Regression (audit Dec 11, 2026): one shared word ("send", "Acme") used to
    # close reminders nobody had handled.
    assert d("Acme Builders", "send invoice").action != "close"
    assert d("Acme Roofing", "send thank-you note").action != "close"
