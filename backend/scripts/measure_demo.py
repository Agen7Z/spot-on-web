"""Measure request latency against a synthetic journal on a loopback instance."""

import argparse
import json
from http.cookiejar import CookieJar
from statistics import quantiles
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://127.0.0.1:8080")
    parser.add_argument("--iterations", type=int, default=30)
    args = parser.parse_args()
    origin = args.origin.rstrip("/")
    parts = urlsplit(origin)
    if parts.hostname not in {"127.0.0.1", "localhost", "::1"} or parts.scheme != "http":
        parser.error("Use an HTTP loopback demo instance.")
    if args.iterations < 5:
        parser.error("Use at least five iterations.")

    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    csrf = ""

    def request(path, method="GET", payload=None):
        headers = {"X-CSRF-Token": csrf, "Origin": origin}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        query = Request(
            f"{origin}/api/v1{path}",
            method=method,
            headers=headers,
            data=json.dumps(payload).encode() if payload is not None else None,
        )
        instant = perf_counter()
        with opener.open(query, timeout=5) as response:
            body = response.read()
        return json.loads(body) if body else None, (perf_counter() - instant) * 1000

    session, _ = request("/auth/demo", "POST")
    csrf = session["csrf_token"]
    durations = {name: [] for name in ("list", "create", "edit", "delete")}
    initial = {"start_date": "2020-04-02", "end_date": "2020-04-04"}
    try:
        for index in range(args.iterations + 3):
            _, listed = request("/periods")
            period, added = request("/periods", "POST", initial)
            path = f"/periods/{period['id']}"
            _, edited = request(path, "PATCH", {**initial, "revision": period["revision"]})
            _, deleted = request(path, "DELETE")
            if index >= 3:
                for name, elapsed in zip(durations, [listed, added, edited, deleted], strict=True):
                    durations[name].append(elapsed)
    finally:
        request("/privacy/account", "DELETE", {"password": "DELETE DEMO"})

    for name, samples in durations.items():
        p95 = quantiles(samples, n=100, method="inclusive")[94]
        print(f"{name}: p95 {p95:.1f} ms across {len(samples)} requests")


if __name__ == "__main__":
    main()
