"""Tests for the AI element itself: is the synthetic data valid, varied and private?"""

import pytest

from datagen.edge_cases import edge_case_books, edge_case_members, invalid_books
from datagen.generator import SAFE_DOMAINS, generate_dataset
from datagen.loader import load_dataset
from datagen.quality import check_privacy, check_validity, check_variety
from library.errors import ValidationError
from library.service import LibraryService

pytestmark = pytest.mark.data

SEEDS = [1, 2, 3, 42]


@pytest.fixture(scope="module")
def datasets():
    # module scope: generated once, only read by the tests below
    return {seed: generate_dataset(seed=seed) for seed in SEEDS}


def test_same_seed_gives_identical_data():
    assert generate_dataset(seed=5) == generate_dataset(seed=5)


def test_different_seeds_give_different_data():
    assert generate_dataset(seed=5)["books"] != generate_dataset(seed=6)["books"]


# ----- validity -----
@pytest.mark.parametrize("seed", SEEDS)
def test_all_generated_records_are_accepted_by_the_system(datasets, seed):
    validity = check_validity(datasets[seed])
    assert validity["books_valid_pct"] == 100.0
    assert validity["members_valid_pct"] == 100.0
    assert validity["loans_valid_pct"] == 100.0, validity["rejection_reasons"]


def test_validity_check_detects_the_naive_generator():
    """The replay oracle must be able to fail: the naive generator ignores the
    overdue rule, so the system has to reject some of its loans."""
    validity = check_validity(generate_dataset(seed=42, respect_overdue_rule=False))
    assert validity["loans_valid_pct"] < 100.0
    assert set(validity["rejection_reasons"]) == {"HAS_OVERDUE"}


def test_isbns_are_unique(datasets):
    for data in datasets.values():
        isbns = [b["isbn"] for b in data["books"]]
        assert len(isbns) == len(set(isbns))


# ----- variety -----
@pytest.mark.parametrize("seed", SEEDS)
def test_data_is_varied(datasets, seed):
    variety = check_variety(datasets[seed])
    assert variety["unique_authors_pct"] >= 95
    assert variety["names_with_turkish_letters_pct"] >= 30   # Turkish locale really used
    assert set(variety["member_types"]) == {"student", "staff"}
    assert 20 <= variety["loans_returned_pct"] <= 90           # both open and returned loans


# ----- privacy -----
@pytest.mark.parametrize("seed", SEEDS)
def test_data_is_privacy_safe(datasets, seed):
    privacy = check_privacy(datasets[seed])
    assert privacy["emails_on_reserved_domains_pct"] == 100.0
    assert privacy["emails_on_real_providers"] == 0
    assert privacy["duplicate_emails"] == 0
    assert privacy["extra_personal_fields"] == []   # no phone, address, birth date...


def test_reserved_domains_are_the_rfc_2606_ones():
    assert SAFE_DOMAINS == ("example.com", "example.org", "example.net")


# ----- edge cases -----
@pytest.mark.parametrize("book", edge_case_books(), ids=lambda b: b["case"])
def test_edge_case_books_are_accepted(book):
    svc = LibraryService()
    stored = svc.add_book(book["isbn"], book["title"], book["author"], book["year"], book["copies"],
                          current_year=2026)
    assert stored.title == book["title"]


@pytest.mark.parametrize("book", invalid_books(), ids=lambda b: b["case"])
def test_invalid_edge_case_books_are_rejected(book):
    svc = LibraryService()
    with pytest.raises(ValidationError) as error:
        svc.add_book(book["isbn"], book["title"], book["author"], book["year"], book["copies"],
                     current_year=2026)
    assert error.value.code == book["expected"]


def test_edge_case_members_are_accepted():
    data = {"books": [], "members": edge_case_members(), "loans": []}
    _service, rejected = load_dataset(data)
    assert rejected == []
