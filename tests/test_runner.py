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
from types import SimpleNamespace

from django.test.runner import DiscoverRunner

from django_ipyllm.test_runner import IpyllmTestRunner


class FakeTTY:
    def isatty(self):
        return True


class NoTTY:
    def isatty(self):
        return False


def fake_result(ok, failures=()):
    return SimpleNamespace(
        wasSuccessful=lambda: ok,
        failures=list(failures),
        errors=[],
    )


def run_suite(monkeypatch, result):
    monkeypatch.setattr(DiscoverRunner, "run_suite", lambda self, suite, **kw: result)
    return IpyllmTestRunner().run_suite(None)


def test_embed_sees_failures(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTTY())
    captured = {}
    monkeypatch.setattr(
        "ipyllm.embed",
        lambda header="", **kwargs: captured.update(sys._getframe(1).f_locals),
    )
    run_suite(monkeypatch, fake_result(False, [("t", "boom")]))
    assert captured["failures"] == [("t", "boom")]
    assert "boom" in captured["tb_text"]


def test_success_does_not_embed(monkeypatch):
    monkeypatch.setattr(sys, "stdin", FakeTTY())
    called = []
    monkeypatch.setattr("ipyllm.embed", lambda **kwargs: called.append(kwargs))
    run_suite(monkeypatch, fake_result(True))
    assert not called


def test_skips_without_terminal(monkeypatch):
    monkeypatch.setattr(sys, "stdin", NoTTY())
    called = []
    monkeypatch.setattr("ipyllm.embed", lambda **kwargs: called.append(kwargs))
    run_suite(monkeypatch, fake_result(False, [("t", "boom")]))
    assert not called


def test_embed_handles_sql_log_entries(monkeypatch):
    # Django >= 6.1 (--debug-sql) stores (test, tb, sql) triples.
    monkeypatch.setattr(sys, "stdin", FakeTTY())
    captured = {}
    monkeypatch.setattr(
        "ipyllm.embed",
        lambda header="", **kwargs: captured.update(sys._getframe(1).f_locals),
    )
    run_suite(monkeypatch, fake_result(False, [("t", "boom", "select 1;")]))
    assert captured["failures"] == [("t", "boom", "select 1;")]
    assert "boom" in captured["tb_text"]