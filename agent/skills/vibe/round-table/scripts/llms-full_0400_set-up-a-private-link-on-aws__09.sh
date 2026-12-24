aws ec2 describe-vpc-endpoint-connections \
  --region <AWS_REGION> \
  --filters Name=service-id,Values=<SERVICE_ID> \
            Name=vpc-endpoint-state,Values=pendingAcceptance \
  --query "VpcEndpointConnections[].{Endpoint:VpcEndpointId,Owner:VpcEndpointOwner}" \
  --output table

