"""Growth accounting: the components add up to the growth of GDP per capita."""

import numpy as np

from public_debt import growth
from public_debt.data import synthetic


def test_components_add_up_to_growth_every_year():
    parts = growth.decompose(synthetic.labour_and_population())
    total = parts.pop("GDP per capita")
    np.testing.assert_allclose(parts.sum(axis=1), total, atol=1e-14)


def test_each_component_is_the_growth_of_its_ratio():
    table = synthetic.labour_and_population().iloc[:1]
    table.loc[table.index[0] + 1] = table.iloc[0] * [1.0, 1.02, 1.01, 1.0, 1.05]
    year = growth.decompose(table).iloc[0]
    assert np.isclose(year["GDP per capita"], np.log(1.05))
    assert np.isclose(year["productivity per hour"], np.log(1.05 / 1.01))
    assert np.isclose(year["hours per worker"], np.log(1.01 / 1.02))
    assert np.isclose(year["employment rate (15-64)"], np.log(1.02))
    assert np.isclose(year["working-age share"], 0.0)


def test_period_averages_are_in_percent():
    parts = growth.decompose(synthetic.labour_and_population())
    average = growth.average_by_period(parts, {"early": (1996, 2000), "late": (2001, 2024)})
    np.testing.assert_allclose(average.loc["early"], 100 * parts.loc[1996:2000].mean())
    np.testing.assert_allclose(
        5 * average.loc["early"] + 24 * average.loc["late"], 100 * parts.sum()
    )
