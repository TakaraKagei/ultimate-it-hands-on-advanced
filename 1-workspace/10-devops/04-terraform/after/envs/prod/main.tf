# prod：共通の部品（modules/service）を呼ぶだけ。値は terraform.tfvars に書く

variable "cidr" { type = string }
variable "web_count" { type = number }
variable "web_size" { type = string }
variable "db_size" { type = string }
variable "backup_days" { type = number }
variable "log_days" { type = number }
variable "alarm" { type = bool }
variable "extra_tags" { type = map(string) }

module "service" {
  source      = "../../modules/service"
  env         = "prod"
  cidr        = var.cidr
  web_count   = var.web_count
  web_size    = var.web_size
  db_size     = var.db_size
  backup_days = var.backup_days
  log_days    = var.log_days
  alarm       = var.alarm
  extra_tags  = var.extra_tags
}

# 前の住所（コピーした設定のときの名前）から、新しい住所へ「引っ越し」を伝える
moved {
  from = terraform_data.network
  to   = module.service.terraform_data.network
}

moved {
  from = terraform_data.web
  to   = module.service.terraform_data.web
}

moved {
  from = terraform_data.db
  to   = module.service.terraform_data.db
}

moved {
  from = terraform_data.logs
  to   = module.service.terraform_data.logs
}

moved {
  from = terraform_data.alarm
  to   = module.service.terraform_data.alarm[0]
}
