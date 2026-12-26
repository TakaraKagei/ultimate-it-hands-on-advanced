# 3 つの環境で共通の部品（教材用。terraform_data で「設定の値」だけを持つ）

variable "env" {
  type = string
}
variable "cidr" {
  type = string
}
variable "web_count" {
  type = number
}
variable "web_size" {
  type = string
}
variable "db_size" {
  type = string
}
variable "backup_days" {
  type = number
}
variable "log_days" {
  type = number
}
variable "alarm" {
  type    = bool
  default = true
}
variable "extra_tags" {
  type    = map(string)
  default = {}
}

locals {
  tags = merge({ project = "komorebi", env = var.env }, var.extra_tags)
}

resource "terraform_data" "network" {
  input = {
    name = "komorebi-${var.env}-vpc"
    cidr = var.cidr
    tags = local.tags
  }
}

resource "terraform_data" "web" {
  count = var.web_count
  input = {
    name    = "komorebi-${var.env}-web-${count.index}"
    size    = var.web_size
    network = terraform_data.network.output.name
    tags    = local.tags
  }
}

resource "terraform_data" "db" {
  # 大きさを変えると作り直しになる資源のかわり
  triggers_replace = [var.db_size]
  input = {
    name        = "komorebi-${var.env}-db"
    size        = var.db_size
    backup_days = var.backup_days
    tags        = local.tags
  }
}

resource "terraform_data" "logs" {
  input = {
    name           = "komorebi-${var.env}-logs"
    retention_days = var.log_days
    tags           = local.tags
  }
}

resource "terraform_data" "alarm" {
  count = var.alarm ? 1 : 0
  input = {
    name      = "komorebi-${var.env}-5xx"
    threshold = 5
    tags      = local.tags
  }
}

output "web_names" {
  value = [for w in terraform_data.web : w.output.name]
}
