package dev.shopcore.ms.ordering.app;

import com.fasterxml.jackson.databind.JsonNode;
import dev.shopcore.messaging.Problems;
import dev.shopcore.messaging.ServiceClients;
import dev.shopcore.ms.ordering.domain.Replicas;
import java.util.List;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

/**
 * Maintains the local copies. At start-up it loads a full snapshot from each owner once (off the
 * request path); after that the owners' events keep it current.
 */
@Service
public class ReplicaService implements ApplicationRunner {
    private static final Logger log = LoggerFactory.getLogger(ReplicaService.class);

    private final Replicas.Customers customers;
    private final Replicas.Addresses addresses;
    private final Replicas.Variants variants;
    private final Replicas.Carriers carriers;
    private final ServiceClients clients;
    private final TransactionTemplate tx;

    ReplicaService(Replicas.Customers customers, Replicas.Addresses addresses, Replicas.Variants variants,
                   Replicas.Carriers carriers, ServiceClients clients, TransactionTemplate tx) {
        this.customers = customers;
        this.addresses = addresses;
        this.variants = variants;
        this.carriers = carriers;
        this.clients = clients;
        this.tx = tx;
    }

    @Transactional
    public void upsertCustomer(JsonNode c) {
        long id = c.path("customerId").asLong();
        customers.findById(id).ifPresentOrElse(r -> r.update(c.path("tier").asText(), c.path("loyaltyPercent").asInt()),
                () -> customers.save(new Replicas.CustomerReplica(id, c.path("tier").asText(), c.path("loyaltyPercent").asInt())));
        addresses.deleteByCustomerId(id);
        addresses.flush();
        for (JsonNode a : c.path("addresses")) {
            addresses.save(new Replicas.AddressReplica(a.path("id").asLong(), id, a.path("line1").asText(), a.path("city").asText(),
                    a.path("region").asText(), a.path("postalCode").asText(), a.path("defaultShipping").asBoolean()));
        }
    }

    @Transactional
    public void upsertVariant(JsonNode v) {
        variants.save(new Replicas.VariantReplica(v.path("variantId").asLong(), v.path("sku").asText(),
                v.path("categoryId").asLong(), v.path("taxClass").asText(), v.path("weightGrams").asInt(),
                v.path("active").asBoolean()));
    }

    @Transactional
    public void replaceRateCard(JsonNode list) {
        for (JsonNode c : list) {
            carriers.save(new Replicas.CarrierReplica(c.path("code").asText(), c.path("baseCents").asLong(),
                    c.path("perKgCents").asLong(), c.path("zone2Permille").asInt(), c.path("baseDays").asInt(),
                    c.path("fuelSurchargePercent").asInt()));
        }
    }

    @Transactional(readOnly = true)
    public Replicas.CustomerReplica customer(long id) {
        return customers.findById(id).orElseThrow(() -> Problems.Problem.notFound("customer", id));
    }

    @Transactional(readOnly = true)
    public Replicas.AddressReplica shippingAddress(long customerId, Long addressId) {
        return addresses.findByCustomerIdOrderByIdAsc(customerId).stream()
                .filter(a -> addressId == null ? a.isDefaultShipping() : a.getId().equals(addressId))
                .findFirst()
                .orElseThrow(() -> Problems.Problem.rule("no-shipping-address", "customer has no such shipping address"));
    }

    @Transactional(readOnly = true)
    public Map<Long, Replicas.VariantReplica> variants(List<Long> ids) {
        Map<Long, Replicas.VariantReplica> found = new java.util.HashMap<>();
        variants.findAllById(ids).forEach(v -> found.put(v.getVariantId(), v));
        for (Long id : ids) {
            Replicas.VariantReplica v = found.get(id);
            if (v == null) {
                throw Problems.Problem.notFound("variant", id);
            }
            if (!v.isActive()) {
                throw Problems.Problem.rule("variant-retired", "variant " + id + " is no longer sold");
            }
        }
        return found;
    }

    @Transactional(readOnly = true)
    public List<Replicas.CarrierReplica> rateCard() {
        return carriers.findAll();
    }

    /** One-time bootstrap; retries until the owners are up. */
    @Override
    public void run(ApplicationArguments args) throws InterruptedException {
        load("ms-catalog", "/variants/snapshot?page={p}&size=1000", this::upsertVariant);
        load("ms-customer", "/customers/snapshot?page={p}&size=500", this::upsertCustomer);
        JsonNode card = retry(() -> clients.get("ms-fulfilment", "/rate-card", JsonNode.class));
        tx.executeWithoutResult(s -> replaceRateCard(card));
        log.info("replicas loaded: {} variants, {} customers, {} carriers", variants.count(), customers.count(), carriers.count());
    }

    private void load(String service, String uri, java.util.function.Consumer<JsonNode> apply) throws InterruptedException {
        for (int page = 0; ; page++) {
            int p = page;
            JsonNode batch = retry(() -> clients.get(service, uri, JsonNode.class, p));
            if (!batch.isArray() || batch.isEmpty()) {
                return;
            }
            tx.executeWithoutResult(s -> batch.forEach(apply));
        }
    }

    private static JsonNode retry(java.util.function.Supplier<JsonNode> call) throws InterruptedException {
        RuntimeException last = null;
        for (int i = 0; i < 120; i++) {
            try {
                return call.get();
            } catch (RuntimeException e) {
                last = e;
                Thread.sleep(500);
            }
        }
        throw last;
    }
}
