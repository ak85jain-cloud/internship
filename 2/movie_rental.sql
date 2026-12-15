CREATE DATABASE IF NOT EXISTS movie_rental_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE movie_rental_db;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    clearence VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),

    INDEX idx_users_clearence (clearence)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- mov_status: TRUE (1) = available, FALSE (0) = currently rented
CREATE TABLE IF NOT EXISTS movies (
    mov_id INT AUTO_INCREMENT PRIMARY KEY,
    mov_name VARCHAR(255) NOT NULL UNIQUE,
    mov_rating INT NOT NULL,
    mov_status BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT chk_mov_rating CHECK (mov_rating BETWEEN 0 AND 10),
    INDEX idx_movies_status (mov_status)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

-- Rentals table
-- date_of_return IS NULL indicates an active (unreturned) rental
CREATE TABLE IF NOT EXISTS rentals (
    rental_id INT AUTO_INCREMENT PRIMARY KEY,
    person_id INT NOT NULL,
    person_name VARCHAR(100) NOT NULL,
    name_of_movie VARCHAR(255) NOT NULL,
    mov_issued_id INT NOT NULL,
    date_of_rent DATETIME(6) NOT NULL,
    date_of_return DATETIME(6) NULL,

    CONSTRAINT fk_rentals_user
        FOREIGN KEY (person_name) REFERENCES users(username)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT fk_rentals_movie
        FOREIGN KEY (name_of_movie) REFERENCES movies(mov_name)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    INDEX idx_rentals_person (person_name),
    INDEX idx_rentals_movie (name_of_movie),
    INDEX idx_rentals_open (person_name, name_of_movie, date_of_return)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;

SELECT username, clearence, CHAR_LENGTH(password_hash) AS hash_len, password_hash
FROM users
WHERE username = 'string';

USE movie_rental_db;
INSERT INTO users (username, clearence, password_hash)
VALUES ('akshat', 'admin', '$2b$12$QwtCFJIiwUv6zj42NYq8j.eC6pE4cU3icNMOqMs6mKMm1JEGcEkVK');


USE movie_rental_db;

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE rentals;
TRUNCATE TABLE movies;
TRUNCATE TABLE users;

SET FOREIGN_KEY_CHECKS = 1;

