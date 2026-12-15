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
    due = []
    for module in ALERTS.values():
        people = module.due(config, now)
        if people:
            due.append((module, people))
    if not due:
        return
    acquired = []
    for module, _people in due:
        key = f"alert:{module.name}"
        if not inflight.try_acquire(key):
            for held in acquired:
                inflight.release(held)
            return
        acquired.append(key)
    alerts = {}
    for module, people in due:
        span = config["alert_intervals"][module.name]
        low, high = sorted((int(span["interval_min"]), int(span["interval_max"])))
        delay = random.randint(low, high)
        when = time.time() + delay

        def mutate(data, clock=f"alert:{module.name}", due_at=when):
            data["clocks"][clock] = due_at

        update(mutate)
        alerts[module.name] = people
    tasks.put(
        {
            "function": "village_overview",
            "params": {"action": "read", "alerts": list(alerts)},
            "requester": {"kind": "alert", "alerts": alerts},
            "inflight": acquired,
        }
    )
    print(f"queued alerts {', '.join(alerts)}", flush=True)
