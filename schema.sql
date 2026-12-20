-- =============================================================================
-- NyiramYuk Plant Tracking Platform — MySQL / MariaDB Schema
-- Siap di-import ke phpMyAdmin atau MySQL CLI di DomCloud
-- =============================================================================

SET NAMES utf8mb4;
SET time_zone = '+07:00';

CREATE TABLE IF NOT EXISTS `users` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(100) NOT NULL,
  `email` VARCHAR(150) NOT NULL,
  `password_hash` VARCHAR(255) NOT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `plants` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id` INT UNSIGNED NOT NULL,
  `name` VARCHAR(120) NOT NULL,
  `species` VARCHAR(120) DEFAULT NULL,
  `category` VARCHAR(60) NOT NULL DEFAULT 'Foliage',
  `light_need` VARCHAR(60) NOT NULL DEFAULT 'Cahaya Tidak Langsung',
  `humidity_need` VARCHAR(60) NOT NULL DEFAULT 'Sedang (50-70%)',
  `water_interval_days` INT UNSIGNED DEFAULT NULL,
  `fertilize_interval_days` INT UNSIGNED DEFAULT NULL,
  `repot_interval_days` INT UNSIGNED DEFAULT NULL,
  `prune_interval_days` INT UNSIGNED DEFAULT NULL,
  `soil_condition` VARCHAR(120) DEFAULT NULL,
  `notes` TEXT DEFAULT NULL,
  `cover_image` VARCHAR(255) DEFAULT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_plants_user_id` (`user_id`),
  CONSTRAINT `fk_plants_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `care_logs` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `plant_id` INT UNSIGNED NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `care_type` ENUM('Penyiraman', 'Pemupukan', 'Repotting', 'Pemangkasan') NOT NULL,
  `care_date` DATE NOT NULL,
  `notes` TEXT DEFAULT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_care_logs_plant_type_date` (`plant_id`, `care_type`, `care_date`),
  KEY `idx_care_logs_user_id` (`user_id`),
  CONSTRAINT `fk_care_logs_plant`
    FOREIGN KEY (`plant_id`) REFERENCES `plants` (`id`)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT `fk_care_logs_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `growth_logs` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT,
  `plant_id` INT UNSIGNED NOT NULL,
  `user_id` INT UNSIGNED NOT NULL,
  `log_date` DATE NOT NULL,
  `height_cm` DECIMAL(6,2) DEFAULT NULL,
  `ph_level` DECIMAL(4,2) DEFAULT NULL,
  `ppm_level` INT UNSIGNED DEFAULT NULL,
  `milestone_note` TEXT DEFAULT NULL,
  `photo_path` VARCHAR(255) DEFAULT NULL,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_growth_logs_plant_date` (`plant_id`, `log_date`),
  KEY `idx_growth_logs_user_id` (`user_id`),
  CONSTRAINT `fk_growth_logs_plant`
    FOREIGN KEY (`plant_id`) REFERENCES `plants` (`id`)
    ON DELETE CASCADE
    ON UPDATE CASCADE,
  CONSTRAINT `fk_growth_logs_user`
    FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
    ON DELETE CASCADE
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
