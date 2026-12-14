terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

module "network" {
  source = "../../modules/network"
  name   = "hms-production"
  cidr   = "10.30.0.0/16"
  azs    = var.azs
}

module "eks" {
  source              = "../../modules/eks"
  name                = "hms-production"
  vpc_id              = module.network.vpc_id
  subnet_ids          = module.network.private_subnet_ids
  node_instance_types = ["m5.large"]
  desired_capacity    = 4
  min_size            = 3
  max_size            = 8
}

module "database" {
  source         = "../../modules/database"
  name           = "hms-production"
  engine         = "postgres"
  instance_class = "db.r5.large"
  username       = var.db_username
  password       = var.db_password
}
