package dev.shopcore.probe;

import java.lang.management.ManagementFactory;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;

/**
 * In-process counters for one service.
 *
 * <p>inbound[caller]: requests received from that caller, total handling time, and self time
 * (handling time minus time blocked on synchronous downstream calls).
 * <br>outbound[target]: calls made to that target and the time the request thread was blocked on
 * them. For fire-and-forget deliveries only the hand-off is charged to the request path.
 *
 * <p>The harness computes Kinetic Efficiency of a cut caller->callee as
 * {@code E = callee.inbound[caller].selfNanos / caller.outbound[callee].nanos}, capped at 1.
 */
public final class ProbeRegistry {

    static final class Counter {
        final LongAdder count = new LongAdder();
        final LongAdder nanos = new LongAdder();
        final LongAdder selfNanos = new LongAdder();
        final LongAdder failures = new LongAdder();
        volatile boolean async;
    }

    private final Map<String, Counter> inbound = new ConcurrentHashMap<>();
    private final Map<String, Counter> outbound = new ConcurrentHashMap<>();
    private volatile long cpuAtReset = processCpuNanos();

    void recordInbound(String caller, long totalNanos, long selfNanos, boolean failed) {
        Counter c = inbound.computeIfAbsent(caller, k -> new Counter());
        c.count.increment();
        c.nanos.add(totalNanos);
        c.selfNanos.add(Math.max(0, selfNanos));
        if (failed) {
            c.failures.increment();
        }
    }

    public void recordOutbound(String target, long nanos, boolean async, boolean failed) {
        Counter c = outbound.computeIfAbsent(target, k -> new Counter());
        c.count.increment();
        c.nanos.add(nanos);
        c.async = async;
        if (failed) {
            c.failures.increment();
        }
    }

    public synchronized void reset() {
        inbound.clear();
        outbound.clear();
        cpuAtReset = processCpuNanos();
    }

    public Map<String, Object> snapshot(String service) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("service", service);
        out.put("inbound", dump(inbound, true));
        out.put("outbound", dump(outbound, false));
        out.put("cpuNanos", processCpuNanos() - cpuAtReset);
        Runtime rt = Runtime.getRuntime();
        out.put("heapUsedBytes", rt.totalMemory() - rt.freeMemory());
        return out;
    }

    private static Map<String, Object> dump(Map<String, Counter> m, boolean inboundSide) {
        Map<String, Object> out = new LinkedHashMap<>();
        m.forEach((k, c) -> {
            Map<String, Object> v = new LinkedHashMap<>();
            v.put("count", c.count.sum());
            v.put("nanos", c.nanos.sum());
            v.put("failures", c.failures.sum());
            if (inboundSide) {
                v.put("selfNanos", c.selfNanos.sum());
            } else {
                v.put("async", c.async);
            }
            out.put(k, v);
        });
        return out;
    }

    static long processCpuNanos() {
        var os = ManagementFactory.getOperatingSystemMXBean();
        if (os instanceof com.sun.management.OperatingSystemMXBean sun) {
            return sun.getProcessCpuTime();
        }
        return -1;
    }
}
