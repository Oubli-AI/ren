az resource show -g <RESOURCE_GROUP> -n <RESOURCE_NAME> \
  --resource-type <RESOURCE_TYPE> \
  --query "{id:id, location:location}" -o json

