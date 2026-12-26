package dev.shopcore.probe;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.core.Ordered;

/** Wires the probe into any Spring Boot web app that has it on the classpath. */
@AutoConfiguration
public class ProbeAutoConfiguration {

    @Bean
    ProbeRegistry probeRegistry() {
        return new ProbeRegistry();
    }

    @Bean
    ProbeClients probeClients(ProbeRegistry registry, @Value("${spring.application.name}") String name,
                              @Value("${probe.hop-delay-micros:${PROBE_HOP_DELAY_MICROS:0}}") long hopDelayMicros) {
        return new ProbeClients(registry, name, hopDelayMicros);
    }

    @Bean
    FilterRegistrationBean<ProbeFilter> probeFilter(ProbeRegistry registry) {
        FilterRegistrationBean<ProbeFilter> bean = new FilterRegistrationBean<>(new ProbeFilter(registry));
        bean.setOrder(Ordered.HIGHEST_PRECEDENCE);
        return bean;
    }

    @Bean
    ProbeController probeController(ProbeRegistry registry, @Value("${spring.application.name}") String name) {
        return new ProbeController(registry, name);
    }
}
