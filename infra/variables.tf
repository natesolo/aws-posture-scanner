variable "image_tag" {
  description = "Git commit tag of the image in ECR to run, e.g. e89e5e4"
  type        = string
}

variable "schedule" {
  description = "When the scan runs (EventBridge Scheduler cron, America/Chicago)"
  type        = string
  default     = "cron(0 7 * * ? *)"
}
