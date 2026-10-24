output "lb_url" {
  # слушатели и их адреса описаны множествами, по индексу их не взять,
  # поэтому разворачиваем циклом и берём единственное значение
  value = "http://${one(flatten([
    for l in yandex_lb_network_load_balancer.lb.listener : [
      for spec in l.external_address_spec : spec.address
    ]
  ]))}"
}

output "web_ips" {
  value = yandex_compute_instance.web[*].network_interface.0.nat_ip_address
}
