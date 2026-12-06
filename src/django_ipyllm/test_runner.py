# Copyright 2026 Juan Pablo de la Cruz Gutiérrez
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Drop into an IPython session (with ipyllm preloaded) when tests fail."""

import logging
import sys

from django.test.runner import DiscoverRunner

logger = logging.getLogger(__name__)

HEADER = (
    "django-ipyllm: the test run failed.\n"
    "The namespace has 'failures' (test, traceback[, sql log]) pairs and "
    "'tb_text'; ipyllm is preloaded, so %llm and friends work right away."
)


class IpyllmTestRunner(DiscoverRunner):
    """Open a blocking IPython session after a failing test run.

    Opt in with ``TEST_RUNNER = "django_ipyllm.test_runner.IpyllmTestRunner"``.
    The session runs after the suite finishes, with the failed tests in the
    namespace; the run's exit status is passed through unchanged. Environments
    without a TTY are skipped as well.
    """

    def run_suite(self, suite, **kwargs):
        result = super().run_suite(suite, **kwargs)
        if not result.wasSuccessful():
            if not sys.stdin.isatty():
                logger.warning("django-ipyllm: no terminal attached; skipping debug shell")
                return result
            import ipyllm

            # Kept as a local on purpose: ipyllm.embed() captures this
            # frame's locals (failures, tb_text) for the new shell.
            failures = result.failures + result.errors
            # Index instead of unpacking: Django >= 6.1 (--debug-sql)
            # appends the SQL log to each (test, traceback) pair.
            tb_text = "\n\n".join(entry[1] for entry in failures)  # noqa: F841
            ipyllm.embed(header=HEADER)
        return result