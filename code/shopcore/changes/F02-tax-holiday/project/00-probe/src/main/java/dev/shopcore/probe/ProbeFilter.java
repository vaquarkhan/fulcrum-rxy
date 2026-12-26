package dev.shopcore.probe;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import org.springframework.web.filter.OncePerRequestFilter;

/** Times every business request and subtracts the time spent blocked on synchronous downstream calls. */
final class ProbeFilter extends OncePerRequestFilter {

    /** Nanoseconds the current request thread has spent blocked on synchronous outbound calls. */
    static final ThreadLocal<long[]> BLOCKED = new ThreadLocal<>();

    private final ProbeRegistry registry;

    ProbeFilter(ProbeRegistry registry) {
        this.registry = registry;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String uri = request.getRequestURI();
        return uri.startsWith("/probe") || uri.startsWith("/actuator");
    }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        long[] blocked = new long[1];
        BLOCKED.set(blocked);
        long start = System.nanoTime();
        boolean failed = true;
        try {
            chain.doFilter(req, res);
            failed = res.getStatus() >= 500;
        } finally {
            long total = System.nanoTime() - start;
            BLOCKED.remove();
            String caller = req.getHeader(ProbeClients.CALLER_HEADER);
            registry.recordInbound(caller == null ? "external" : caller, total, total - blocked[0], failed);
        }
    }
}
