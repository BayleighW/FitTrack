-- Membership plan options
CREATE TABLE IF NOT EXISTS Membership_Plans (
 plan_id INT PRIMARY KEY AUTO_INCREMENT,
 plan_name VARCHAR(50) NOT NULL UNIQUE,
 duration_months INT NOT NULL,
 price DECIMAL(8,2) NOT NULL,
 description VARCHAR(255),
 CHECK (duration_months > 0),
 CHECK (price >= 0)
);

CREATE TABLE IF NOT EXISTS Memberships (
 membership_id INT PRIMARY KEY AUTO_INCREMENT,
 member_id INT NOT NULL,
 plan_id INT NOT NULL,
 start_date DATE NOT NULL,
 end_date DATE NOT NULL,
 status VARCHAR(20) NOT NULL DEFAULT 'Active',
 FOREIGN KEY (member_id) REFERENCES Members(member_id),
 FOREIGN KEY (plan_id) REFERENCES Membership_Plans(plan_id),
 CHECK (end_date >= start_date),
 CHECK (status IN ('Active', 'Expired', 'Cancelled'))
);

INSERT INTO Membership_Plans (plan_name, duration_months, price, description)
SELECT 'Basic', 1, 30.00, 'Basic gym access'
WHERE NOT EXISTS (SELECT 1 FROM Membership_Plans WHERE plan_name = 'Basic');

INSERT INTO Membership_Plans (plan_name, duration_months, price, description)
SELECT 'Standard', 6, 150.00, 'Six months of gym access'
WHERE NOT EXISTS (SELECT 1 FROM Membership_Plans WHERE plan_name = 'Standard');

INSERT INTO Membership_Plans (plan_name, duration_months, price, description)
SELECT 'Premium', 12, 270.00, 'One year of gym access'
WHERE NOT EXISTS (SELECT 1 FROM Membership_Plans WHERE plan_name = 'Premium');
