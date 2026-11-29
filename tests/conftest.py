from copy import deepcopy
import pytest
from rose_route.workbench import Workbench


@pytest.fixture(scope='session')
def bench():
    return Workbench.fixture()


@pytest.fixture
def sample(bench):
    return deepcopy(bench.payload['tickets'][205])
