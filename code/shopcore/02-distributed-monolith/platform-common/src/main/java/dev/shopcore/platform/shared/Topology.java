package dev.shopcore.platform.shared;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Where every service lives. Compiled into every service (a second shared-library coupling):
 * adding or moving a service means rebuilding all of them. Override with &lt;SERVICE&gt;_URL.
 */
public final class Topology {
    private Topology() {
    }

    public static final int DB_TCP_PORT = 9092;

    public static final Map<String, Integer> PORTS = new LinkedHashMap<>();

    static {
        PORTS.put("dm-database", 9100);
        PORTS.put("dm-customer", 9101);
        PORTS.put("dm-catalog", 9102);
        PORTS.put("dm-price", 9103);
        PORTS.put("dm-promotion", 9104);
        PORTS.put("dm-tax", 9105);
        PORTS.put("dm-inventory", 9106);
        PORTS.put("dm-cart", 9107);
        PORTS.put("dm-checkout", 9108);
        PORTS.put("dm-order", 9109);
        PORTS.put("dm-payment", 9110);
        PORTS.put("dm-fraud", 9111);
        PORTS.put("dm-shipping", 9112);
        PORTS.put("dm-notification", 9113);
    }

    public static String url(String service) {
        String env = System.getenv(service.toUpperCase().replace('-', '_') + "_URL");
        if (env != null && !env.isBlank()) {
            return env;
        }
        Integer port = PORTS.get(service);
        if (port == null) {
            throw new IllegalArgumentException("unknown service " + service);
        }
        return "http://127.0.0.1:" + port;
    }

    /** JDBC URL of the one shared database every service uses. */
    public static String sharedDatabaseUrl() {
        String host = System.getenv().getOrDefault("DM_DB_HOST", "127.0.0.1");
        return "jdbc:h2:tcp://" + host + ":" + DB_TCP_PORT + "/mem:shopcore;LOCK_TIMEOUT=10000";
    }
}
