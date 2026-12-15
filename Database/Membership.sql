

-- Create membership plans
CREATE TABLE IF NOT EXISTS Membership_Plans (
    plan_id INT PRIMARY KEY AUTO_INCREMENT,
    plan_name VARCHAR(50) NOT NULL,
    duration_months INT NOT NULL,
    price DECIMAL(8,2) NOT NULL,
    description VARCHAR(255),
    CHECK (duration_months > 0),
    CHECK (price >= 0)
);

-- Create member memberships
CREATE TABLE IF NOT EXISTS Memberships (
    membership_id INT PRIMARY KEY AUTO_INCREMENT,
    member_id INT NOT NULL,
    plan_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Active',

    FOREIGN KEY (member_id)
        REFERENCES Members(member_id),

    FOREIGN KEY (plan_id)
        REFERENCES Membership_Plans(plan_id)
);

-- Add sample membership plans
INSERT INTO Membership_Plans
(plan_name, duration_months, price, description)
VALUES
('Basic', 1, 30.00, 'Basic gym access'),
('Standard', 6, 150.00, 'Six months of gym access'),
('Premium', 12, 270.00, 'One year of gym access');
