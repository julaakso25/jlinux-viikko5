-- Schema changes are local to A; do not disturb the existing Week 4 replica.
SET SESSION sql_log_bin = 0;
CREATE DATABASE IF NOT EXISTS jlweek5 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE jlweek5;
CREATE TABLE IF NOT EXISTS messages (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    conversation_id CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    role ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX messages_conversation (conversation_id, id)
) ENGINE=InnoDB;

