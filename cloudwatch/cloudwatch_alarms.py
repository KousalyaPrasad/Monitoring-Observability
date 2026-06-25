import boto3
import json
import os
from datetime import datetime, timedelta

# ── Configuration ─────────────────────────────────────────────────────────────
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789:monitoring-alerts")

cloudwatch = boto3.client("cloudwatch", region_name=AWS_REGION)
sns = boto3.client("sns", region_name=AWS_REGION)


# ── Helper ────────────────────────────────────────────────────────────────────
def create_alarm(
    name: str,
    metric_name: str,
    namespace: str,
    threshold: float,
    comparison: str,
    period: int,
    evaluation_periods: int,
    statistic: str = "Average",
    dimensions: list = None,
    alarm_actions: list = None,
    ok_actions: list = None,
    description: str = "",
    treat_missing: str = "missing",
):
    """Create or update a CloudWatch alarm."""
    kwargs = dict(
        AlarmName=name,
        AlarmDescription=description,
        MetricName=metric_name,
        Namespace=namespace,
        Statistic=statistic,
        Period=period,
        EvaluationPeriods=evaluation_periods,
        Threshold=threshold,
        ComparisonOperator=comparison,
        TreatMissingData=treat_missing,
        AlarmActions=alarm_actions or [SNS_TOPIC_ARN],
        OKActions=ok_actions or [SNS_TOPIC_ARN],
    )
    if dimensions:
        kwargs["Dimensions"] = dimensions
    cloudwatch.put_metric_alarm(**kwargs)
    print(f"  ✓ Alarm created: {name}")


# ── EC2 CPU Alarms ─────────────────────────────────────────────────────────────
def setup_ec2_cpu_alarms(instance_ids: list[str]):
    print("\n[CPU] Setting up EC2 CPU alarms...")
    for instance_id in instance_ids:
        dims = [{"Name": "InstanceId", "Value": instance_id}]

        # Warning
        create_alarm(
            name=f"EC2-CPU-Warning-{instance_id}",
            metric_name="CPUUtilization",
            namespace="AWS/EC2",
            threshold=75.0,
            comparison="GreaterThanThreshold",
            period=300,           # 5 minutes
            evaluation_periods=3,
            dimensions=dims,
            description=f"CPU utilization > 75% on {instance_id} for 15 min",
        )

        # Critical
        create_alarm(
            name=f"EC2-CPU-Critical-{instance_id}",
            metric_name="CPUUtilization",
            namespace="AWS/EC2",
            threshold=90.0,
            comparison="GreaterThanThreshold",
            period=120,           # 2 minutes
            evaluation_periods=3,
            dimensions=dims,
            description=f"CRITICAL: CPU utilization > 90% on {instance_id}",
        )


# ── EC2 Memory Alarms (requires CloudWatch Agent) ─────────────────────────────
def setup_ec2_memory_alarms(instance_ids: list[str]):
    print("\n[Memory] Setting up EC2 memory alarms...")
    for instance_id in instance_ids:
        dims = [{"Name": "InstanceId", "Value": instance_id}]

        # Warning
        create_alarm(
            name=f"EC2-Memory-Warning-{instance_id}",
            metric_name="mem_used_percent",
            namespace="CWAgent",
            threshold=80.0,
            comparison="GreaterThanThreshold",
            period=300,
            evaluation_periods=3,
            dimensions=dims,
            description=f"Memory usage > 80% on {instance_id}",
        )

        # Critical
        create_alarm(
            name=f"EC2-Memory-Critical-{instance_id}",
            metric_name="mem_used_percent",
            namespace="CWAgent",
            threshold=95.0,
            comparison="GreaterThanThreshold",
            period=120,
            evaluation_periods=2,
            dimensions=dims,
            description=f"CRITICAL: Memory > 95% on {instance_id}",
        )

        # Disk usage
        create_alarm(
            name=f"EC2-Disk-Warning-{instance_id}",
            metric_name="disk_used_percent",
            namespace="CWAgent",
            threshold=80.0,
            comparison="GreaterThanThreshold",
            period=300,
            evaluation_periods=3,
            dimensions=dims + [{"Name": "path", "Value": "/"}],
            description=f"Disk usage > 80% on {instance_id}",
        )


# ── Application Load Balancer Health ─────────────────────────────────────────
def setup_alb_alarms(load_balancer_arn_suffix: str, target_group_arn_suffix: str):
    print("\n[ALB] Setting up ALB health alarms...")
    alb_dims = [{"Name": "LoadBalancer", "Value": load_balancer_arn_suffix}]
    tg_dims = [
        {"Name": "LoadBalancer", "Value": load_balancer_arn_suffix},
        {"Name": "TargetGroup", "Value": target_group_arn_suffix},
    ]

    # 5xx error rate
    create_alarm(
        name="ALB-5xx-ErrorRate-Warning",
        metric_name="HTTPCode_ELB_5XX_Count",
        namespace="AWS/ApplicationELB",
        threshold=10,
        comparison="GreaterThanThreshold",
        period=300,
        evaluation_periods=2,
        statistic="Sum",
        dimensions=alb_dims,
        description="ALB returning more than 10 5xx errors per 5 minutes",
    )

    # Unhealthy target count
    create_alarm(
        name="ALB-UnhealthyTargets",
        metric_name="UnHealthyHostCount",
        namespace="AWS/ApplicationELB",
        threshold=0,
        comparison="GreaterThanThreshold",
        period=60,
        evaluation_periods=2,
        dimensions=tg_dims,
        description="One or more ALB targets are unhealthy",
        treat_missing="breaching",
    )

    # Response time P95
    create_alarm(
        name="ALB-ResponseTime-P95-Warning",
        metric_name="TargetResponseTime",
        namespace="AWS/ApplicationELB",
        threshold=2.0,
        comparison="GreaterThanThreshold",
        period=300,
        evaluation_periods=3,
        statistic="p95",
        dimensions=alb_dims,
        description="ALB P95 response time > 2 seconds",
    )


