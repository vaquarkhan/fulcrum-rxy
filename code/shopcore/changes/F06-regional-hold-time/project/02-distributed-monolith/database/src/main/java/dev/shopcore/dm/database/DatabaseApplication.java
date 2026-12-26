package dev.shopcore.dm.database;

import dev.shopcore.platform.shared.PlatformConfig;
import dev.shopcore.platform.shared.Topology;
import java.sql.SQLException;
import org.h2.tools.Server;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;

/**
 * Hosts the distributed monolith's ONE database. Every service connects to it over TCP, so every
 * service can read and write every table. The TCP server listens on loopback only
 * (no -tcpAllowOthers), and the schema is created from the shared entities in platform-common.
 */
@SpringBootApplication
@Import(PlatformConfig.class)
public class DatabaseApplication {

    public static void main(String[] args) {
        SpringApplication.run(DatabaseApplication.class, args);
    }

    @Bean(initMethod = "start", destroyMethod = "stop")
    Server h2TcpServer() throws SQLException {
        return Server.createTcpServer("-tcp", "-tcpPort", String.valueOf(Topology.DB_TCP_PORT), "-ifNotExists");
    }
}
