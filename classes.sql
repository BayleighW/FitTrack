CREATE TABLE IF NOT EXISTS Trainers (
 trainer_id INT AUTO_INCREMENT PRIMARY KEY,
 first_name VARCHAR(50) NOT NULL, last_name VARCHAR(50) NOT NULL,
 email VARCHAR(100) NOT NULL UNIQUE, specialty VARCHAR(100)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Classes (
 class_id INT AUTO_INCREMENT PRIMARY KEY, trainer_id INT NOT NULL,
 class_name VARCHAR(100) NOT NULL, class_date DATE NOT NULL,
 class_time TIME NOT NULL, capacity INT NOT NULL CHECK(capacity > 0),
 location VARCHAR(50), FOREIGN KEY(trainer_id) REFERENCES Trainers(trainer_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS Class_Registrations (
 registration_id INT AUTO_INCREMENT PRIMARY KEY, member_id INT NOT NULL,
 class_id INT NOT NULL, registration_date DATE NOT NULL,
 attendance_status VARCHAR(20) NOT NULL DEFAULT 'Registered',
 UNIQUE(member_id,class_id),
 CHECK(attendance_status IN ('Registered','Attended','Absent','Cancelled')),
 FOREIGN KEY(member_id) REFERENCES Members(member_id),
 FOREIGN KEY(class_id) REFERENCES Classes(class_id)
) ENGINE=InnoDB;
