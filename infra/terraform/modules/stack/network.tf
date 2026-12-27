variable "cfg" { type = any }
variable "region" { type = string }
locals {
  name  = "careerlens-staging"
  zones = { for i, z in var.cfg.zones : tostring(i) => z }
}
resource "aws_vpc" "this" {
  cidr_block           = "10.42.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
}
resource "aws_subnet" "public" {
  for_each          = local.zones
  vpc_id            = aws_vpc.this.id
  availability_zone = each.value
  cidr_block        = cidrsubnet(aws_vpc.this.cidr_block, 8, tonumber(each.key))
}
resource "aws_subnet" "private" {
  for_each          = local.zones
  vpc_id            = aws_vpc.this.id
  availability_zone = each.value
  cidr_block        = cidrsubnet(aws_vpc.this.cidr_block, 8, 10 + tonumber(each.key))
}
resource "aws_internet_gateway" "this" { vpc_id = aws_vpc.this.id }
resource "aws_eip" "this" { domain = "vpc" }
resource "aws_nat_gateway" "this" {
  subnet_id     = aws_subnet.public["0"].id
  allocation_id = aws_eip.this.id
  depends_on    = [aws_internet_gateway.this]
}
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.this.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.this.id
  }
}
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.this.id
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.this.id
  }
}
resource "aws_route_table_association" "public" {
  for_each       = aws_subnet.public
  subnet_id      = each.value.id
  route_table_id = aws_route_table.public.id
}
resource "aws_route_table_association" "private" {
  for_each       = aws_subnet.private
  subnet_id      = each.value.id
  route_table_id = aws_route_table.private.id
}
resource "aws_security_group" "sg" {
  for_each    = toset(["alb", "web", "api", "worker", "migration", "db", "cache"])
  vpc_id      = aws_vpc.this.id
  name_prefix = "${local.name}-${each.key}-"
}
locals {
  private_ids = [for s in aws_subnet.private : s.id]
  links = {
    web          = ["alb", "web", 3000]
    api          = ["web", "api", 8000]
    db           = ["api", "db", 5432]
    jobs         = ["worker", "db", 5432]
    schema       = ["migration", "db", 5432]
    cache        = ["api", "cache", 6379]
    worker_cache = ["worker", "cache", 6379]
  }
}
resource "aws_vpc_security_group_ingress_rule" "tls" {
  security_group_id = aws_security_group.sg["alb"].id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = var.cfg.allowed_ipv4
}
resource "aws_vpc_security_group_egress_rule" "https" {
  for_each          = toset(["web", "api", "worker", "migration"])
  security_group_id = aws_security_group.sg[each.key].id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}
resource "aws_vpc_security_group_ingress_rule" "internal" {
  for_each                     = local.links
  security_group_id            = aws_security_group.sg[each.value[1]].id
  referenced_security_group_id = aws_security_group.sg[each.value[0]].id
  ip_protocol                  = "tcp"
  from_port                    = each.value[2]
  to_port                      = each.value[2]
}
resource "aws_vpc_security_group_egress_rule" "internal" {
  for_each                     = local.links
  security_group_id            = aws_security_group.sg[each.value[0]].id
  referenced_security_group_id = aws_security_group.sg[each.value[1]].id
  ip_protocol                  = "tcp"
  from_port                    = each.value[2]
  to_port                      = each.value[2]
}
