
from pathlib import Path

import pytest

from hub.board import BoardError, Participant, ReviewBoard, VendorConflict
from hub.sot_gate import FactBook

EX = Path(__file__).resolve().parent.parent / "examples"
W = Participant("writer", "vendor-a")
C = Participant("checker", "vendor-b")


@pytest.fixture
def board(tmp_path):
    clock = iter(range(1000, 2000))
    return ReviewBoard(tmp_path / "board.jsonl", FactBook.load(EX / "facts.synthetic.json"), clock=lambda: next(clock))


def post(b, text=None):
    return b.post("E-1", "Role", "https://jobs.example.com/1", W, text or (EX / "draft_v1.md").read_text())


def test_same_vendor_checker_is_rejected(board):
    post(board)
    with pytest.raises(VendorConflict):
        board.check("E-1", Participant("twin", "VENDOR-A"))


def test_full_loop_fail_revise_pass_release(board):
    post(board)
    assert board.check("E-1", C).verdict == "FAIL"
    with pytest.raises(BoardError):
        board.release("E-1")
    board.revise("E-1", W, (EX / "draft_v2.md").read_text())
    assert board.check("E-1", C).verdict == "PASS"
    assert "Partnered with developers" in board.release("E-1")


def test_frozen_entry_cannot_be_revised(board):
    post(board, (EX / "draft_v2.md").read_text())
    board.check("E-1", C)
    with pytest.raises(BoardError):
        board.revise("E-1", W, "anything")


def test_no_double_verdict_on_one_version(board):
    post(board)
    board.check("E-1", C)
    with pytest.raises(BoardError):
        board.check("E-1", C)


def test_posting_link_is_required(board):
    with pytest.raises(BoardError):
        board.post("E-2", "Role", "no link", W, "- x")


def test_only_original_writer_revises(board):
    post(board)
    board.check("E-1", C)
    with pytest.raises(BoardError):
        board.revise("E-1", Participant("other", "vendor-a"), "x")


def test_log_replay_rebuilds_state(board, tmp_path):
    post(board)
    board.check("E-1", C)
    board.revise("E-1", W, (EX / "draft_v2.md").read_text())
    board.check("E-1", C)
    rebuilt = ReviewBoard(board.log_path, board.facts)
    e = rebuilt.entries["E-1"]
    assert [v.verdict for v in e.versions] == ["FAIL", "PASS"] and e.frozen


def test_heartbeat_is_verified_by_reread(board):
    assert board.heartbeat(C) is True
    assert board.events()[-1]["type"] == "heartbeat"

