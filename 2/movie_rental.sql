CREATE DATABASE IF NOT EXISTS movie_rental_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE movie_rental_db;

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


CREATE TABLE IF NOT EXISTS rentals (
    rental_id INT AUTO_INCREMENT PRIMARY KEY,
    person_id INT NOT NULL,
    mov_issued_id INT NOT NULL,
    date_of_rent DATETIME(6) NOT NULL,
    date_of_return DATETIME(6) NULL,

    CONSTRAINT fk_rentals_user
        FOREIGN KEY (person_id) REFERENCES users(user_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    CONSTRAINT fk_rentals_movie
        FOREIGN KEY (mov_issued_id) REFERENCES movies(mov_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,

    INDEX idx_rentals_person (person_id),
    INDEX idx_rentals_movie (mov_issued_id),
    INDEX idx_rentals_open (person_id, mov_issued_id, date_of_return)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;





