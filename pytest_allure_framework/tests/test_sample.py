import time
import math
import pytest

def test_basic_pass(test_logger):
    test_logger.info("This is an INFO log in a passing test.")
    test_logger.debug("Some debug detail.")
    test_logger.trace("Deep trace for troubleshooting.")
    assert 1 + 1 == 2

def test_basic_fail(test_logger):
    test_logger.warning("We are about to assert something incorrect.")
    test_logger.error("This demonstrates an ERROR level before assert.")
    assert 2 * 2 == 5

def test_basic_second_pass(test_logger):
    test_logger.warning("We are about to assert something incorrect.")
    test_logger.error("This demonstrates an ERROR level before assert.")
    test_logger.critical("This demonstrates an CRITICAL level log.")
    assert 2 * 2 == 4

def test_basic_second_fail(test_logger):
    test_logger.warning("We are about to assert something incorrect.")
    test_logger.error("This demonstrates an ERROR level before assert.")
    assert 2 * 2 == 4
    test_logger.fail("This demonstrates an FAIL level log.")
    assert 2 * 2 == 10

class TestMath:
    def test_sqrt(self, test_logger):
        n = 16
        test_logger.info(f"Compute sqrt({n})")
        time.sleep(0.01)
        assert math.isclose(math.sqrt(n), 4.0)

    @pytest.mark.parametrize('x', [0, 1, 2, 3])
    def test_square(self, test_logger, x):
        test_logger.debug(f"Calculating square for {x}")
        assert x * x == x**2
