package dev.shopcore.probe;

import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

/** Read and reset the counters. Registered once by {@link ProbeAutoConfiguration}; never component-scanned. */
@RestController
class ProbeController {
    private final ProbeRegistry registry;
    private final String name;

    ProbeController(ProbeRegistry registry, String name) {
        this.registry = registry;
        this.name = name;
    }

    @GetMapping("/probe/metrics")
    Map<String, Object> metrics() {
        return registry.snapshot(name);
    }

    @PostMapping("/probe/reset")
    Map<String, Object> reset() {
        registry.reset();
        return Map.of("reset", true);
    }

    @GetMapping("/probe/health")
    Map<String, Object> health() {
        return Map.of("service", name, "up", true);
    }
}
