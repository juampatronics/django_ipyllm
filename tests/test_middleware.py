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

import sys

import pytest
from django.core.exceptions import MiddlewareNotUsed
from django.test import override_settings

from django_ipyllm.middleware import IpyllmDebugMiddleware


class FakeTTY:
    def isatty(self):
        return True


class NoTTY:
    def isatty(self):
        return False


def make_middleware():
    return IpyllmDebugMiddleware(get_response=lambda request: None)


def test_requires_debug():
    with override_settings(DEBUG=False), pytest.raises(MiddlewareNotUsed):
        make_middleware()


def test_requires_ipyllm_debug_setting():
    with override_settings(IPYLLM_DEBUG=False), pytest.raises(MiddlewareNotUsed):
        make_middleware()


def test_embed_sees_request_and_exception(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTTY())
    captured = {}
    monkeypatch.setattr(
        "ipyllm.embed",
        lambda header="", **kwargs: captured.update(sys._getframe(1).f_locals),
    )
    middleware = make_middleware()
    request, exception = object(), ValueError("boom")
    assert middleware.process_exception(request, exception) is None
    assert captured["request"] is request
    assert captured["exception"] is exception
    assert "boom" in captured["tb_text"]


def test_skips_without_terminal(monkeypatch):
    monkeypatch.setattr(sys, "stdin", NoTTY())
    called = []
    monkeypatch.setattr("ipyllm.embed", lambda **kwargs: called.append(kwargs))
    assert make_middleware().process_exception(object(), ValueError()) is None
    assert not called


def test_one_session_at_a_time(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTTY())
    called = []
    monkeypatch.setattr("ipyllm.embed", lambda **kwargs: called.append(kwargs))
    middleware = make_middleware()
    middleware._session_lock.acquire()
    try:
        assert middleware.process_exception(object(), ValueError()) is None
    finally:
        middleware._session_lock.release()
    assert not called