terraform {
  required_version = ">= 1.5.0"

  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
  }
}

# Блок пустой намеренно: ключ и идентификаторы приходят из YC_* переменных окружения,
# иначе validate в пайплайне падает на отсутствующем файле ключа
provider "yandex" {}
