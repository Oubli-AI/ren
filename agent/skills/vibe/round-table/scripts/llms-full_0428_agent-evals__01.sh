lk agent eval get EVAL_ID --draft --json > draft.json
jq .draft.definition draft.json > eval.json
# Edit eval.json
lk agent eval validate --file eval.json
lk agent eval save EVAL_ID --file eval.json --etag "$(jq -r .draft.draftEtag draft.json)"
lk agent eval publish EVAL_ID --message "Check that the agent confirms the date"

