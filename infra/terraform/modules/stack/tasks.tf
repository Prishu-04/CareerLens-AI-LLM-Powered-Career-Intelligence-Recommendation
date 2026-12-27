resource "aws_ecs_cluster" "this" { name = local.name }
locals {
  tasks  = toset(["api", "web", "worker", "migration"])
  active = var.cfg.images == null ? toset([]) : local.tasks
  assume = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ecs-tasks.amazonaws.com" } }] })
  runtime = merge({
    STAGING_DATABASE_HOST = aws_db_instance.db.address
    APP_ENV               = "production", APP_ORIGIN = "https://${var.cfg.hostname}", LOCAL_DEV_IDENTITY_ENABLED = "false", COOKIE_SECURE = "true",
    CHAT_PROVIDER         = "disabled", DAILY_LLM_BUDGET = "0", USER_DAILY_LLM_BUDGET = "0", OBJECT_ROOT = "/tmp/private"
  }, var.cfg.cache_secret_arn == null ? { REDIS_URL = "rediss://${aws_elasticache_replication_group.cache[0].primary_endpoint_address}:6379/0" } : {})
  environment = {
    web       = { CAREERLENS_API_INTERNAL_URL = "http://api.staging.internal:8000" }
    worker    = local.runtime
    migration = merge(local.runtime, { REDIS_URL = "rediss://unused.invalid:6379/0" })
    api       = merge(local.runtime, { OIDC_ISSUER = "https://${aws_cognito_user_pool.users.endpoint}", OIDC_CLIENT_ID = aws_cognito_user_pool_client.web.id })
  }
  secrets = { for task in local.tasks : task => task == "web" ? {} : merge({
    DATABASE_URL   = task == "migration" ? var.cfg.migration_secret_arn : var.cfg.database_secret_arn
    SESSION_SECRET = var.cfg.session_secret_arn
  }, var.cfg.cache_secret_arn == null || task == "migration" ? {} : { REDIS_URL = var.cfg.cache_secret_arn }) }
  health = {
    api    = ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready',timeout=3)"]
    web    = ["CMD", "node", "-e", "fetch('http://127.0.0.1:3000/api/health/ready').then(r=>process.exit(r.ok?0:1))"]
    worker = ["CMD", "python", "-c", "import os,psycopg,sys; sys.exit(0 if psycopg.connect(os.environ['DATABASE_URL']).execute(\"SELECT 1 FROM worker_status WHERE seen > now()-interval '100 seconds'\").fetchone() else 1)"]
  }
}
resource "aws_cloudwatch_log_group" "task" {
  for_each          = local.tasks
  name              = "/ecs/${local.name}/${each.key}"
  retention_in_days = 14
}
resource "aws_iam_role" "execution" {
  for_each           = local.tasks
  name_prefix        = "${local.name}-${each.key}-exec-"
  assume_role_policy = local.assume
}
resource "aws_iam_role" "task" {
  for_each           = local.tasks
  name_prefix        = "${local.name}-${each.key}-"
  assume_role_policy = local.assume
}
resource "aws_iam_role_policy" "execution" {
  for_each = local.tasks
  role     = aws_iam_role.execution[each.key].id
  policy = jsonencode({ Version = "2012-10-17", Statement = concat([
    { Effect = "Allow", Action = ["ecr:GetAuthorizationToken"], Resource = "*" },
    { Effect = "Allow", Action = ["ecr:GetDownloadUrlForLayer", "ecr:BatchGetImage", "ecr:BatchCheckLayerAvailability"], Resource = aws_ecr_repository.image[each.key == "web" ? "web" : "backend"].arn },
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.task[each.key].arn}:*" }
  ], each.key == "web" ? [] : [{ Effect = "Allow", Action = ["secretsmanager:GetSecretValue"], Resource = values(local.secrets[each.key]) }]) })
}
resource "aws_ecs_task_definition" "task" {
  for_each                 = local.active
  family                   = "${local.name}-${each.key}"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = each.key == "web" ? "256" : "512"
  memory                   = each.key == "web" ? "1024" : "2048"
  execution_role_arn       = aws_iam_role.execution[each.key].arn
  task_role_arn            = aws_iam_role.task[each.key].arn
  skip_destroy             = true
  container_definitions = jsonencode([merge({
    name                   = each.key
    image                  = "${aws_ecr_repository.image[each.key == "web" ? "web" : "backend"].repository_url}@${each.key == "web" ? var.cfg.images.web : var.cfg.images.backend}"
    essential              = true
    readonlyRootFilesystem = true
    linuxParameters        = { capabilities = { drop = ["ALL"] } }
    environment            = [for k, v in local.environment[each.key] : { name = k, value = v }]
    secrets                = [for k, v in local.secrets[each.key] : { name = k, valueFrom = v }]
    logConfiguration       = { logDriver = "awslogs", options = { awslogs-group = aws_cloudwatch_log_group.task[each.key].name, awslogs-region = var.region, awslogs-stream-prefix = "task" } }
    }, each.key == "worker" ? { command = ["python", "-m", "careerlens.worker"] } : {},
    each.key == "migration" ? { command = ["python", "-m", "careerlens.staging"] } : {},
    each.key == "migration" ? {} : { healthCheck = { command = local.health[each.key], interval = 20, timeout = 5, retries = 3, startPeriod = 60 } },
  contains(["api", "web"], each.key) ? { portMappings = [{ containerPort = each.key == "web" ? 3000 : 8000 }] } : {})])
}
resource "aws_ecs_service" "service" {
  for_each        = setsubtract(local.active, ["migration"])
  name            = each.key
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.task[each.key].arn
  launch_type     = "FARGATE"
  desired_count   = 0
  lifecycle { ignore_changes = [desired_count, task_definition] }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = local.private_ids
    security_groups  = [aws_security_group.sg[each.key].id]
    assign_public_ip = false
  }
  dynamic "load_balancer" {
    for_each = each.key == "web" ? [1] : []
    content {
      target_group_arn = aws_lb_target_group.web.arn
      container_name   = "web"
      container_port   = 3000
    }
  }
  dynamic "service_registries" {
    for_each = each.key == "api" ? [1] : []
    content { registry_arn = aws_service_discovery_service.api.arn }
  }
  depends_on = [aws_lb_listener.tls, aws_iam_role_policy.execution]
}
output "release" {
  value = {
    alb               = aws_lb.web.dns_name
    database          = aws_db_instance.db.address
    database_id       = aws_db_instance.db.resource_id
    postgres_version  = var.cfg.postgres_version
    origin            = "https://${var.cfg.hostname}"
    tasks             = { for k, v in aws_ecs_task_definition.task : k => v.arn }
    migration_network = { awsvpcConfiguration = { subnets = local.private_ids, securityGroups = [aws_security_group.sg["migration"].id], assignPublicIp = "DISABLED" } }
    cache_group       = aws_security_group.sg["cache"].id
  }
}
