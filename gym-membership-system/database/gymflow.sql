-- GymFlow database schema and demonstration data.
-- Target: MySQL 8.0.16+ (enforced CHECK constraints)

CREATE DATABASE IF NOT EXISTS gymflow
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE gymflow;

CREATE TABLE IF NOT EXISTS Members (
    member_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(25) NOT NULL,
    date_joined DATE NOT NULL DEFAULT (CURRENT_DATE),
    date_of_birth DATE NOT NULL,
    PRIMARY KEY (member_id),
    UNIQUE KEY uq_members_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Membership_Plans (
    plan_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    plan_name VARCHAR(100) NOT NULL,
    duration_months SMALLINT UNSIGNED NOT NULL,
    price DECIMAL(8, 2) NOT NULL,
    description VARCHAR(500) NOT NULL,
    PRIMARY KEY (plan_id),
    UNIQUE KEY uq_membership_plans_name (plan_name),
    CONSTRAINT chk_plans_duration CHECK (duration_months > 0),
    CONSTRAINT chk_plans_price CHECK (price >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Memberships (
    membership_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    member_id INT UNSIGNED NOT NULL,
    plan_id INT UNSIGNED NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    PRIMARY KEY (membership_id),
    KEY idx_memberships_member_id (member_id),
    KEY idx_memberships_plan_id (plan_id),
    CONSTRAINT fk_memberships_member
        FOREIGN KEY (member_id) REFERENCES Members (member_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_memberships_plan
        FOREIGN KEY (plan_id) REFERENCES Membership_Plans (plan_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_memberships_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_memberships_status
        CHECK (status IN ('active', 'expired', 'cancelled'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Payments (
    payment_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    membership_id INT UNSIGNED NOT NULL,
    payment_date DATE NOT NULL DEFAULT (CURRENT_DATE),
    amount DECIMAL(8, 2) NOT NULL,
    payment_method VARCHAR(20) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'pending',
    PRIMARY KEY (payment_id),
    KEY idx_payments_membership_id (membership_id),
    CONSTRAINT fk_payments_membership
        FOREIGN KEY (membership_id) REFERENCES Memberships (membership_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_payments_amount CHECK (amount >= 0),
    CONSTRAINT chk_payments_method
        CHECK (payment_method IN ('cash', 'card', 'bank_transfer')),
    CONSTRAINT chk_payments_status
        CHECK (payment_status IN ('pending', 'paid', 'failed', 'refunded'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Trainers (
    trainer_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    specialty VARCHAR(100) NOT NULL,
    PRIMARY KEY (trainer_id),
    UNIQUE KEY uq_trainers_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Classes (
    class_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    trainer_id INT UNSIGNED NOT NULL,
    class_name VARCHAR(100) NOT NULL,
    class_date DATE NOT NULL,
    class_time TIME NOT NULL,
    capacity SMALLINT UNSIGNED NOT NULL,
    location VARCHAR(100) NOT NULL,
    PRIMARY KEY (class_id),
    KEY idx_classes_trainer_id (trainer_id),
    KEY idx_classes_date_name (class_date, class_name),
    CONSTRAINT fk_classes_trainer
        FOREIGN KEY (trainer_id) REFERENCES Trainers (trainer_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_classes_capacity CHECK (capacity > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Class_Registrations (
    registration_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    member_id INT UNSIGNED NOT NULL,
    class_id INT UNSIGNED NOT NULL,
    registration_date DATE NOT NULL DEFAULT (CURRENT_DATE),
    attendance_status VARCHAR(20) NOT NULL DEFAULT 'registered',
    PRIMARY KEY (registration_id),
    UNIQUE KEY uq_class_registrations_member_class (member_id, class_id),
    KEY idx_class_registrations_class_id (class_id),
    CONSTRAINT fk_registrations_member
        FOREIGN KEY (member_id) REFERENCES Members (member_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_registrations_class
        FOREIGN KEY (class_id) REFERENCES Classes (class_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_registrations_attendance
        CHECK (attendance_status IN ('registered', 'attended', 'absent', 'cancelled'))
) ENGINE=InnoDB;

-- Demonstration records. ON DUPLICATE KEY UPDATE keeps this seed section
-- safe to run more than once without creating duplicate sample people/plans.
INSERT INTO Members
    (first_name, last_name, email, phone, date_joined, date_of_birth)
VALUES
    ('Jordan', 'Lee', 'jordan.lee@example.com', '555-0101',
     DATE_SUB(CURRENT_DATE, INTERVAL 8 MONTH), '2002-04-15'),
    ('Taylor', 'Morgan', 'taylor.morgan@example.com', '555-0102',
     DATE_SUB(CURRENT_DATE, INTERVAL 14 MONTH), '2001-09-22'),
    ('Casey', 'Rivera', 'casey.rivera@example.com', '555-0103',
     DATE_SUB(CURRENT_DATE, INTERVAL 2 MONTH), '2003-01-08')
ON DUPLICATE KEY UPDATE
    first_name = VALUES(first_name),
    last_name = VALUES(last_name),
    phone = VALUES(phone),
    date_joined = VALUES(date_joined),
    date_of_birth = VALUES(date_of_birth);

INSERT INTO Membership_Plans (plan_name, duration_months, price, description)
VALUES
    ('Monthly', 1, 39.99, 'Month-to-month gym access.'),
    ('Six Month', 6, 199.99, 'Six months of gym access.'),
    ('Annual', 12, 349.99, 'Twelve months of gym access.')
ON DUPLICATE KEY UPDATE
    duration_months = VALUES(duration_months),
    price = VALUES(price),
    description = VALUES(description);

INSERT INTO Trainers (first_name, last_name, email, specialty)
VALUES
    ('Avery', 'Chen', 'avery.chen@example.com', 'Strength training'),
    ('Riley', 'Patel', 'riley.patel@example.com', 'Yoga and mobility')
ON DUPLICATE KEY UPDATE
    first_name = VALUES(first_name),
    last_name = VALUES(last_name),
    specialty = VALUES(specialty);

INSERT INTO Memberships (member_id, plan_id, start_date, end_date, status)
SELECT m.member_id, p.plan_id, DATE_SUB(CURRENT_DATE, INTERVAL 1 MONTH),
       DATE_ADD(CURRENT_DATE, INTERVAL 5 MONTH), 'active'
FROM Members AS m
JOIN Membership_Plans AS p ON p.plan_name = 'Six Month'
WHERE m.email = 'jordan.lee@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Memberships AS existing
      WHERE existing.member_id = m.member_id
        AND existing.plan_id = p.plan_id
        AND existing.start_date = DATE_SUB(CURRENT_DATE, INTERVAL 1 MONTH)
  );

INSERT INTO Memberships (member_id, plan_id, start_date, end_date, status)
SELECT m.member_id, p.plan_id, DATE_SUB(CURRENT_DATE, INTERVAL 13 MONTH),
       DATE_SUB(CURRENT_DATE, INTERVAL 1 MONTH), 'expired'
FROM Members AS m
JOIN Membership_Plans AS p ON p.plan_name = 'Annual'
WHERE m.email = 'taylor.morgan@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Memberships AS existing
      WHERE existing.member_id = m.member_id
        AND existing.plan_id = p.plan_id
        AND existing.start_date = DATE_SUB(CURRENT_DATE, INTERVAL 13 MONTH)
  );

INSERT INTO Memberships (member_id, plan_id, start_date, end_date, status)
SELECT m.member_id, p.plan_id, CURRENT_DATE,
       DATE_ADD(CURRENT_DATE, INTERVAL 1 MONTH), 'active'
FROM Members AS m
JOIN Membership_Plans AS p ON p.plan_name = 'Monthly'
WHERE m.email = 'casey.rivera@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Memberships AS existing
      WHERE existing.member_id = m.member_id
        AND existing.plan_id = p.plan_id
        AND existing.start_date = CURRENT_DATE
  );

INSERT INTO Payments (membership_id, payment_date, amount, payment_method, payment_status)
SELECT membership_id, DATE_SUB(CURRENT_DATE, INTERVAL 1 MONTH),
       199.99, 'card', 'paid'
FROM Memberships AS m
JOIN Members AS person ON person.member_id = m.member_id
WHERE person.email = 'jordan.lee@example.com'
  AND m.status = 'active'
  AND NOT EXISTS (
      SELECT 1 FROM Payments AS existing
      WHERE existing.membership_id = m.membership_id
        AND existing.payment_date = DATE_SUB(CURRENT_DATE, INTERVAL 1 MONTH)
  );

INSERT INTO Payments (membership_id, payment_date, amount, payment_method, payment_status)
SELECT membership_id, DATE_SUB(CURRENT_DATE, INTERVAL 13 MONTH),
       349.99, 'bank_transfer', 'paid'
FROM Memberships AS m
JOIN Members AS person ON person.member_id = m.member_id
WHERE person.email = 'taylor.morgan@example.com'
  AND m.status = 'expired'
  AND NOT EXISTS (
      SELECT 1 FROM Payments AS existing
      WHERE existing.membership_id = m.membership_id
        AND existing.payment_date = DATE_SUB(CURRENT_DATE, INTERVAL 13 MONTH)
  );

INSERT INTO Payments (membership_id, payment_date, amount, payment_method, payment_status)
SELECT membership_id, CURRENT_DATE, 39.99, 'cash', 'paid'
FROM Memberships AS m
JOIN Members AS person ON person.member_id = m.member_id
WHERE person.email = 'casey.rivera@example.com'
  AND m.status = 'active'
  AND NOT EXISTS (
      SELECT 1 FROM Payments AS existing
      WHERE existing.membership_id = m.membership_id
        AND existing.payment_date = CURRENT_DATE
  );

INSERT INTO Classes
    (trainer_id, class_name, class_date, class_time, capacity, location)
SELECT trainer_id, 'Strength Basics', DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY),
       '17:30:00', 16, 'Studio A'
FROM Trainers
WHERE email = 'avery.chen@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Classes AS existing
      WHERE existing.class_name = 'Strength Basics'
        AND existing.class_date = DATE_ADD(CURRENT_DATE, INTERVAL 7 DAY)
        AND existing.trainer_id = Trainers.trainer_id
  );

INSERT INTO Classes
    (trainer_id, class_name, class_date, class_time, capacity, location)
SELECT trainer_id, 'Evening Yoga', DATE_ADD(CURRENT_DATE, INTERVAL 9 DAY),
       '18:00:00', 20, 'Studio B'
FROM Trainers
WHERE email = 'riley.patel@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Classes AS existing
      WHERE existing.class_name = 'Evening Yoga'
        AND existing.class_date = DATE_ADD(CURRENT_DATE, INTERVAL 9 DAY)
        AND existing.trainer_id = Trainers.trainer_id
  );

INSERT INTO Class_Registrations
    (member_id, class_id, registration_date, attendance_status)
SELECT m.member_id, c.class_id, CURRENT_DATE, 'registered'
FROM Members AS m
JOIN Classes AS c ON c.class_name = 'Strength Basics'
WHERE m.email = 'jordan.lee@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Class_Registrations AS existing
      WHERE existing.member_id = m.member_id
        AND existing.class_id = c.class_id
  );

INSERT INTO Class_Registrations
    (member_id, class_id, registration_date, attendance_status)
SELECT m.member_id, c.class_id, CURRENT_DATE, 'attended'
FROM Members AS m
JOIN Classes AS c ON c.class_name = 'Evening Yoga'
WHERE m.email = 'casey.rivera@example.com'
  AND NOT EXISTS (
      SELECT 1 FROM Class_Registrations AS existing
      WHERE existing.member_id = m.member_id
        AND existing.class_id = c.class_id
  );
