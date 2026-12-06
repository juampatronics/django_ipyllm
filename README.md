# django-ipyllm

<a href="https://github.com/juampatronics/django_ipyllm/actions/workflows/ci.yml">
  <img src="https://img.shields.io/github/actions/workflow/status/juampatronics/django_ipyllm/ci.yml?branch=master&label=CI&logo=github" alt="CI Status"></a>
<a href="https://github.com/juampatronics/django_ipyllm/blob/master/LICENSE">
  <img src="https://img.shields.io/github/license/juampatronics/django_ipyllm?logo=github" alt="License: Apache-2.0"></a>
<a href="https://github.com/juampatronics/django_ipyllm">
  <img src="https://img.shields.io/badge/python-%3E%3D%203.11-blue" alt="Python >= 3.11"></a>
<a href="https://github.com/juampatronics/django_ipyllm">
  <img src="https://img.shields.io/badge/django-%3E%3D%205.2-blue" alt="Django >= 5.2"></a>

Companion to [ipyllm](https://github.com/juampatronics/ipyllm) — LLM-assisted
debugging for Django, for developers who already use ipyllm. Built on
[IPython](https://ipython.readthedocs.io/):

- **Middleware**: when a view raises and `DEBUG=True`, drop into a blocking
  IPython session in your terminal with `request`, `exception` and the full
  traceback in the namespace and ipyllm preloaded — ask the model about the
  live failure with `%llm`.
- **Shell**: `python manage.py shell` loads the ipyllm extension automatically
  (IPython interface), on top of Django's usual auto-imports.
- **Test runner**: opt-in `TEST_RUNNER` that drops into a blocking IPython
  session with ipyllm preloaded when a test run fails.

## Install

```console
uv add django-ipyllm   # or: pip install django-ipyllm
```

Requires Python ≥ 3.11 (matching ipyllm), Django ≥ 5.2, and a working
[llm](https://llm.datasette.io/) setup for actual model calls
(`llm models default MODEL`, `llm keys set PROVIDER`).

Then add to your settings:

```python
INSTALLED_APPS = [
    ...,
    "django_ipyllm",
]

MIDDLEWARE = [
    # First, so it sees every unhandled view exception.
    "django_ipyllm.middleware.IpyllmDebugMiddleware",
    ...,
]
```

## Usage

### Debug an exception

Run `python manage.py runserver` and hit a view that raises. Your terminal
drops into IPython:

```ipython
In [1]: exception          # the raised exception
In [2]: request.META       # the request that raised
In [3]: %llm why did this fail and how should I fix it?
```

The session blocks the request; the normal 500 response follows once you exit
(`exit()` or Ctrl-D).

### Debug failing tests

Opt in via settings:

```python
TEST_RUNNER = "django_ipyllm.test_runner.IpyllmTestRunner"
```

When the run fails, `python manage.py test` drops into IPython with
`failures` (test, traceback[, sql log]) pairs and `tb_text` in the namespace —
ask the model about the red tests with `%llm`. The exit status is passed
through unchanged.

### Shell

```console
python manage.py shell
In [1]: %llm explain the models in this project
```

## Settings

| Setting | Default | Effect |
|---|---|---|
| `IPYLLM_DEBUG` | `True` | Kill switch: set `False` to disable the middleware while keeping it installed. The middleware also requires `DEBUG=True` (otherwise Django raises `MiddlewareNotUsed` and removes it). |

## Caveats

- Blocking by design: the serving thread waits until the session exits.
- One session at a time: `runserver` is threaded; concurrent exceptions are
  logged (`django_ipyllm.middleware`) and skipped.
- Needs a TTY; non-interactive servers skip the shell.
- Async views: the embedded shell is synchronous and blocks the event loop.
- Only unhandled view exceptions trigger it; 4xx responses (e.g. `Http404`)
  are converted before `process_exception` runs.
- `manage.py shell -i python` / `-i bpython` do not load ipyllm (no extension
  support there).
- Test runner: needs a TTY too (skipped without one, e.g. CI); not usable
  with `--parallel` (workers have no terminal).