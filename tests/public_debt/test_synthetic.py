"""The synthetic data can replace the official ones: same functions, arguments and codes."""

import inspect

import pytest

from public_debt import data

LOADERS = [name for name in data.__all__ if hasattr(data.synthetic, name) and name.islower()]


def test_every_loader_of_the_notebooks_has_a_stand_in():
    official = {name for name in data.__all__ if callable(getattr(data, name))}
    assert official - set(LOADERS) == {"cache_dir", "imf_series", "repository_root"}


@pytest.mark.parametrize("name", LOADERS)
def test_a_stand_in_takes_the_same_arguments(name):
    official, synthetic = (
        inspect.signature(getattr(module, name)).parameters for module in (data, data.synthetic)
    )
    shared = {k: p.default for k, p in official.items() if k != "refresh"}
    assert shared == {k: p.default for k, p in list(synthetic.items())[: len(shared)]}
    assert all(p.default is not p.empty for p in list(synthetic.values())[len(shared) :])


def test_the_accounts_have_the_codes_of_the_official_ones():
    accounts, functions = data.synthetic.government_accounts(), data.synthetic.cofog_expenditure()
    assert set(accounts["item"]) == {*data.ITEMS, "B9"}  # with the balance
    assert set(functions["cofog"]) == set(data.COFOG)
