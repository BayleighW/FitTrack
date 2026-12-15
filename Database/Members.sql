
CREATE TABLE IF NOT EXISTS Members (
    member_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE,
    phone VARCHAR(20),
    date_joined DATE NOT NULL DEFAULT (CURRENT_DATE),
    date_of_birth DATE
);

INSERT INTO Members (first_name, last_name, email, phone)
VALUES
('Alex', 'Johnson', 'alex@example.com', '555-111-2222'),
('Jordan', 'Smith', 'jordan@example.com', '555-333-4444')
ON DUPLICATE KEY UPDATE email = VALUES(email);
