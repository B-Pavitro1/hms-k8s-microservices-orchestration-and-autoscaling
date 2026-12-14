variable "aws_region" {
  type    = string
  default = "ap-southeast-2"
}
variable "azs" {
  type    = list(string)
  default = ["ap-southeast-2a", "ap-southeast-2b", "ap-southeast-2c"]
}
variable "db_username" {
  type    = string
  default = "hms"
}
variable "db_password" {
  type      = string
  sensitive = true
}
