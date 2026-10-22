terraform {
  required_version = ">= 1.8"

  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "~> 0.220.0"
    }
  }
}

provider "yandex" {
  service_account_key_file = pathexpand("~/.yc-keys/poeluev-05-key.json")
  cloud_id                 = "b1gbmb2rggurul48rce3"
  folder_id                = "b1g54hpv9n4ff14vml9e"
  zone                     = "ru-central1-d"
}
