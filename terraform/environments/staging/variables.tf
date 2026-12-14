variable "aws_region" {
  type    = string
  default = "us-west-2"
}
variable "azs" {
  type    = list(string)
  default = ["us-west-2a", "us-west-2b", "us-west-2c"]
}
variable "db_username" {
  type    = string
  default = "hms"
}
variable "db_password" {
  type      = string
  sensitive = true
}
