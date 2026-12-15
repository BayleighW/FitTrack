
CREATE TABLE IF NOT EXISTS Payments (
    payment_id INT PRIMARY KEY AUTO_INCREMENT,
    membership_id INT NOT NULL,
    payment_date DATE NOT NULL,
    amount DECIMAL(8,2) NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    payment_status VARCHAR(20) NOT NULL DEFAULT 'Paid',
    FOREIGN KEY (membership_id)
        REFERENCES Memberships(membership_id),
    CHECK (amount >= 0)
);
