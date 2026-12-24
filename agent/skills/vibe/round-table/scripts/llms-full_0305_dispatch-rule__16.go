package main

import (
  "context"
  "errors"
  "fmt"

  "github.com/livekit/protocol/livekit"
  lksdk "github.com/livekit/server-sdk-go/v2"
)

func main() {

  // Specify rule type and options
  rule := &livekit.SIPDispatchRule{
    Rule: &livekit.SIPDispatchRule_DispatchRuleDirect{
      DispatchRuleDirect: &livekit.SIPDispatchRuleDirect{
        RoomName: "open-room",
      },
    },
  }

  // Create request
  request := &livekit.CreateSIPDispatchRuleRequest{
    DispatchRule: &livekit.SIPDispatchRuleInfo{
      Rule: rule,
      Name: "My dispatch rule",
    },
  }

  api, err := lksdk.NewLiveKitAPI()
  if err != nil {
    fmt.Println(err)
    return
  }

  // Execute the request
  dispatchRule, err := api.SIP().CreateSIPDispatchRule(context.Background(), request)

  if err != nil {
    var se lksdk.ServerError
    if errors.As(err, &se) {
      fmt.Printf("%s error: %s\n", se.Code(), se.Msg())
    } else {
      fmt.Println(err)
    }
  } else {
    fmt.Println(dispatchRule)
  }
}

