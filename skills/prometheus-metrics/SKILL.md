---
name: prometheus-metrics
tags: [prometheus, metrics, monitoring]
---

# Prometheus Metrics

## Types
- Counter: only increases (requests, errors)
- Gauge: up/down (connections, memory)
- Histogram: bucketed observations (latency)
- Summary: histogram + quantiles

## Naming
`{domain}_{type}_{unit}{_total}` with labels: `method`, `path`, `status`

## RED (Services): Rate, Errors, Duration
## USE (Resources): Utilization, Saturation, Errors

## Verify
- `/metrics` returns valid Prometheus format
- All services expose RED metrics
- All resources expose USE metrics
- Grafana dashboards display correctly
- Alert rules for SLO violations
