"""Tests driven by synthetic loan scenarios, including requests that must be
rejected (R3, R5, R6, R7). Expected results come from datagen/spec.py."""

import copy

import pytest

from datagen.loader import run_scenario
from datagen.scenarios import START, TEMPLATES, generate_scenarios

pytestmark = pytest.mark.data

SCENARIOS = generate_scenarios(seed=42) + generate_scenarios(seed=7)
REJECTION_CODES = {"LIMIT_REACHED", "HAS_OVERDUE", "NOT_AVAILABLE", "RENEWAL_LIMIT",
                   "LOAN_OVERDUE", "ALREADY_RETURNED", "MEMBER_INACTIVE"}


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s["name"])
def test_system_behaves_as_the_scenario_expects(scenario):
    assert run_scenario(scenario, START) == []


def test_scenarios_cover_every_template_and_rejection_code():
    assert {s["template"] for s in SCENARIOS} == set(TEMPLATES)
    expected = {step["expect"] for s in SCENARIOS for step in s["steps"] if "expect" in step}
    assert REJECTION_CODES <= expected


def test_same_seed_gives_identical_scenarios():
    assert generate_scenarios(seed=3) == generate_scenarios(seed=3)


def test_scenario_check_can_fail():
    """The oracle must be able to say 'no': change one expected result and
    the runner has to report the mismatch."""
    scenario = copy.deepcopy(next(s for s in SCENARIOS if s["template"] == "loan_limit"))
    scenario["steps"][-1]["expect"] = "OK"   # pretend the extra loan should be allowed
    assert len(run_scenario(scenario, START)) == 1
