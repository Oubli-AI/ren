// TokenController.java
package com.example.api;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.google.protobuf.InvalidProtocolBufferException;
import com.google.protobuf.util.JsonFormat;
import io.livekit.server.AccessToken;
import io.livekit.server.CanPublish;
import io.livekit.server.CanSubscribe;
import io.livekit.server.RoomJoin;
import io.livekit.server.RoomName;
import livekit.LivekitAgentDispatch.RoomAgentDispatch;
import livekit.LivekitRoom.RoomConfiguration;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;
import java.util.Map;
import java.util.UUID;
// On Spring Boot 3, import com.fasterxml.jackson.databind.JsonNode.
import tools.jackson.databind.JsonNode;

@RestController
@RequestMapping("/api")
public class TokenController {

    // TODO: Replace with the names of the agents that a client can dispatch.
    private static final List<String> ALLOWED_AGENTS = List.of("my-agent");

    @Value("${livekit.api.key}")
    private String apiKey;

    @Value("${livekit.api.secret}")
    private String apiSecret;

    @Value("${livekit.url}")
    private String serverUrl;

    // TODO: Replace with the authentication for your app. Return the user for a valid
    // request, or null. This placeholder rejects every request.
    private User authenticate(String authorization) {
        return null;
    }

    // TODO: Replace with the rule for which rooms a user can join.
    // This placeholder denies every room.
    private boolean canJoinRoom(User user, String roomName) {
        return false;
    }

    @PostMapping("/token")
    public ResponseEntity<?> getToken(
            @RequestHeader(value = "Authorization", required = false) String authorization,
            @RequestBody TokenRequest request) {
        try {
            User user = authenticate(authorization);
            if (user == null) {
                return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                    .body(Map.of("error", "Unauthorized"));
            }

            // Check that the user can join the requested room. Without a room name, create a new room.
            boolean roomRequested = request.roomName() != null && !request.roomName().isEmpty();
            if (roomRequested && !canJoinRoom(user, request.roomName())) {
                return ResponseEntity.status(HttpStatus.FORBIDDEN)
                    .body(Map.of("error", "Forbidden"));
            }
            String roomName = roomRequested
                ? request.roomName()
                : "room-" + UUID.randomUUID();

            AccessToken token = new AccessToken(apiKey, apiSecret);
            // The identity comes from the authenticated user, not from the request.
            token.setIdentity(user.id());

            // The client sets these values. Don't use them for roles or permissions.
            token.setName(request.participantName() != null
                ? request.participantName()
                : user.name());
            if (request.participantMetadata() != null) {
                token.setMetadata(request.participantMetadata());
            }
            if (request.participantAttributes() != null) {
                token.getAttributes().putAll(request.participantAttributes());
            }

            token.addGrants(
                new RoomJoin(true),
                new RoomName(roomName),
                new CanPublish(true),
                new CanSubscribe(true));

            // Validate `room_config`. Copy only the fields that your app allows.
            RoomConfiguration.Builder roomConfig = RoomConfiguration.newBuilder();
            if (request.roomConfig() != null && !request.roomConfig().isNull()) {
                try {
                    JsonFormat.parser().ignoringUnknownFields()
                        .merge(request.roomConfig().toString(), roomConfig);
                } catch (InvalidProtocolBufferException e) {
                    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                        .body(Map.of("error", "Invalid room_config"));
                }
            }
            if (roomConfig.getAgentsCount() > 0) {
                RoomAgentDispatch agent = roomConfig.getAgents(0);
                if (!ALLOWED_AGENTS.contains(agent.getAgentName())) {
                    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                        .body(Map.of("error", "Agent not allowed"));
                }
                // To allow a deployment, check it against a list of allowed values and set it on the dispatch.
                if (!agent.getDeployment().isEmpty()) {
                    return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                        .body(Map.of("error", "Deployment not allowed"));
                }
                RoomAgentDispatch dispatch = RoomAgentDispatch.newBuilder()
                    .setAgentName(agent.getAgentName())
                    // The client sets the agent metadata. Handle it as user input in your agent.
                    .setMetadata(agent.getMetadata())
                    .build();
                token.setRoomConfiguration(RoomConfiguration.newBuilder().addAgents(dispatch).build());
            }

            return ResponseEntity.status(HttpStatus.CREATED).body(Map.of(
                "server_url", serverUrl,
                "participant_token", token.toJwt()));
        } catch (Exception e) {
            System.err.println("Token generation error: " + e.getMessage());
            return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(Map.of("error", "Failed to generate token"));
        }
    }

    public record User(String id, String name) {}

    // Request DTO
    public record TokenRequest(
        @JsonProperty("room_name") String roomName,
        @JsonProperty("participant_name") String participantName,
        @JsonProperty("participant_metadata") String participantMetadata,
        @JsonProperty("participant_attributes") Map<String, String> participantAttributes,
        @JsonProperty("room_config") JsonNode roomConfig) {}
}

