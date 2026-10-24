resource "yandex_vpc_network" "net" {
      name = "poeluev-05-hw2-net"
}

resource "yandex_vpc_subnet" "a" {
  name           = "poeluev-05-hw2-subnet-a"
  zone           = "ru-central1-d"
  network_id     = yandex_vpc_network.net.id
  v4_cidr_blocks = ["10.15.1.0/24"]
}

resource "yandex_vpc_subnet" "b" {
  name           = "poeluev-05-hw2-subnet-b"
  zone           = "ru-central1-e"
  network_id     = yandex_vpc_network.net.id
  v4_cidr_blocks = ["10.15.2.0/24"]
}

data "yandex_compute_image" "os" {
  family = "debian-12"
}

resource "yandex_compute_instance" "web" {
  # число машин меняется только здесь; зона и подсеть выбираются по чётности номера
  count = 2

  name                      = "poeluev-05-hw2-web-${count.index + 1}"
  hostname                  = "poeluev-05-hw2-web-${count.index + 1}"
  zone                      = count.index % 2 == 0 ? "ru-central1-d" : "ru-central1-e"
  platform_id               = "standard-v3"
  allow_stopping_for_update = true

  resources {
    cores         = 2
    core_fraction = 20
    memory        = 2
  }

  scheduling_policy {
    preemptible = true
  }

  boot_disk {
    initialize_params {
      image_id = data.yandex_compute_image.os.id
      size     = 10
      type     = "network-hdd"
    }
  }

  network_interface {
    subnet_id = count.index % 2 == 0 ? yandex_vpc_subnet.a.id : yandex_vpc_subnet.b.id
    nat       = true
  }

  metadata = {
    user-data = templatefile("${path.module}/cloud-init.tpl.yaml", {
      ssh_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKFsOC8tiiz2B4Wuy90hq6l8I1jPMKEifOTKznrckgms acer@LAPTOP-PS0484HJ"
      port    = 8015
      word    = "vmlab"
    })
  }
}

resource "yandex_lb_target_group" "tg" {
  name = "poeluev-05-hw2-tg"

  dynamic "target" {
    for_each = yandex_compute_instance.web
    content {
      subnet_id = target.value.network_interface.0.subnet_id
      # внутренний адрес: с публичным nat_ip_address цели не станут HEALTHY
      address = target.value.network_interface.0.ip_address
    }
  }
}

resource "yandex_lb_network_load_balancer" "lb" {
  name = "poeluev-05-hw2-lb"

  listener {
    name        = "http"
    port        = 80
    target_port = 8015
    external_address_spec {
      ip_version = "ipv4"
    }
  }

  attached_target_group {
    target_group_id = yandex_lb_target_group.tg.id

    healthcheck {
      name = "http"
      http_options {
        port = 8015
        path = "/"
      }
    }
  }
}
