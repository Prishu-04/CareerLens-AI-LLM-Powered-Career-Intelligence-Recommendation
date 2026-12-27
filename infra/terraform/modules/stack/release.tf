resource "aws_iam_role" "github" {
  for_each = toset(["publish", "rollout"])
  name     = "${local.name}-${each.key}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = "sts:AssumeRoleWithWebIdentity", Principal = { Federated = var.cfg.github_oidc_arn },
    Condition = { StringEquals = {
      "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
      "token.actions.githubusercontent.com:sub" = "repo:${var.cfg.github_repository}:environment:staging"
    } }
  }] })
}
resource "aws_iam_role_policy" "publish" {
  role = aws_iam_role.github["publish"].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
    { Effect = "Allow", Action = ["ecr:BatchCheckLayerAvailability", "ecr:CompleteLayerUpload", "ecr:InitiateLayerUpload", "ecr:PutImage", "ecr:UploadLayerPart", "ecr:DescribeImages", "ecr:BatchGetImage"], Resource = [for r in aws_ecr_repository.image : r.arn] }
  ] })
}
resource "aws_iam_role_policy" "rollout" {
  count = var.cfg.images == null ? 0 : 1
  role  = aws_iam_role.github["rollout"].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = "ecr:DescribeImages", Resource = [for r in aws_ecr_repository.image : r.arn] },
    { Effect = "Allow", Action = ["rds:DescribeDBInstances"], Resource = aws_db_instance.db.arn },
    { Effect = "Allow", Action = ["rds:DescribeDBSnapshots", "ecs:DescribeTaskDefinition"], Resource = "*" },
    { Effect = "Allow", Action = "ecs:RunTask", Resource = aws_ecs_task_definition.task["migration"].arn, Condition = { ArnEquals = { "ecs:cluster" = aws_ecs_cluster.this.arn } } },
    { Effect = "Allow", Action = "ecs:DescribeTasks", Resource = "${replace(aws_ecs_cluster.this.arn, ":cluster/", ":task/")}/*" },
    { Effect = "Allow", Action = ["ecs:UpdateService", "ecs:DescribeServices"], Resource = [for s in aws_ecs_service.service : s.id] },
    { Effect = "Allow", Action = "iam:PassRole", Resource = concat([for r in aws_iam_role.execution : r.arn], [for r in aws_iam_role.task : r.arn]), Condition = { StringEquals = { "iam:PassedToService" = "ecs-tasks.amazonaws.com" } } }
  ] })
}
