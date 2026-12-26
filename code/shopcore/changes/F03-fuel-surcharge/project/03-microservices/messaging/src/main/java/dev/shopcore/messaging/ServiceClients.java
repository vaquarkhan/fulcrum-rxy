package dev.shopcore.messaging;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import dev.shopcore.probe.ProbeClients;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Function;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

/** Synchronous request/response to another service, with remote problems re-raised by status and code. */
public class ServiceClients {

    public static class RemoteProblem extends RuntimeException {
        private final int status;
        private final String code;

        public RemoteProblem(int status, String code, String detail) {
            super(detail);
            this.status = status;
            this.code = code;
        }

        public int status() {
            return status;
        }

        public String code() {
            return code;
        }
    }

    private final ProbeClients probe;
    private final Subscriptions subs;
    private final ObjectMapper json;
    private final Map<String, RestClient> clients = new ConcurrentHashMap<>();

    ServiceClients(ProbeClients probe, Subscriptions subs, ObjectMapper json) {
        this.probe = probe;
        this.subs = subs;
        this.json = json;
    }

    public <T> T get(String service, String uri, Class<T> type, Object... vars) {
        return call(service, c -> c.get().uri(uri, vars).retrieve().body(type));
    }

    public <T> T post(String service, String uri, Object body, Class<T> type, Object... vars) {
        return call(service, c -> c.post().uri(uri, vars).body(body).retrieve().body(type));
    }

    public void delete(String service, String uri, Object... vars) {
        call(service, c -> c.delete().uri(uri, vars).retrieve().toBodilessEntity());
    }

    private <T> T call(String service, Function<RestClient, T> fn) {
        RestClient c = clients.computeIfAbsent(service, s -> probe.sync(s, subs.endpoint(s)));
        try {
            return fn.apply(c);
        } catch (HttpStatusCodeException e) {
            String code = "remote-error";
            String detail = service + " returned " + e.getStatusCode().value();
            try {
                JsonNode n = json.readTree(e.getResponseBodyAsString());
                code = n.path("title").asText(code);
                detail = n.path("detail").asText(detail);
            } catch (Exception ignored) {
                // keep generic message
            }
            throw new RemoteProblem(e.getStatusCode().is5xxServerError() ? 502 : e.getStatusCode().value(), code, detail);
        } catch (ResourceAccessException e) {
            throw new RemoteProblem(503, "dependency-unavailable", service + " is unavailable");
        }
    }
}
