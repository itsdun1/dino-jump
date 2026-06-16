import pytest

from tests.sim import Sim, build_fixed_obstacles


@pytest.fixture
def fixed_sim():
    return Sim(build_fixed_obstacles())
