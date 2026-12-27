#!/usr/bin/env bash
set -euo pipefail
cluster=careerlens-staging
[[ $GITHUB_REF == refs/heads/main && $GITHUB_SHA =~ ^[a-f0-9]{40}$ ]]
account=$(aws sts get-caller-identity --query Account --output text)
registry="$account.dkr.ecr.$AWS_REGION.amazonaws.com"
tag="$GITHUB_SHA"
if [[ $1 == publish ]]; then
  docker load -i "$RUNNER_TEMP/images.tar"
  export DOCKER_CONFIG
  DOCKER_CONFIG=$(mktemp -d)
  trap 'docker logout "$registry" >/dev/null' EXIT
  aws ecr get-login-password | docker login -u AWS --password-stdin "$registry"
  for image in backend web; do
    target="$registry/$cluster/$image:$tag"
    docker tag "careerlens-p11-$image:latest" "$target"
    docker push "$target" >/dev/null
    aws ecr describe-images --repository-name "$cluster/$image" --image-ids imageTag="$tag" --query 'imageDetails[0].imageDigest' --output text
  done
  exit 0
fi
[[ $1 == rollout && $ORIGIN =~ ^https://[a-z0-9.-]+$ && -n $SNAPSHOT ]]
[[ $ORIGIN == "$(jq -er '.origin' <<< "$RELEASE")" ]]
instance=$(aws rds describe-db-instances --db-instance-identifier "$cluster" --output json)
jq -e --argjson release "$RELEASE" '
  .DBInstances[0] |
  .DBInstanceStatus == "available" and .Engine == "postgres" and
  .EngineVersion == $release.postgres_version and (.EngineVersion | startswith("16.")) and
  .Endpoint.Address == $release.database and .DbiResourceId == $release.database_id and
  .PubliclyAccessible == false and .StorageEncrypted and
  .DeletionProtection and .BackupRetentionPeriod >= 7
' <<< "$instance" >/dev/null
snapshot=$(aws rds describe-db-snapshots --db-snapshot-identifier "$SNAPSHOT" --output json)
jq -e --arg db "$cluster" --argjson release "$RELEASE" '
  .DBSnapshots[0] | .DBInstanceIdentifier == $db and .DbiResourceId == $release.database_id and
  .EngineVersion == $release.postgres_version and .Status == "available" and
  .Encrypted and .SnapshotType == "manual" and .SourceDBSnapshotIdentifier == null
' <<< "$snapshot" >/dev/null
created=$(jq -er '.DBSnapshots[0].SnapshotCreateTime | strings | select(length > 0)' <<< "$snapshot")
now=$(date +%s)
timestamp=$(date -d "$created" +%s)
(( timestamp <= now && now - timestamp < 86400 ))
declare -A tasks
for service in migration api worker web; do
  image=backend
  if [[ $service == web ]]; then image=web; fi
  digest=$(aws ecr describe-images --repository-name "$cluster/$image" --image-ids imageTag="$tag" --query 'imageDetails[0].imageDigest' --output text)
  [[ $digest =~ ^sha256:[0-9a-f]{64}$ ]]
  arn=$(jq -er --arg k "$service" '.tasks[$k]' <<< "$RELEASE")
  [[ $arn =~ ^arn:aws:ecs:$AWS_REGION:$account:task-definition/$cluster-$service:[0-9]+$ ]]
  actual=$(aws ecs describe-task-definition --task-definition "$arn" --query 'taskDefinition.containerDefinitions[0].image' --output text)
  [[ $actual == "$registry/$cluster/$image@$digest" ]]
  tasks[$service]=$arn
done
network=$(jq -ce '.migration_network | select(.awsvpcConfiguration.assignPublicIp=="DISABLED")' <<< "$RELEASE")
task=$(aws ecs run-task --cluster "$cluster" --launch-type FARGATE --task-definition "${tasks[migration]}" --network-configuration "$network" --count 1 --client-token "$GITHUB_RUN_ID" --query 'tasks[0].taskArn' --output text)
[[ $task == arn:* ]]
aws ecs wait tasks-stopped --cluster "$cluster" --tasks "$task"
[[ $(aws ecs describe-tasks --cluster "$cluster" --tasks "$task" --query 'tasks[0].containers[0].exitCode' --output text) == 0 ]]
for service in api worker web; do
  aws ecs update-service --cluster "$cluster" --service "$service" --desired-count 1 --task-definition "${tasks[$service]}" >/dev/null
  aws ecs wait services-stable --cluster "$cluster" --services "$service"
  [[ $(aws ecs describe-services --cluster "$cluster" --services "$service" --query 'services[0].taskDefinition' --output text) == "${tasks[$service]}" ]]
done
python3 scripts/phase11_smoke.py "$ORIGIN"
