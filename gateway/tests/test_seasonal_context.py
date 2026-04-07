"""Tests for SeasonalContext service (M8.2)."""

from datetime import datetime, date

import pytest

from gateway.services.seasonal_context import SeasonalContext


@pytest.fixture
def svc():
    return SeasonalContext()


# ---------- Season detection ----------

def test_july_is_summer(svc):
    ctx = svc.get_context(now=datetime(2026, 7, 15))
    assert ctx["season"] == "summer"


def test_december_is_winter(svc):
    ctx = svc.get_context(now=datetime(2026, 12, 10))
    assert ctx["season"] == "winter"


def test_march_is_spring(svc):
    ctx = svc.get_context(now=datetime(2026, 3, 20))
    assert ctx["season"] == "spring"


def test_october_is_fall(svc):
    ctx = svc.get_context(now=datetime(2026, 10, 5))
    assert ctx["season"] == "fall"


# ---------- Seasonal produce ----------

def test_july_produce_includes_tomatoes(svc):
    ctx = svc.get_context(now=datetime(2026, 7, 15))
    assert "tomatoes" in ctx["seasonal_produce"]


def test_july_produce_includes_watermelon(svc):
    ctx = svc.get_context(now=datetime(2026, 7, 15))
    assert "watermelon" in ctx["seasonal_produce"]


# ---------- Cooking styles ----------

def test_december_cooking_styles_include_slow_cooker(svc):
    ctx = svc.get_context(now=datetime(2026, 12, 10))
    assert "slow cooker" in ctx["cooking_styles"]


def test_summer_cooking_styles_include_grilling(svc):
    ctx = svc.get_context(now=datetime(2026, 7, 15))
    assert "grilling" in ctx["cooking_styles"]


# ---------- Upcoming holidays ----------

def test_thanksgiving_week_has_thanksgiving(svc):
    # Nov 26, 2026 is Thanksgiving
    ctx = svc.get_context(now=datetime(2026, 11, 22))
    names = [h["name"] for h in ctx["upcoming_holidays"]]
    assert "Thanksgiving" in names


def test_no_holidays_mid_february(svc):
    # Feb 3 — Valentine's is 11 days away, within 14-day window
    # Use a date far from any holiday
    ctx = svc.get_context(now=datetime(2026, 6, 10))
    names = [h["name"] for h in ctx["upcoming_holidays"]]
    # June 10 — Father's Day (15th) is 5 days away
    # Actually let's pick a truly empty window: Aug 1
    ctx2 = svc.get_context(now=datetime(2026, 8, 1))
    names2 = [h2["name"] for h2 in ctx2["upcoming_holidays"]]
    assert len(names2) == 0


# ---------- Cultural celebrations ----------

def test_muslim_profile_ramadan_month(svc):
    profile = {"preferences": {"cultural_background": "muslim"}}
    ctx = svc.get_context(now=datetime(2026, 3, 15), profile=profile)
    names = [c["name"] for c in ctx["cultural_celebrations"]]
    assert "Ramadan" in names


def test_no_cultural_background_empty(svc):
    ctx = svc.get_context(now=datetime(2026, 3, 15), profile={})
    assert ctx["cultural_celebrations"] == []


def test_cultural_background_none_profile(svc):
    ctx = svc.get_context(now=datetime(2026, 3, 15), profile=None)
    assert ctx["cultural_celebrations"] == []


# ---------- School status ----------

def test_june_july_summer_break(svc):
    ctx = svc.get_context(now=datetime(2026, 7, 1))
    assert "summer break" in ctx["school_status"].lower() or "Summer break" in ctx["school_status"]


def test_august_back_to_school(svc):
    ctx = svc.get_context(now=datetime(2026, 8, 25))
    assert "back to school" in ctx["school_status"].lower() or "Back to school" in ctx["school_status"]


def test_winter_break(svc):
    ctx = svc.get_context(now=datetime(2026, 12, 23))
    assert "winter break" in ctx["school_status"].lower() or "Winter break" in ctx["school_status"]


# ---------- Prompt injection ----------

def test_prompt_injection_returns_non_empty(svc):
    result = svc.get_prompt_injection(now=datetime(2026, 7, 15))
    assert len(result) > 0
    assert "Season:" in result


def test_prompt_injection_includes_produce(svc):
    result = svc.get_prompt_injection(now=datetime(2026, 7, 15))
    assert "In-season produce" in result


# ---------- Edge cases ----------

def test_empty_profile_still_returns_season(svc):
    ctx = svc.get_context(now=datetime(2026, 7, 15), profile={})
    assert ctx["season"] == "summer"
    assert len(ctx["seasonal_produce"]) > 0


def test_profile_with_list_cultural_background(svc):
    profile = {"cultural_background": ["jewish", "chinese"]}
    ctx = svc.get_context(now=datetime(2026, 1, 20), profile=profile)
    names = [c["name"] for c in ctx["cultural_celebrations"]]
    # January — Lunar New Year should match
    assert "Lunar New Year" in names
