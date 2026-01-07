import sys
import os
import pytest

# Add parent directory to path so we can import app
sys.path.append(os.path.join(os.path.dirname(__file__), "../backend"))

from app import match_intent

def test_match_fees():
    intent = match_intent("what are the fees?")
    assert intent == "show_fees"

def test_match_schedule():
    intent = match_intent("show me the schedule")
    assert intent == "show_schedule"

def test_match_unknown():
    intent = match_intent("random gibberish 12345")
    assert intent is None
