terraform {
  required_version = ">= 1.11, < 2"
  required_providers {
    aws = { source = "hashicorp/aws", version = "6.75.0" }
  }
  backend "s3" {
    key          = "careerlens/staging/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
}
variable "region" { type = string }
provider "aws" {
  region              = var.region
  allowed_account_ids = [split(":", var.settings.github_oidc_arn)[4]]
}
variable "settings" {
  type = object({
    github_repository    = string
    github_oidc_arn      = string
    zones                = tuple([string, string])
    hostname             = string
    certificate_arn      = string
    cognito_prefix       = string
    postgres_version     = string
    session_secret_arn   = string
    database_secret_arn  = string
    migration_secret_arn = string
    cache_secret_arn     = optional(string)
    alarm_topic_arn      = string
    monthly_usd          = number
    allowed_ipv4         = string
    images               = optional(object({ web = string, backend = string }))
  })
  validation {
    condition     = can(regex("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", var.settings.github_repository)) && can(regex("^arn:aws:iam::[0-9]{12}:oidc-provider/token.actions.githubusercontent.com$", var.settings.github_oidc_arn))
    error_message = "Require a single GitHub owner/repository and the GitHub Actions identity provider."
  }
  validation {
    condition     = length(distinct(var.settings.zones)) == 2 && alltrue([for z in var.settings.zones : startswith(z, var.region)]) && can(regex("^16[.][0-9]+$", var.settings.postgres_version)) && var.settings.monthly_usd > 0 && can(cidrnetmask(var.settings.allowed_ipv4)) && try(tonumber(split("/", var.settings.allowed_ipv4)[1]) >= 16, false)
    error_message = "Require two regional AZs, PostgreSQL 16.x, positive budget and restricted staging CIDR (/16 or narrower)."
  }
  validation {
    condition = (
      alltrue([for arn in concat([var.settings.session_secret_arn, var.settings.database_secret_arn, var.settings.migration_secret_arn], var.settings.cache_secret_arn == null ? [] : [var.settings.cache_secret_arn]) : can(regex("^arn:aws:secretsmanager:${var.region}:[0-9]{12}:secret:[a-zA-Z0-9/_+=.@-]+$", arn))]) &&
      length(distinct(compact([var.settings.session_secret_arn, var.settings.database_secret_arn, var.settings.migration_secret_arn, var.settings.cache_secret_arn]))) == (var.settings.cache_secret_arn == null ? 3 : 4) &&
      can(regex("^[a-z0-9.-]+[.][a-z]+$", var.settings.hostname)) &&
      can(regex("^arn:aws:acm:${var.region}:[0-9]{12}:certificate/[a-f0-9-]+$", var.settings.certificate_arn))
    )
    error_message = "Use secret ARNs only, distinct migration credentials and a bare DNS name."
  }
  validation {
    condition     = var.settings.images == null ? true : alltrue([for digest in var.settings.images : can(regex("^sha256:[0-9a-f]{64}$", digest))])
    error_message = "Use immutable digests."
  }
}
module "stack" {
  source = "../modules/stack"
  region = var.region
  cfg    = var.settings
}
output "release" { value = module.stack.release }
