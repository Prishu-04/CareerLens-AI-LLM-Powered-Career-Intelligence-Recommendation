mock_provider "aws" {}
variables {
  region = "us-east-1"
  settings = {
    github_repository    = "example/careerlens"
    github_oidc_arn      = "arn:aws:iam::000000000000:oidc-provider/token.actions.githubusercontent.com"
    zones                = ["us-east-1a", "us-east-1b"]
    hostname             = "staging.example.invalid"
    cognito_prefix       = "example-staging-test"
    certificate_arn      = "arn:aws:acm:us-east-1:000000000000:certificate/00000000-0000-0000-0000-000000000000"
    postgres_version     = "16.9"
    session_secret_arn   = "arn:aws:secretsmanager:us-east-1:000000000000:secret:session"
    migration_secret_arn = "arn:aws:secretsmanager:us-east-1:000000000000:secret:migration"
    database_secret_arn  = "arn:aws:secretsmanager:us-east-1:000000000000:secret:app"
    alarm_topic_arn      = "arn:aws:sns:us-east-1:000000000000:alarm"
    monthly_usd          = 200
    allowed_ipv4         = "192.0.2.1/32"
  }
}
run "foundation" {
  command = plan
  assert {
    condition     = length(output.release.tasks) == 0
    error_message = "Cannot start services before approved digests exist."
  }
}
run "release" {
  command = plan
  variables {
    settings = merge(var.settings, { images = { web = "sha256:${sha256("web")}", backend = "sha256:${sha256("backend")}" } })
  }
  assert {
    condition     = length(output.release.tasks) == 4 && output.release.migration_network.awsvpcConfiguration.assignPublicIp == "DISABLED"
    error_message = "Require four task definitions and private migration networking."
  }
}
run "reject_public" {
  command = plan
  variables { settings = merge(var.settings, { allowed_ipv4 = "0.0.0.0/0" }) }
  expect_failures = [var.settings]
}
run "reject_plaintext" {
  command = plan
  variables { settings = merge(var.settings, { database_secret_arn = "invalid" }) }
  expect_failures = [var.settings]
}
run "reject_tags" {
  command = plan
  variables { settings = merge(var.settings, { images = { web = "latest", backend = "latest" } }) }
  expect_failures = [var.settings]
}
run "reject_reused_migration_secret" {
  command = plan
  variables { settings = merge(var.settings, { cache_secret_arn = var.settings.migration_secret_arn }) }
  expect_failures = [var.settings]
}
run "existing_cache" {
  command = plan
  variables { settings = merge(var.settings, { cache_secret_arn = "arn:aws:secretsmanager:us-east-1:000000000000:secret:cache" }) }
}
