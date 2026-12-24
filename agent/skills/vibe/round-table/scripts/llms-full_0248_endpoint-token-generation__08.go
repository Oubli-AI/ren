// server.go
package main

import (
  "encoding/json"
  "io"
  "log"
  "net/http"
  "os"
  "slices"

  "github.com/google/uuid"
  "github.com/livekit/protocol/auth"
  "github.com/livekit/protocol/livekit"
)

// TODO: Replace with the names of the agents that a client can dispatch.
var allowedAgents = []string{"my-agent"}

type User struct {
  ID   string
  Name string
}

type TokenSourceRequest struct {
  RoomName              string                     `json:"room_name"`
  ParticipantName       string                     `json:"participant_name"`
  ParticipantMetadata   string                     `json:"participant_metadata"`
  ParticipantAttributes map[string]string          `json:"participant_attributes"`
  RoomConfig            *livekit.RoomConfiguration `json:"room_config"`
}

type TokenSourceResponse struct {
  ServerURL        string `json:"server_url"`
  ParticipantToken string `json:"participant_token"`
}

// TODO: Before you deploy, replace this with the authentication for your app.
// Return the user for a valid request, or nil.
// This placeholder accepts every request as a new user.
func authenticate(r *http.Request) *User {
  return &User{ID: "quickstart-" + uuid.NewString(), Name: "quickstart-username"}
}

// TODO: Before you deploy, replace this with the rule for which
// rooms a user can join. This placeholder allows every room.
func canJoinRoom(user *User, roomName string) bool {
  return true
}

func writeJSON(w http.ResponseWriter, status int, v any) {
  w.Header().Set("Content-Type", "application/json")
  w.WriteHeader(status)
  json.NewEncoder(w).Encode(v)
}

func writeError(w http.ResponseWriter, status int, message string) {
  writeJSON(w, status, map[string]string{"error": message})
}

func main() {
  http.HandleFunc("POST /getToken", func(w http.ResponseWriter, r *http.Request) {
    user := authenticate(r)
    if user == nil {
      writeError(w, http.StatusUnauthorized, "Unauthorized")
      return
    }

    var body TokenSourceRequest
    if err := json.NewDecoder(r.Body).Decode(&body); err != nil && err != io.EOF {
      writeError(w, http.StatusBadRequest, "Invalid request body")
      return
    }

    // Check that the user can join the requested room. Without a room name, create a new room.
    roomName := body.RoomName
    if roomName == "" {
      roomName = "room-" + uuid.NewString()
    } else if !canJoinRoom(user, roomName) {
      writeError(w, http.StatusForbidden, "Forbidden")
      return
    }

    at := auth.NewAccessToken(os.Getenv("LIVEKIT_API_KEY"), os.Getenv("LIVEKIT_API_SECRET"))
    at.AddGrant(&auth.VideoGrant{
      RoomJoin: true,
      Room:     roomName,
    })

    // The identity comes from the authenticated user, not from the request.
    at.SetIdentity(user.ID)

    // The client sets these values. Don't use them for roles or permissions.
    if body.ParticipantName != "" {
      at.SetName(body.ParticipantName)
    } else {
      at.SetName(user.Name)
    }
    at.SetMetadata(body.ParticipantMetadata)
    at.SetAttributes(body.ParticipantAttributes)

    // Validate `room_config`. Copy only the fields that your app allows.
    if agents := body.RoomConfig.GetAgents(); len(agents) > 0 {
      agent := agents[0]
      if !slices.Contains(allowedAgents, agent.GetAgentName()) {
        writeError(w, http.StatusBadRequest, "Agent not allowed")
        return
      }
      // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
      if agent.GetDeployment() != "" {
        writeError(w, http.StatusBadRequest, "Deployment not allowed")
        return
      }
      at.SetRoomConfig(&livekit.RoomConfiguration{
        Agents: []*livekit.RoomAgentDispatch{{
          AgentName: agent.GetAgentName(),
          // The client sets the agent metadata. Handle it as user input in your agent.
          Metadata: agent.GetMetadata(),
        }},
      })
    }

    token, err := at.ToJWT()
    if err != nil {
      writeError(w, http.StatusInternalServerError, "Failed to create token")
      return
    }

    writeJSON(w, http.StatusCreated, TokenSourceResponse{
      ServerURL:        os.Getenv("LIVEKIT_URL"),
      ParticipantToken: token,
    })
  })

  log.Fatal(http.ListenAndServe(":3000", nil))
}

