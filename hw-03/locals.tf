locals {
  stand = "${var.prefix}-${var.env}"

  common_labels = {
    env   = var.env
    owner = var.prefix
  }
}
