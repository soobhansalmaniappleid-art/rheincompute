"""Emit task outcomes only. Never serialize module arguments, stdout or errors."""
import json
import os
from datetime import datetime, timezone

from ansible.plugins.callback import CallbackBase


class CallbackModule(CallbackBase):
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = "aggregate"
    CALLBACK_NAME = "rhein_events"
    CALLBACK_NEEDS_ENABLED = True

    def emit(self, result, status):
        path = os.environ.get("RHEINCOMPUTE_JOB_EVENTS_FILE")
        if not path:
            return
        # Task names come from the reviewed playbooks; result dictionaries can
        # contain credentials even when a remote command fails.
        name = " ".join(result._task.get_name().split())[:300]
        event = {"task": name, "status": status, "created_at": datetime.now(timezone.utc).isoformat()}
        with open(path, "a", encoding="utf-8") as destination:
            destination.write(json.dumps(event) + "\n")

    def v2_runner_on_ok(self, result):
        self.emit(result, "ok")

    def v2_runner_on_failed(self, result, ignore_errors=False):
        self.emit(result, "failed")

    def v2_runner_on_unreachable(self, result):
        self.emit(result, "unreachable")

    def v2_runner_on_skipped(self, result):
        self.emit(result, "skipped")
