# Project 5: Monitoring & Observability

A production-ready monitoring stack with **Prometheus**, **Grafana**, **AlertManager**, and **AWS CloudWatch** — covering CPU alerts, memory alerts, and application health checks.

---

## Stack Overview

| Component | Role | Port |
|---|---|---|
| **Prometheus** | Metrics collection & storage | 9090 |
| **Grafana** | Dashboards & visualization | 3000 |
| **AlertManager** | Alert routing & notifications | 9093 |
| **Node Exporter** | Host CPU/memory/disk metrics | 9100 |
| **cAdvisor** | Container metrics | 8080 |
| **Blackbox Exporter** | HTTP/TCP/ICMP health checks | 9115 |
| **CloudWatch** | AWS-native monitoring (EC2/ALB/RDS) | — |

---

## Quick Start

```bash
# 1. Clone and enter the repo
git clone https://github.com/yourname/monitoring-observability
cd monitoring-observability

# 2. Configure environment
cp .env.example .env
# Edit .env with your Slack webhook, PagerDuty key, etc.

# 3. Start everything
chmod +x scripts/setup.sh
./scripts/setup.sh
```

Grafana opens at **http://localhost:3000** (admin / see `.env`).

---

## Alert Rules

### CPU Alerts (`prometheus/rules/cpu_alerts.yml`)
| Alert | Threshold | Duration | Severity |
|---|---|---|---|
| `HighCPUUsageWarning` | > 75% | 5 min | warning |
| `HighCPUUsageCritical` | > 90% | 2 min | critical |
| `HighCPUStealTime` | > 10% steal | 10 min | warning |
| `HighCPUIoWait` | > 20% iowait | 5 min | warning |
| `ContainerCPUThrottling` | > 25% throttled | 5 min | warning |
| `HighLoadAverage` | > 0.8/core | 10 min | warning |

### Memory Alerts (`prometheus/rules/memory_alerts.yml`)
| Alert | Threshold | Duration | Severity |
|---|---|---|---|
| `HighMemoryUsageWarning` | > 80% | 5 min | warning |
| `HighMemoryUsageCritical` | > 95% | 2 min | critical |
| `HighSwapUsage` | > 50% swap | 5 min | warning |
| `OOMKillDetected` | any OOM kill | 0 min | critical |
| `ContainerHighMemoryUsage` | > 80% of limit | 5 min | warning |
| `ContainerMemoryNearLimit` | > 95% of limit | 1 min | critical |
| `PossibleMemoryLeak` | +30% growth/hr | 30 min | warning |

### Application Health Alerts (`prometheus/rules/app_health_alerts.yml`)
| Alert | Condition | Duration | Severity |
|---|---|---|---|
| `ServiceDown` | probe fails | 1 min | critical |
| `SlowResponseTime` | > 2s response | 5 min | warning |
| `SSLCertExpiringWarning` | < 30 days | 1 hr | warning |
| `SSLCertExpiryCritical` | < 7 days | 1 hr | critical |
| `HighErrorRate` | > 5% 5xx | 5 min | warning |
| `CriticalErrorRate` | > 25% 5xx | 2 min | critical |
| `HighP95Latency` | p95 > 1s | 5 min | warning |
| `NoTrafficReceived` | 0 req/min | 10 min | warning |
| `DiskSpaceWarning` | > 80% full | 5 min | warning |
| `DiskSpaceCritical` | > 95% full | 2 min | critical |

---

## Grafana Dashboards

Pre-built dashboards auto-provision on startup:

- **CPU Overview** (`grafana/dashboards/cpu-overview.json`) — usage %, load average, per-core breakdown, container CPU
- **Memory Overview** (`grafana/dashboards/memory-overview.json`) — usage %, swap, container memory, breakdown by type
- **Application Health** (`grafana/dashboards/app-health.json`) — uptime, response times, SSL expiry, error rates, P50/P95/P99 latency, active alerts table

---

## Alert Routing

```
All alerts
├── critical → PagerDuty + #alerts-critical Slack
├── warning  → #alerts-warnings Slack
├── team: infrastructure → #team-infrastructure Slack
├── team: developers     → #team-developers Slack
└── category: security   → email to security team
```

Inhibition rules suppress lower-severity alerts when higher-severity ones fire for the same instance.

---

## CloudWatch (AWS)

`cloudwatch/cloudwatch_alarms.py` provisions alarms for:
- **EC2** — CPU warning (>75%) and critical (>90%), memory, disk
- **ALB** — 5xx error rate, unhealthy target count, P95 response time
- **RDS** — CPU, free storage (<5GB), connection count
- **Custom health checks** — Lambda function pushes pass/fail metrics and response time to CloudWatch every minute

`cloudwatch/dashboard.tf` creates a CloudWatch dashboard in Terraform.

### Provision CloudWatch alarms

```bash
pip install boto3
export AWS_REGION=us-east-1
export EC2_INSTANCE_IDS=i-0abc123,i-0def456
export SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:monitoring-alerts
python cloudwatch/cloudwatch_alarms.py
```

---

## File Structure

```
monitoring-observability/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── prometheus/
│   ├── prometheus.yml          # Scrape config + alertmanager connection
│   ├── blackbox.yml            # Blackbox exporter modules
│   └── rules/
│       ├── cpu_alerts.yml      # 6 CPU alert rules
│       ├── memory_alerts.yml   # 7 memory alert rules
│       └── app_health_alerts.yml # 11 application health rules
├── alertmanager/
│   ├── alertmanager.yml        # Routing tree + receivers
│   └── templates/
│       └── notifications.tmpl  # Slack / email templates
├── grafana/
│   ├── provisioning/
│   │   ├── datasources/datasources.yml
│   │   └── dashboards/dashboards.yml
│   └── dashboards/
│       ├── cpu-overview.json
│       ├── memory-overview.json
│       └── app-health.json
├── cloudwatch/
│   ├── cloudwatch_alarms.py    # Boto3 alarm provisioner + Lambda health check
│   └── dashboard.tf            # Terraform CloudWatch dashboard
└── scripts/
    └── setup.sh                # One-command bootstrap
```

---

## Incident Response

1. **Alert fires** → AlertManager routes based on severity and team
2. **Critical** → PagerDuty pages on-call + posts to `#alerts-critical`
3. **Warning** → Posts to `#alerts-warnings` and the relevant team channel
4. **Runbook links** are embedded in every alert annotation
5. **Dashboard links** deep-link into the relevant Grafana panel
6. **Inhibition rules** prevent alert storms (e.g. `ServiceDown` silences all other alerts for that instance)

---

## Requirements

- Docker & Docker Compose
- Python 3.9+ with `boto3` (for CloudWatch)
- Terraform 1.x (for CloudWatch dashboard provisioning)
- AWS credentials with CloudWatch and SNS permissions
