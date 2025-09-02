from __future__ import annotations
import os
import shutil
import pytest

from framework.logger import AggregatingLogger, Scope, Level
from framework.utils import ensure_dir, now_ts, sanitize_filename, write_text
from framework.allure_integration import AllureManager

DEFAULT_RESULTS_ROOT = os.path.join(os.path.dirname(__file__), 'results')

def pytest_addoption(parser):
    parser.addoption("--results-root", action="store", default=DEFAULT_RESULTS_ROOT,
                     help="Root folder to store run artifacts (default: ./results)")

def _make_run_dir(config) -> str:
    results_root = config.getoption("--results-root")
    ts = now_ts()
    run_dir = os.path.join(results_root, ts)
    ensure_dir(run_dir)
    ensure_dir(os.path.join(run_dir, 'logs'))
    # If user did not set --alluredir, suggest one through env (allure-pytest respects ALLURE_RESULTS_DIR)
    alluredir = getattr(config.option, 'allure_report_dir', None) or getattr(config.option, 'allure_dir', None) or None
    if not alluredir:
        suggested = os.path.join(run_dir, 'allure-results')
        os.environ.setdefault('ALLURE_RESULTS_DIR', suggested)
    return run_dir

def pytest_sessionstart(session):
    run_dir = _make_run_dir(session.config)
    session.config._custom_run_dir = run_dir
    # Write pointer to latest run
    ensure_dir(os.path.join(os.path.dirname(__file__), 'results'))
    write_text(os.path.join(os.path.dirname(__file__), 'results', 'LATEST_RUN.txt'), os.path.basename(run_dir))

def pytest_configure(config):
    run_dir = getattr(config, '_custom_run_dir', None)
    if not run_dir:
        run_dir = _make_run_dir(config)
        config._custom_run_dir = run_dir
    # Initialize logger and allure manager
    config._agg_logger = AggregatingLogger(run_dir)
    allure_enabled = bool(getattr(config.option, 'allure_report_dir', None)
                          or getattr(config.option, 'allure_dir', None)
                          or os.environ.get('ALLURE_RESULTS_DIR'))
    config._allure_manager = AllureManager(enabled=allure_enabled)

@pytest.fixture(scope='session')
def run_dir(request) -> str:
    return getattr(request.config, '_custom_run_dir')

@pytest.fixture(scope='session')
def session_logger(request):
    return request.config._agg_logger

@pytest.fixture(scope='session')
def allure_manager(request):
    return request.config._allure_manager

# --- MODULE / CLASS scope logging (autouse) to demonstrate hierarchy ---

@pytest.fixture(scope="module", autouse=True)
def _module_scope_logging(request, session_logger: AggregatingLogger):
    modname = getattr(request.module, "__name__", "unknown_module")
    session_logger.info(Scope.MODULE, f"Begin module {modname}", module_name=modname)
    yield
    session_logger.info(Scope.MODULE, f"End module {modname}", module_name=modname)

@pytest.fixture(scope="class", autouse=True)
def _class_scope_logging(request, session_logger: AggregatingLogger):
    if request.cls:
        clsname = request.cls.__name__
        session_logger.debug(Scope.CLASS, f"Begin class {clsname}", class_name=clsname)
        yield
        session_logger.debug(Scope.CLASS, f"End class {clsname}", class_name=clsname)
    else:
        yield

# --- Function-scoped logger fixture used inside tests ---

@pytest.fixture(scope='function')
def test_logger(request, session_logger: AggregatingLogger, allure_manager: AllureManager):
    nodeid = request.node.nodeid
    session_logger.start_test(nodeid)
    session_logger.info(Scope.TEST, f"Starting test {nodeid}", test_id=nodeid)

    class _TestLogger:
        def __init__(self, test_id: str):
            self.test_id = test_id
        def _log(self, level: Level, msg: str):
            session_logger.log(level, Scope.TEST, msg, test_id=nodeid)
        def trace(self, msg: str): self._log(Level.TRACE, msg)
        def debug(self, msg: str): self._log(Level.DEBUG, msg)
        def info(self, msg: str): self._log(Level.INFO, msg)
        def warning(self, msg: str): self._log(Level.WARNING, msg)
        def error(self, msg: str): self._log(Level.ERROR, msg)
        def fail(self, msg: str): self._log(Level.FAIL, msg)
        def critical(self, msg: str): self._log(Level.CRITICAL, msg)

    tl = _TestLogger(nodeid)
    yield tl

    # Determine outcome from reports saved in pytest_runtest_makereport
    outcome = 'passed'
    rep = getattr(request.node, 'rep_call', None)
    if rep and rep.failed:
        outcome = 'failed'
    rep_setup = getattr(request.node, 'rep_setup', None)
    if rep_setup and rep_setup.failed:
        outcome = 'failed'
    rep_teardown = getattr(request.node, 'rep_teardown', None)
    if rep_teardown and rep_teardown.failed and outcome != 'failed':
        outcome = 'failed'

    session_logger.end_test(nodeid, outcome)
    # Attach log files to Allure (if enabled)
    log_txt = os.path.join(session_logger.logs_dir, sanitize_filename(nodeid) + '.log')
    log_html = os.path.join(session_logger.logs_dir, sanitize_filename(nodeid) + '.html')
    request.config._allure_manager.attach_file(log_txt, name='text-log')
    request.config._allure_manager.attach_file(log_html, name='html-log')


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if call.when == 'setup':
        item.rep_setup = call.result
    # Only access call.result if there was no exception
    if call.excinfo is None:
        item.rep_call = call.result
    else:
        item.rep_call = None  # or handle it differently
    if call.when == 'teardown':
        item.rep_teardown = call.result


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    logger: AggregatingLogger = item.config._agg_logger
    logger.info(Scope.SESSION, f"Setup for {item.nodeid}")

def pytest_runtest_teardown(item):
    logger: AggregatingLogger = item.config._agg_logger
    logger.debug(Scope.SESSION, f"Teardown for {item.nodeid}")

def pytest_sessionfinish(session, exitstatus):
    logger: AggregatingLogger = session.config._agg_logger
    # Write run summary HTML
    logger.write_run_html()
    # Collect Allure results into a common folder across runs
    results_root = session.config.getoption("--results-root")
    collected = ensure_dir(os.path.join(results_root, 'collected'))
    ts_name = os.path.basename(session.config._custom_run_dir)
    src = os.path.join(session.config._custom_run_dir, 'allure-results')
    if os.path.isdir(src):
        dst = os.path.join(collected, ts_name + '_allure-results')
        if os.path.exists(dst):
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
