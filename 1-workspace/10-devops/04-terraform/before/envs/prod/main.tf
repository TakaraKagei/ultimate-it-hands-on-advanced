# prod の設定（教材用。terraform_data で、本物の資源のかわりに「設定の値」だけを持つ）
# 山田さんが dev をコピーして作った

resource "terraform_data" "network" {
  input = {
    name = "komorebi-prod-vpc"
    cidr = "10.30.0.0/16"
    tags = { project = "komorebi", env = "prod", owner = "web" }
  }
}

resource "terraform_data" "web" {
  count = 3
  input = {
    name    = "komorebi-prod-web-${count.index}"
    size    = "large"
    network = terraform_data.network.output.name
    tags    = { project = "komorebi", env = "prod", owner = "web" }
  }
}

resource "terraform_data" "db" {
  # 大きさを変えると作り直しになる資源のかわり
  triggers_replace = ["large"]
  input = {
    name        = "komorebi-prod-db"
    size        = "large"
    backup_days = 1
    tags        = { project = "komorebi", env = "prod", owner = "web" }
  }
}

resource "terraform_data" "logs" {
  input = {
    name           = "komorebi-prod-logs"
    retention_days = 7
    tags           = { project = "komorebi", env = "prod", owner = "web" }
  }
}

resource "terraform_data" "alarm" {
  input = {
    name      = "komorebi-prod-5xx"
    threshold = 5
    tags      = { project = "komorebi", env = "prod", owner = "web" }
  }
}
