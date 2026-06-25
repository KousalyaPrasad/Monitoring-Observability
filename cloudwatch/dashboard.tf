resource "aws_cloudwatch_dashboard" "monitoring" {
  dashboard_name = "MonitoringOverview"

  dashboard_body = jsonencode({
    widgets = [

      # ── CPU Widget ──────────────────────────────────────────────────────────
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          title  = "EC2 CPU Utilization"
          view   = "timeSeries"
          stat   = "Average"
          period = 300
          metrics = [for id in var.ec2_instance_ids :
            ["AWS/EC2", "CPUUtilization", "InstanceId", id]
          ]
          yAxis = { left = { min = 0, max = 100 } }
          annotations = {
            horizontal = [
              { label = "Warning", value = 75, color = "#f89f24" },
              { label = "Critical", value = 90, color = "#d13212" }
            ]
          }
        }
      },

      # ── Memory Widget ───────────────────────────────────────────────────────
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          title  = "EC2 Memory Utilization"
          view   = "timeSeries"
          stat   = "Average"
          period = 300
          metrics = [for id in var.ec2_instance_ids :
            ["CWAgent", "mem_used_percent", "InstanceId", id]
          ]
          yAxis = { left = { min = 0, max = 100 } }
          annotations = {
            horizontal = [
              { label = "Warning", value = 80, color = "#f89f24" },
              { label = "Critical", value = 95, color = "#d13212" }
            ]
          }
        }
      },

      # ── ALB Health ──────────────────────────────────────────────────────────
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 12
        height = 6
        properties = {
          title  = "ALB - Healthy vs Unhealthy Hosts"
          view   = "timeSeries"
          stat   = "Average"
          period = 60
          metrics = [
            ["AWS/ApplicationELB", "HealthyHostCount", "LoadBalancer", var.alb_arn_suffix, { color = "#2ca02c" }],
            ["AWS/ApplicationELB", "UnHealthyHostCount", "LoadBalancer", var.alb_arn_suffix, { color = "#d13212" }]
          ]
        }
      },

      # ── ALB Response Time ───────────────────────────────────────────────────
      {
        type   = "metric"
        x      = 12
        y      = 6
        width  = 12
        height = 6
        properties = {
          title  = "ALB - P95 Response Time"
          view   = "timeSeries"
          stat   = "p95"
          period = 300
          metrics = [
            ["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", var.alb_arn_suffix]
          ]
          annotations = {
            horizontal = [{ label = "SLA Threshold", value = 2.0, color = "#d13212" }]
          }
        }
      },

      # ── Custom Health Checks ────────────────────────────────────────────────
      {
        type   = "metric"
        x      = 0
        y      = 12
        width  = 24
        height = 6
        properties = {
          title  = "Application Health Checks"
          view   = "timeSeries"
          stat   = "Average"
          period = 60
          metrics = [for endpoint in var.health_check_endpoints :
            ["CustomApp/HealthChecks", "HealthCheckPassed", "Endpoint", endpoint]
          ]
          yAxis = { left = { min = 0, max = 1 } }
        }
      }
    ]
  })
}

# ── SNS Topic for alerts ──────────────────────────────────────────────────────
resource "aws_sns_topic" "monitoring_alerts" {
  name = "monitoring-alerts"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.monitoring_alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

# ── Variables ─────────────────────────────────────────────────────────────────
variable "ec2_instance_ids" {
  type    = list(string)
  default = []
}

variable "alb_arn_suffix" {
  type = string
}

variable "alert_email" {
  type = string
}

variable "health_check_endpoints" {
  type    = list(string)
  default = []
}
