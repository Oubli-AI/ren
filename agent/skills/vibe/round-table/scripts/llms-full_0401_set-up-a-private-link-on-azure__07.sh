az resource update --ids "<CONNECTION_ID>" \
--set properties.privateLinkServiceConnectionState.status=Approved \
--set properties.privateLinkServiceConnectionState.description="Approved" \
-o json

