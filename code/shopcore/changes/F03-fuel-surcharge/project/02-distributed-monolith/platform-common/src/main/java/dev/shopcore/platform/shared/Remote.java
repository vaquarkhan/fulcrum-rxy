package dev.shopcore.platform.shared;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import dev.shopcore.probe.ProbeClients;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Function;
import org.springframework.http.HttpStatusCode;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

/**
 * Synchronous calls to other services. A remote 4xx is re-thrown with the same status and problem
 * code so the caller behaves as it would in the monolith; an unreachable service becomes a 503.
 */
public class Remote {

    /** A failure reported by (or about) a remote service, re-raised with its status and code. */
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
    private final ObjectMapper json;
    private final Map<String, RestClient> clients = new ConcurrentHashMap<>();

    public Remote(ProbeClients probe, ObjectMapper json) {
        this.probe = probe;
        this.json = json;
    }

    public RestClient client(String service) {
        return clients.computeIfAbsent(service, s -> probe.sync(s, Topology.url(s)));
    }

    public <T> T get(String service, String uri, Class<T> type, Object... vars) {
        return call(service, c -> c.get().uri(uri, vars).retrieve().body(type));
    }

    public <T> T post(String service, String uri, Object body, Class<T> type, Object... vars) {
        return call(service, c -> {
            var spec = c.post().uri(uri, vars);
            if (body != null) {
                spec = spec.body(body);
            }
            return type == Void.class ? null : spec.retrieve().body(type);
        });
    }

    public void postNoBody(String service, String uri, Object body, Object... vars) {
        call(service, c -> {
            var spec = c.post().uri(uri, vars);
            if (body != null) {
                spec = spec.body(body);
            }
            spec.retrieve().toBodilessEntity();
            return null;
        });
    }

    private <T> T call(String service, Function<RestClient, T> fn) {
        try {
            return fn.apply(client(service));
        } catch (HttpStatusCodeException e) {
            throw problem(service, e.getStatusCode(), e.getResponseBodyAsString());
        } catch (ResourceAccessException e) {
            throw new RemoteProblem(503, "dependency-unavailable", service + " is unavailable");
        }
    }

    private RemoteProblem problem(String service, HttpStatusCode status, String body) {
        String code = "remote-error";
        String detail = service + " returned " + status.value();
        try {
            JsonNode n = json.readTree(body);
            if (n.hasNonNull("title")) {
                code = n.get("title").asText();
            }
            if (n.hasNonNull("detail")) {
                detail = n.get("detail").asText();
            }
        } catch (Exception ignored) {
            // non-JSON error body; keep the generic message
        }
        int s = status.is5xxServerError() ? 502 : status.value();
        return new RemoteProblem(s, code, detail);
    }
}
