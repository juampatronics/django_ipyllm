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

"""Drop into an IPython session (with ipyllm preloaded) when a view raises."""

import logging
import sys
import threading
import traceback

from django.conf import settings
from django.core.exceptions import MiddlewareNotUsed

logger = logging.getLogger(__name__)

HEADER = (
    "django-ipyllm: unhandled exception in a view.\n"
    "The namespace has 'request', 'exception' and 'tb_text'; ipyllm is "
    "preloaded, so %llm and friends work right away."
)


class IpyllmDebugMiddleware:
    """Open a blocking IPython session on unhandled view exceptions.

    Enabled only when ``settings.DEBUG`` is true and ``IPYLLM_DEBUG`` is not
    false; otherwise Django drops the middleware at startup
    (``MiddlewareNotUsed``). The session runs in the terminal serving
    ``runserver``: the request blocks until the shell exits, and only one
    session may be open at a time (concurrent exceptions are logged and
    skipped). Environments without a TTY are skipped as well.
    """

    def __init__(self, get_response):
        if not settings.DEBUG or not getattr(settings, "IPYLLM_DEBUG", True):
            raise MiddlewareNotUsed(
                "django_ipyllm.middleware.IpyllmDebugMiddleware needs DEBUG=True "
                "and IPYLLM_DEBUG not False."
            )
        self.get_response = get_response
        self._session_lock = threading.Lock()

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if not sys.stdin.isatty():
            logger.warning("django-ipyllm: no terminal attached; skipping debug shell")
            return
        if not self._session_lock.acquire(blocking=False):
            logger.warning("django-ipyllm: debug shell already open; skipping")
            return
        try:
            import ipyllm

            # Kept as a local on purpose: ipyllm.embed() captures this
            # frame's locals (request, exception, tb_text) for the new shell.
            tb_text = "".join(traceback.format_exception(exception))  # noqa: F841
            ipyllm.embed(header=HEADER)
        finally:
            self._session_lock.release()