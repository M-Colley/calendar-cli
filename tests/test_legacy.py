"""Tests for calendar_cli.legacy."""
from types import SimpleNamespace
from unittest import mock

import pytest
import vobject

from calendar_cli.legacy import todo_complete


class _FakeTask:
    def __init__(self, ical_text):
        self.instance = vobject.readOne(ical_text)
        self.saved = False
        self.completed = False
        self.copies = []

    def copy(self):
        copied = _FakeTask(self.instance.serialize())
        self.copies.append(copied)
        return copied

    def save(self):
        self.saved = True

    def complete(self):
        self.completed = True


def _make_recurring_vtodo(rrule):
    return (
        "BEGIN:VCALENDAR\r\n"
        "VERSION:2.0\r\n"
        "BEGIN:VTODO\r\n"
        "UID:test-recurring-uid\r\n"
        "SUMMARY:Recurring task\r\n"
        "DTSTART:20260101T120000\r\n"
        f"RRULE:{rrule}\r\n"
        "END:VTODO\r\n"
        "END:VCALENDAR\r\n"
    )


class TestTodoCompleteRecurring:
    @pytest.mark.parametrize(
        ("initial_rrule", "expected_rrule"),
        [
            ("FREQ=DAILY;COUNT=3", "FREQ=DAILY;COUNT=2"),
            ("FREQ=DAILY;COUNT=5;INTERVAL=2", "FREQ=DAILY;COUNT=4;INTERVAL=2"),
            ("FREQ=DAILY", "FREQ=DAILY"),
        ],
    )
    def test_updates_rrule_count_and_completes_copy(self, initial_rrule, expected_rrule):
        task = _FakeTask(_make_recurring_vtodo(initial_rrule))
        args = SimpleNamespace(nocaldav=False)

        with mock.patch("calendar_cli.legacy.todo_select", return_value=[task]):
            todo_complete(None, args)

        assert task.saved is True
        assert task.completed is False
        assert task.instance.vtodo.rrule.value == expected_rrule
        assert task.instance.vtodo.recurrence_id.params["RANGE"] == ["THISANDFUTURE"]

        assert len(task.copies) == 1
        completed_copy = task.copies[0]
        assert completed_copy.completed is True
        assert not hasattr(completed_copy.instance.vtodo, "rrule")
