# Pytest + Allure Framework with Custom Hierarchical Logging

This example project provides a **ready-to-run testing framework** that combines:

- **pytest** for test execution  
- **Allure** for rich reports and attachments  
- A **custom hierarchical logging system** (session/module/class/test scopes) with levels:
  `trace`, `debug`, `info`, `warning`, `error`, `fail`, `critical`  
- **Per-run artifact isolation** using timestamped directories  
- **Per-test log files** (plain text and HTML) similar in spirit to Robot Framework's `log.html`

# Complete instalation instruction and details in Readme.md located in 

`pytest_allure_framework\README.md`

# Run commands:

`python -B -m pytest --alluredir .\results\allure-results\`

or just

`pytest --alluredir .\results\allure-results\`

# Navigate results with allure:

`allure serve .\results\allure-results\`

# Screenshot directory with capture of logs and Allure system reports and development stages

# Total time spent on this project is less that 24 hours.
