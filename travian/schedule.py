"""Enqueue due automations and alert checks."""

import random
import time

from travian.alerts import ALERTS
from travian.automations import AUTOMATIONS
from travian.store import load, update


def enqueue_due(tasks, inflight, now: float | None = None) -> None:
    now = time.time() if now is None else now
    config = load()
    for module in AUTOMATIONS.values():
        task = module.run(config, now)
        if task is None:
            continue
        key = f"automation:{module.name}"
        if not inflight.try_acquire(key):
            continue
        auto = config["automations"][module.name]
        low, high = sorted((int(auto["interval_min"]), int(auto["interval_max"])))
        delay = random.randint(low, high)
        when = time.time() + delay

        def mutate(data, clock=module.name, due=when):
            data["clocks"][clock] = due

        update(mutate)
        task["requester"] = {"kind": "automation", "name": module.name}
        task["inflight"] = key
        tasks.put(task)
        print(f"queued {module.name}", flush=True)
    for module in ALERTS.values():
        people = module.due(config, now)
        if not people:
            continue
        key = f"alert:{module.name}"
        if not inflight.try_acquire(key):
            continue
        span = config["alert_intervals"][module.name]
        low, high = sorted((int(span["interval_min"]), int(span["interval_max"])))
        delay = random.randint(low, high)
        when = time.time() + delay

        def mutate(data, clock=key, due_at=when):
            data["clocks"][clock] = due_at

        update(mutate)
        tasks.put(
            {
                "function": f"{module.name}_alert",
                "params": {"action": "read"},
                "requester": {"kind": "alert", "alerts": {module.name: people}},
                "inflight": key,
            }
        )
        print(f"queued {module.name}", flush=True)
