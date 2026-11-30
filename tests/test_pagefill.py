
from hub.pagefill import judge, measure_bbox_xhtml


def page(height, ymaxes):
    words = "".join(f'<word xMin="72" yMin="{y-10}" xMax="100" yMax="{y}">w{i}</word>' for i, y in enumerate(ymaxes))
    return f'<page width="612" height="{height}">{words}</page>'


def test_full_page_passes():
    pages = measure_bbox_xhtml(page(792, [100, 400, 776]))
    assert pages[0].fill_pct == 98.0 and judge(pages).ok


def test_underfilled_page_fails_with_reason():
    pages = measure_bbox_xhtml(page(792, [100, 620]))
    v = judge(pages)
    assert not v.ok and "outside" in v.reasons[0]


def test_two_pages_fail_one_page_limit():
    v = judge(measure_bbox_xhtml(page(792, [776]) + page(792, [776])))
    assert not v.ok and "2 pages" in v.reasons[0]

