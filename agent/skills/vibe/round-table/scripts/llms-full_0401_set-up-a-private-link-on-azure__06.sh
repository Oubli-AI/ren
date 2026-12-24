az resource show --ids "<AZURE_RESOURCE_ID>" \
--query "properties.privateEndpointConnections[?properties.privateLinkServiceConnectionState.status=='Pending'].{name:name, id:id, description:properties.privateLinkServiceConnectionState.description}" \
-o json

