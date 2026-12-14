output "vpc_id" { value = module.network.vpc_id }
output "cluster_name" { value = module.eks.cluster_name }
output "db_endpoint" { value = module.database.endpoint }
