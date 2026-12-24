aws ec2 describe-vpc-endpoint-service-configurations \
  --region <AWS_REGION> \
  --service-ids <SERVICE_ID> \
  --query "ServiceConfigurations[].{Service:ServiceId,NLBs:NetworkLoadBalancerArns,Zones:AvailabilityZones,ZoneIds:AvailabilityZoneIds}" \
  --output json

