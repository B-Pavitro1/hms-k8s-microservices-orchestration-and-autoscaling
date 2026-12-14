variable "name" { type = string }
variable "vpc_id" { type = string }
variable "subnet_ids" { type = list(string) }
variable "node_instance_types" { type = list(string) }
variable "desired_capacity" { type = number }
variable "min_size" { type = number }
variable "max_size" { type = number }

# Placeholder module documenting the EKS control plane + managed node group.
# Wire to terraform-aws-modules/eks/aws in a real account.

output "cluster_name" { value = var.name }
output "notes" {
  value = "Provision EKS cluster ${var.name} in VPC ${var.vpc_id} with nodes ${join(",", var.node_instance_types)}"
}