# ── RDS Alarms ────────────────────────────────────────────────────────────────
def setup_rds_alarms(db_instance_identifier: str):
    print("\n[RDS] Setting up RDS alarms...")
    dims = [{"Name": "DBInstanceIdentifier", "Value": db_instance_identifier}]

    create_alarm(
        name=f"RDS-CPU-Warning-{db_instance_identifier}",
        metric_name="CPUUtilization",
        namespace="AWS/RDS",
        threshold=80.0,
        comparison="GreaterThanThreshold",
        period=300,
        evaluation_periods=3,
        dimensions=dims,
        description=f"RDS CPU > 80% on {db_instance_identifier}",
    )

    create_alarm(
        name=f"RDS-FreeStorage-Critical-{db_instance_identifier}",
        metric_name="FreeStorageSpace",
        namespace="AWS/RDS",
        threshold=5_000_000_000,  # 5 GB
        comparison="LessThanThreshold",
        period=300,
        evaluation_periods=2,
        dimensions=dims,
        description=f"RDS free storage < 5GB on {db_instance_identifier}",
    )

    create_alarm(
        name=f"RDS-Connections-High-{db_instance_identifier}",
        metric_name="DatabaseConnections",
        namespace="AWS/RDS",
        threshold=100,
        comparison="GreaterThanThreshold",
        period=300,
        evaluation_periods=3,
        dimensions=dims,
        description=f"RDS connections > 100 on {db_instance_identifier}",
    )


# ── Lambda health check ───────────────────────────────────────────────────────
def lambda_health_check_handler(event, context):
    """
    Lambda function for application health checks.
    Triggered by EventBridge on a schedule.
    """
    import urllib.request

    endpoints = json.loads(os.getenv("HEALTH_CHECK_ENDPOINTS", "[]"))
    results = []

    for endpoint in endpoints:
        url = endpoint["url"]
        name = endpoint.get("name", url)
        try:
            start = datetime.utcnow()
            req = urllib.request.Request(url, headers={"User-Agent": "AWS-HealthCheck/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                duration_ms = (datetime.utcnow() - start).total_seconds() * 1000
                status = resp.status
                healthy = 200 <= status < 400
        except Exception as e:
            duration_ms = 10000
            status = 0
            healthy = False
            print(f"  ✗ {name}: {e}")

        # Push custom metric to CloudWatch
        cloudwatch.put_metric_data(
            Namespace="CustomApp/HealthChecks",
            MetricData=[
                {
                    "MetricName": "HealthCheckPassed",
                    "Dimensions": [{"Name": "Endpoint", "Value": name}],
                    "Value": 1 if healthy else 0,
                    "Unit": "Count",
                    "Timestamp": datetime.utcnow(),
                },
                {
                    "MetricName": "ResponseTime",
                    "Dimensions": [{"Name": "Endpoint", "Value": name}],
                    "Value": duration_ms,
                    "Unit": "Milliseconds",
                    "Timestamp": datetime.utcnow(),
                },
            ],
        )

        results.append({"endpoint": name, "healthy": healthy, "status": status, "duration_ms": round(duration_ms, 2)})

    unhealthy = [r for r in results if not r["healthy"]]
    if unhealthy:
        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=f"[ALERT] {len(unhealthy)} endpoint(s) failing health check",
            Message=json.dumps({"status": "UNHEALTHY", "failures": unhealthy}, indent=2),
        )

    return {"statusCode": 200, "body": json.dumps(results)}


# ── Main: provision all alarms ────────────────────────────────────────────────
if __name__ == "__main__":
    # Load config from environment or config file
    INSTANCE_IDS = os.getenv("EC2_INSTANCE_IDS", "i-0example123456").split(",")
    ALB_ARN_SUFFIX = os.getenv("ALB_ARN_SUFFIX", "app/my-load-balancer/1234567890abcdef")
    TG_ARN_SUFFIX = os.getenv("TG_ARN_SUFFIX", "targetgroup/my-targets/abcdef1234567890")
    RDS_IDENTIFIER = os.getenv("RDS_DB_IDENTIFIER", "my-production-db")

    print("=== Provisioning CloudWatch Alarms ===")
    setup_ec2_cpu_alarms(INSTANCE_IDS)
    setup_ec2_memory_alarms(INSTANCE_IDS)
    setup_alb_alarms(ALB_ARN_SUFFIX, TG_ARN_SUFFIX)
    setup_rds_alarms(RDS_IDENTIFIER)
    print("\n✅ All alarms provisioned successfully!")
