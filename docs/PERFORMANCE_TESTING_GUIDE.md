# Performance & Load Testing Guide

`performance-load-testing` measures latency (`p95`/`p99`), error rate, and throughput (`rps`) under safely capped workloads, tracks baseline regression %, and diagnoses bottlenecks across 7 layers.

## Safety Boundaries (Hard Rules)

- **Authorized targets only**: never load-test production or third-party hosts without written owner sign-off.
- **Hard caps**: every k6 script enforces `MAX_VUS`, `duration`, `abortOnFail` circuit breakers, and refuses non-loopback URLs unless `ALLOW_AUTHORIZED_TARGET=true`.
- **Environment parity & cost**: shared CI runners are noisy and smaller than production. Treat PR smoke runs (`<= 5 VUs`) as regression/5xx alarms, not capacity guarantees. Watch cloud egress/autoscaling costs on long staging soak runs.

## Runnable Examples

- **Local demo target**: `python3 examples/demo-app/server.py --host 127.0.0.1 --port 8089` (loopback-only stdlib HTTP server).
- **k6 PR smoke**:
  ```bash
  APP_BASE_URL=http://127.0.0.1:8089 VUS=5 \
    k6 run --summary-export quality/results/k6-smoke-summary.json examples/performance/k6/smoke.js
  ```
- **k6 staged load** (staging only): `examples/performance/k6/load.js` (`MAX_VUS=50`).
- **Apache JMeter template**:
  ```bash
  jmeter -n -t examples/performance/jmeter/taskboard-smoke.jmx \
    -Jhost=127.0.0.1 -Jport=8089 -Jvus=5 -Jduration=15 \
    -l quality/results/jmeter-smoke.jtl
  ```

`tools/quality.py` auto-ingests both k6 `--summary-export` JSON and JMeter JTL CSV files placed in `quality/results/`, renders the **Performance & Load Summary** panel in `traceability-matrix.html`, and enforces `max_perf_p95_ms`, `max_perf_p99_ms`, `max_perf_error_rate_pct`, `min_perf_rps`, and `max_perf_latency_regression_pct`.

See [`skills/performance-load-testing/references/bottleneck-playbook.md`](../skills/performance-load-testing/references/bottleneck-playbook.md) for the 7-layer bottleneck diagnosis table.
