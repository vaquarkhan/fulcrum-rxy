package dev.shopcore.probe;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.concurrent.locks.LockSupport;
import org.springframework.http.client.ClientHttpRequestInterceptor;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * Builds the RestClients services use for cross-boundary calls, so every architecture is timed
 * the same way.
 *
 * <p>{@code probe.hop-delay-micros} (env {@code PROBE_HOP_DELAY_MICROS}, default 0) adds a fixed
 * wait to every remote call to model a real network hop, for example ~500 to 1000 micros for a
 * cross-AZ round trip. Localhost hides that cost; this makes it visible and is reported with
 * every result. The prepared AWS runner also runs every process on one host over 127.0.0.1, so a real
 * network is only measured when each service runs on its own host or task. The delay uses
 * LockSupport.parkNanos, whose resolution depends on the OS timer; the harness records the measured cost.
 */
public final class ProbeClients {

    public static final String CALLER_HEADER = "X-Caller";

    private final ProbeRegistry registry;
    private final String self;
    private final long hopDelayNanos;
    private final HttpClient http = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(1))
            .version(HttpClient.Version.HTTP_1_1)
            .build();

    ProbeClients(ProbeRegistry registry, String self, long hopDelayMicros) {
        this.registry = registry;
        this.self = self;
        this.hopDelayNanos = Math.max(0, hopDelayMicros) * 1_000L;
    }

    /** Client for a remote dependency. {@code async=true} marks deliveries made off the request path. */
    public RestClient client(String target, String baseUrl, boolean async) {
        return client(target, baseUrl, async, self);
    }

    /**
     * As above, but sends {@code callerTag} as the caller id. Event deliveries use "service~event" so
     * the receiver keeps their timing apart from synchronous requests by the same service.
     */
    public RestClient client(String target, String baseUrl, boolean async, String callerTag) {
        ClientHttpRequestInterceptor timing = (request, body, execution) -> {
            long t0 = System.nanoTime();
            boolean failed = true;
            try {
                if (hopDelayNanos > 0) {
                    LockSupport.parkNanos(hopDelayNanos);
                }
                var response = execution.execute(request, body);
                failed = response.getStatusCode().is5xxServerError();
                return response;
            } finally {
                long dt = System.nanoTime() - t0;
                long[] blocked = ProbeFilter.BLOCKED.get();
                if (blocked != null && !async) {
                    blocked[0] += dt;
                }
                registry.recordOutbound(target, dt, async, failed);
            }
        };
        JdkClientHttpRequestFactory factory = new JdkClientHttpRequestFactory(http);
        factory.setReadTimeout(Duration.ofSeconds(3));
        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(factory)
                .defaultHeader(CALLER_HEADER, callerTag)
                .requestInterceptor(timing)
                .build();
    }

    public RestClient sync(String target, String baseUrl) {
        return client(target, baseUrl, false);
    }

    public ProbeRegistry registry() {
        return registry;
    }
}
