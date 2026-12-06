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

"""``manage.py shell`` with the ipyllm extension preloaded."""

from django.core.management.commands.shell import Command as ShellCommand


class Command(ShellCommand):
    help = (
        "Runs a Python interactive interpreter. Tries to use IPython or "
        "bpython, if one of them is available. Any standard input is executed "
        "as code. The ipyllm extension is preloaded in the IPython shell."
    )

    def ipython(self, options):
        from IPython import start_ipython

        start_ipython(
            argv=["--ext=ipyllm"],
            user_ns=self.get_namespace(**options),
        )