from unittest.mock import Mock

from ai_language_tutor.services.decks.daily_goal.service import DailyGoalService


def build(deck_repo: Mock, card_repo: Mock) -> DailyGoalService:
    return DailyGoalService(deck_repository=deck_repo, card_repository=card_repo)


def test_get_progress_returns_none_for_missing_or_foreign_deck() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = None
    service = build(deck_repo, Mock())

    assert service.get_progress(1, "u1") is None
    deck_repo.get_by_id.assert_called_once_with(1, "u1")


def test_get_progress_without_goal_reports_zero_and_not_reached() -> None:
    deck = Mock(id=7, daily_goal=None)
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = deck
    card_repo = Mock()
    service = build(deck_repo, card_repo)

    progress = service.get_progress(7, "u1")

    assert progress is not None
    assert progress["deck_id"] == 7
    assert progress["daily_goal"] is None
    assert progress["reviewed"] == 0
    assert progress["reached"] is False
    card_repo.count_daily_goal_counted.assert_not_called()


def test_get_progress_reports_reviewed_and_reached() -> None:
    deck = Mock(id=7, daily_goal=5)
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = deck
    card_repo = Mock()
    card_repo.count_daily_goal_counted.return_value = 5
    service = build(deck_repo, card_repo)

    progress = service.get_progress(7, "u1")

    assert progress is not None
    assert progress["daily_goal"] == 5
    assert progress["reviewed"] == 5
    assert progress["reached"] is True
    assert "msk_date" in progress


def test_get_progress_not_reached_below_goal() -> None:
    deck = Mock(id=7, daily_goal=10)
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = deck
    card_repo = Mock()
    card_repo.count_daily_goal_counted.return_value = 3
    service = build(deck_repo, card_repo)

    progress = service.get_progress(7, "u1")

    assert progress is not None
    assert progress["reviewed"] == 3
    assert progress["reached"] is False


def test_set_goal_returns_none_when_repository_reports_missing() -> None:
    deck_repo = Mock()
    deck_repo.set_daily_goal.return_value = False
    service = build(deck_repo, Mock())

    assert service.set_goal(1, "u1", 20) is None


def test_set_goal_persists_and_returns_progress() -> None:
    deck = Mock(id=3, daily_goal=20)
    deck_repo = Mock()
    deck_repo.set_daily_goal.return_value = True
    deck_repo.get_by_id.return_value = deck
    card_repo = Mock()
    card_repo.count_daily_goal_counted.return_value = 0
    service = build(deck_repo, card_repo)

    progress = service.set_goal(3, "u1", 20)

    deck_repo.set_daily_goal.assert_called_once_with(3, "u1", 20)
    assert progress is not None
    assert progress["daily_goal"] == 20


def test_set_goal_allows_removing_goal() -> None:
    deck = Mock(id=3, daily_goal=None)
    deck_repo = Mock()
    deck_repo.set_daily_goal.return_value = True
    deck_repo.get_by_id.return_value = deck
    service = build(deck_repo, Mock())

    progress = service.set_goal(3, "u1", None)

    deck_repo.set_daily_goal.assert_called_once_with(3, "u1", None)
    assert progress is not None
    assert progress["daily_goal"] is None


def test_record_review_returns_none_when_deck_missing() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = None
    card_repo = Mock()
    service = build(deck_repo, card_repo)

    assert service.record_review(1, 9, "u1") is None
    card_repo.mark_daily_goal_counted.assert_not_called()


def test_record_review_skips_when_no_goal() -> None:
    deck = Mock(id=9, daily_goal=None)
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = deck
    card_repo = Mock()
    service = build(deck_repo, card_repo)

    assert service.record_review(1, 9, "u1") is None
    card_repo.mark_daily_goal_counted.assert_not_called()


def test_record_review_marks_card_and_returns_progress() -> None:
    deck = Mock(id=9, daily_goal=5)
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = deck
    card_repo = Mock()
    card_repo.count_daily_goal_counted.return_value = 2
    service = build(deck_repo, card_repo)

    progress = service.record_review(1, 9, "u1")

    card_repo.mark_daily_goal_counted.assert_called_once()
    assert progress is not None
    assert progress["deck_id"] == 9
    assert progress["reviewed"] == 2
    assert progress["reached"] is False
