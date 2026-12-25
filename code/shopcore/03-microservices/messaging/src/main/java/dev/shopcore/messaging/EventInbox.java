package dev.shopcore.messaging;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

/**
 * Receives events. Each event id is handled once: the processed-id row and the handler's changes
 * commit in one transaction, so a redelivery after a crash is skipped.
 */
@RestController
public class EventInbox {

    /** Implemented by each service for the event types it consumes. */
    public interface Handler {
        String type();

        void handle(JsonNode payload);
    }

    private final MessagingModel.Processed processed;
    private final Map<String, Handler> handlers;
    private final ObjectMapper json;

    EventInbox(MessagingModel.Processed processed, List<Handler> handlers, ObjectMapper json) {
        this.processed = processed;
        this.handlers = handlers.stream().collect(Collectors.toMap(Handler::type, Function.identity()));
        this.json = json;
    }

    @PostMapping("/events")
    @Transactional
    public ResponseEntity<Void> receive(@RequestBody String body) throws Exception {
        JsonNode env = json.readTree(body);
        String id = env.path("id").asText();
        String type = env.path("type").asText();
        if (id.isEmpty() || type.isEmpty()) {
            return ResponseEntity.badRequest().build();
        }
        if (processed.existsById(id)) {
            return ResponseEntity.ok().build();          // duplicate delivery
        }
        Handler h = handlers.get(type);
        if (h != null) {
            h.handle(env.path("payload"));
        }
        processed.save(new MessagingModel.ProcessedEvent(id));
        return ResponseEntity.accepted().build();
    }
}
