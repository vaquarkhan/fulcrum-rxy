package dev.shopcore.platform.shared;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.zaxxer.hikari.HikariDataSource;
import dev.shopcore.platform.common.ApiExceptionHandler;
import dev.shopcore.probe.ProbeClients;
import java.net.URI;
import javax.sql.DataSource;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.autoconfigure.domain.EntityScan;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * Imported by every service: all entities and repositories, the shared database connection, the
 * remote-call helper and the error mapping. One switch for all 13 services.
 */
@Configuration
@EntityScan("dev.shopcore.platform")
@EnableJpaRepositories(basePackages = "dev.shopcore.platform", considerNestedRepositories = true)
@Import({ApiExceptionHandler.class, PlatformConfig.RemoteProblemHandler.class})
public class PlatformConfig {

    /** Every service except dm-database connects to the shared database over TCP. */
    @Bean
    @ConditionalOnProperty(name = "dm.shared-db", havingValue = "client", matchIfMissing = true)
    DataSource sharedDataSource() {
        HikariDataSource ds = new HikariDataSource();
        ds.setJdbcUrl(Topology.sharedDatabaseUrl());
        ds.setUsername("sa");
        ds.setPassword("");
        ds.setMaximumPoolSize(8);
        return ds;
    }

    @Bean
    Remote remote(ProbeClients probe, ObjectMapper json) {
        return new Remote(probe, json);
    }

    @RestControllerAdvice
    static class RemoteProblemHandler {
        @ExceptionHandler(Remote.RemoteProblem.class)
        ProblemDetail remote(Remote.RemoteProblem e) {
            ProblemDetail p = ProblemDetail.forStatusAndDetail(HttpStatus.valueOf(e.status()), e.getMessage());
            p.setType(URI.create("urn:shopcore:" + e.code()));
            p.setTitle(e.code());
            return p;
        }
    }
}
