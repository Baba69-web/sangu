CREATE DATABASE IF NOT EXISTS vault_db;
USE vault_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash CHAR(64) NOT NULL,
    recovery_username VARCHAR(100),
    recovery_password_hash CHAR(64),
    nominee_username VARCHAR(100),
    nominee_password_hash CHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_users_username CHECK (username REGEXP '^[A-Za-z0-9_]+$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS logins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    username VARCHAR(120) NOT NULL,
    password TEXT NOT NULL,
    uri VARCHAR(255),
    notes TEXT,
    transferred_from VARCHAR(100),
    source_record_id INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_logins_user_name (user_id, name),
    INDEX idx_logins_user_username (user_id, username),
    CONSTRAINT fk_logins_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT chk_logins_name CHECK (name REGEXP '^[A-Za-z .\\'']+$'),
    CONSTRAINT chk_logins_username CHECK (username REGEXP '^[A-Za-z0-9_]+$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS cards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    card_name VARCHAR(120) NOT NULL,
    holder VARCHAR(120) NOT NULL,
    number TEXT NOT NULL,
    expiry VARCHAR(20) NOT NULL,
    cvv TEXT NOT NULL,
    notes TEXT,
    transferred_from VARCHAR(100),
    source_record_id INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_cards_user_name (user_id, card_name),
    CONSTRAINT fk_cards_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT chk_cards_holder CHECK (holder REGEXP '^[A-Za-z .\\'']+$'),
    CONSTRAINT chk_cards_expiry CHECK (expiry REGEXP '^(0[1-9]|1[0-2])/[0-9]{2}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS identities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL,
    mobile VARCHAR(30) NOT NULL,
    passport_number VARCHAR(60),
    voter_id VARCHAR(60),
    driving_license VARCHAR(60),
    aadhar TEXT,
    pan TEXT,
    address TEXT,
    bank_name VARCHAR(120),
    account_number TEXT,
    ifsc VARCHAR(40),
    account_type VARCHAR(40),
    net_banking_user_id VARCHAR(120),
    net_banking_password TEXT,
    linked_card VARCHAR(120),
    notes TEXT,
    transferred_from VARCHAR(100),
    source_record_id INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_identities_email (email),
    UNIQUE KEY uq_identities_mobile (mobile),
    INDEX idx_identities_user_name (user_id, name),
    CONSTRAINT fk_identities_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT chk_identities_name CHECK (name REGEXP '^[A-Za-z .\\'']+$'),
    CONSTRAINT chk_identities_email CHECK (email REGEXP '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$'),
    CONSTRAINT chk_identities_mobile CHECK (mobile REGEXP '^[0-9]{10}$'),
    CONSTRAINT chk_identities_ifsc CHECK (ifsc IS NULL OR ifsc = '' OR ifsc REGEXP '^[A-Z]{4}0[A-Z0-9]{6}$')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS login_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    username VARCHAR(100) NOT NULL,
    full_name VARCHAR(120),
    login_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    logout_time TIMESTAMP NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_login_history_user_time (user_id, login_time),
    INDEX idx_login_history_status (status),
    CONSTRAINT fk_login_history_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT chk_login_history_status CHECK (status IN ('Active', 'Logged Out', 'Failed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


CREATE TABLE IF NOT EXISTS transfer_tracking (
    transfer_id INT AUTO_INCREMENT PRIMARY KEY,
    owner_id INT NOT NULL,
    nominee_id INT NOT NULL,
    category VARCHAR(40) NOT NULL,
    source_record_id INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_transfer (owner_id, nominee_id, category, source_record_id),
    INDEX idx_transfer_nominee (nominee_id),
    CONSTRAINT fk_transfer_owner FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_transfer_nominee FOREIGN KEY (nominee_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
