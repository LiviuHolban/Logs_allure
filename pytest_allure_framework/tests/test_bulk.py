import pytest

# Generate many passing tests to create larger logs.
@pytest.mark.parametrize('i', list(range(1, 101)))
def test_many_passes(test_logger, i):
    test_logger.info(f"Start scenario {i}")
    for step in range(1, 51):
        test_logger.trace(f"Scenario {i} - step {step}: tracing details...")
        if step % 10 == 0:
            test_logger.debug(f"Scenario {i} - step {step}: checkpoint")
    test_logger.info(f"End scenario {i}")
    assert True
