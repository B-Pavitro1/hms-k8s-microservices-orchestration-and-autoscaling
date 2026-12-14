variable "name" { type = string }
variable "engine" { type = string }
variable "instance_class" { type = string }
variable "username" { type = string }
variable "password" {
  type      = string
  sensitive = true
}

output "endpoint" { value = "${var.name}.db.internal:3306" }
output "notes" {
  value = "Provision ${var.engine} ${var.instance_class} for ${var.name}"
}
