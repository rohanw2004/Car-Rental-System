"""Create the MySQL database/tables and insert the recreated demo records."""

import os
import sys

import mysql.connector
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "car_rental")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@bookmycar.local").strip().lower()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@12345")


def main() -> None:
    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        cursor = connection.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cursor.close()
        connection.close()

        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
        )
        cursor = connection.cursor()

        statements = [
            """CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(120) NOT NULL,
                email VARCHAR(190) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                contact VARCHAR(30),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS admins (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(190) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS cars (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(120) NOT NULL,
                make VARCHAR(80) NOT NULL,
                model VARCHAR(80) NOT NULL,
                category VARCHAR(60) NOT NULL DEFAULT 'Hatchback',
                registration_no VARCHAR(40) NOT NULL UNIQUE,
                seats INT NOT NULL DEFAULT 5,
                ac_supported TINYINT(1) NOT NULL DEFAULT 1,
                rate_per_km DECIMAL(10,2) NOT NULL DEFAULT 12.00,
                features TEXT,
                image_url VARCHAR(500),
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS bookings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                booking_code VARCHAR(20) NOT NULL UNIQUE,
                user_id INT NULL,
                car_id INT NOT NULL,
                customer_name VARCHAR(120) NOT NULL,
                address VARCHAR(255) NOT NULL,
                city VARCHAR(100) NOT NULL,
                country VARCHAR(100) NOT NULL,
                pincode VARCHAR(15) NOT NULL,
                gender VARCHAR(20),
                phone VARCHAR(30) NOT NULL,
                pickup_location VARCHAR(180) NOT NULL,
                pickup_date DATE NOT NULL,
                pickup_time TIME NOT NULL,
                return_date DATE NOT NULL,
                status ENUM('Pending','Confirmed','Cancelled') NOT NULL DEFAULT 'Pending',
                payment_bank VARCHAR(40) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_booking_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                CONSTRAINT fk_booking_car FOREIGN KEY (car_id) REFERENCES cars(id) ON DELETE RESTRICT,
                INDEX idx_booking_car_dates (car_id, pickup_date, return_date, status)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS feedback (
                id INT AUTO_INCREMENT PRIMARY KEY,
                customer_name VARCHAR(120) NOT NULL,
                email VARCHAR(190),
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB""",
        ]
        for statement in statements:
            cursor.execute(statement)

        # These are reconstructed demonstration records, not recovered originals.
        sample_cars = [
            ("Scorpio", "Mahindra", "Scorpio", "SUV", "CRS-MH-001", 7, 1, 18.00,
             "Spacious SUV, power steering, dual airbags, comfortable seating", None),
            ("Ford Figo", "Ford", "Figo", "Hatchback", "CRS-MH-002", 5, 1, 12.00,
             "Compact city car, music system, power windows", None),
            ("Maruti Alto K10", "Maruti Suzuki", "Alto K10", "Hatchback", "CRS-MH-003", 5, 1, 10.00,
             "Economical city drive, easy parking, air conditioning", None),
            ("Tata Indica", "Tata", "Indica", "Hatchback", "CRS-MH-004", 5, 1, 11.00,
             "Practical family car, comfortable cabin, good luggage space", None),
            ("Honda City", "Honda", "City", "Sedan", "CRS-MH-005", 5, 1, 16.00,
             "Premium sedan, spacious interiors, power steering", None),
        ]
        cursor.executemany(
            """INSERT IGNORE INTO cars
            (name, make, model, category, registration_no, seats, ac_supported,
             rate_per_km, features, image_url)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            sample_cars,
        )

        cursor.execute("SELECT id FROM admins WHERE email = %s", (ADMIN_EMAIL,))
        if cursor.fetchone() is None:
            cursor.execute(
                "INSERT INTO admins (email, password_hash) VALUES (%s, %s)",
                (ADMIN_EMAIL, generate_password_hash(ADMIN_PASSWORD)),
            )

        connection.commit()
        cursor.close()
        connection.close()

        print(f"Database '{DB_NAME}' and tables are ready.")
        print(f"Sample cars inserted (duplicates are skipped).")
        print(f"Admin email: {ADMIN_EMAIL}")
        print("Admin password is the ADMIN_PASSWORD value in your .env file.")
    except mysql.connector.Error as exc:
        print(f"MySQL setup failed: {exc}", file=sys.stderr)
        print("Check that MySQL is running and your .env credentials are correct.", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
