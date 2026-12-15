CREATE DATABASE IF NOT EXISTS smart_route_finder;
USE smart_route_finder;

CREATE TABLE IF NOT EXISTS locations (
    location_id VARCHAR(80) PRIMARY KEY,
    display_name VARCHAR(160) NOT NULL,
    x_coordinate INT NOT NULL,
    y_coordinate INT NOT NULL,
    description VARCHAR(255) NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS edges (
    edge_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    from_location VARCHAR(80) NOT NULL,
    to_location VARCHAR(80) NOT NULL,
    cost DECIMAL(12,3) NOT NULL,
    CONSTRAINT fk_edges_from FOREIGN KEY (from_location) REFERENCES locations(location_id),
    CONSTRAINT fk_edges_to FOREIGN KEY (to_location) REFERENCES locations(location_id),
    CONSTRAINT uq_edge_direction UNIQUE (from_location, to_location)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS route_results (
    route_result_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    map_mode VARCHAR(40) NOT NULL,
    algorithm VARCHAR(30) NOT NULL,
    start_node VARCHAR(160) NOT NULL,
    goal_node VARCHAR(160) NOT NULL,
    route_found BOOLEAN NOT NULL,
    path_cost DECIMAL(14,3) NULL,
    path_steps INT NOT NULL,
    expanded_nodes INT NOT NULL,
    discovered_nodes INT NOT NULL,
    execution_time_ms DECIMAL(14,4) NOT NULL,
    path_json JSON NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_route_created_at (created_at)
) ENGINE=InnoDB;
