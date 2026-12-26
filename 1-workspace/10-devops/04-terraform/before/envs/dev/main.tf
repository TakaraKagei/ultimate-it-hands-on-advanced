# dev の設定（教材用。terraform_data で、本物の資源のかわりに「設定の値」だけを持つ）
# 山田さんが dev をコピーして作った

resource "terraform_data" "network" {
  input = {
    name = "komorebi-dev-vpc"
    cidr = "10.10.0.0/16"
    tags = { project = "komorebi", env = "dev" }
  }
}

resource "terraform_data" "web" {
  count = 1
  input = {
    name    = "komorebi-dev-web-${count.index}"
    size    = "small"
    network = terraform_data.network.output.name
    tags    = { project = "komorebi", env = "dev" }
  }
}

resource "terraform_data" "db" {
  # 大きさを変えると作り直しになる資源のかわり
  triggers_replace = ["small"]
  input = {
    name        = "komorebi-dev-db"
    size        = "small"
    backup_days = 1
    tags        = { project = "komorebi", env = "dev" }
  }
}

resource "terraform_data" "logs" {
  input = {
    name           = "komorebi-dev-logs"
    retention_days = 7
    tags           = { project = "komorebi", env = "dev" }
  }
}
