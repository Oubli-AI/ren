aws ec2 describe-availability-zones \
  --region <AWS_REGION> \
  --query "AvailabilityZones[?ZoneId=='<SUPPORTED_AZ_ID>'].ZoneName" \
  --output text

