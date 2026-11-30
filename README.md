# BOOKMYCAR.COM — Car Rental System (Reconstructed Project)

This is a runnable reconstruction based on the supplied Car Rental System report and presentation. It follows the visible project workflow: home page, car catalogue, booking form, checkout summary, bank-selection screen, and administration screens.

## Important source note

The original source code and original database were not included in the report/PPT, so this is **not the recovered original code**. It is a recreated implementation using the technology stated most consistently in the presentation: **Python + MySQL**. The report and PPT contain conflicting technology statements (PHP, Python, and a C-language conclusion). The report's software section also describes MySQL/RDBMS. This reconstruction uses Flask (Python) for the web interface and MySQL for storage.

The five car entries inserted by `init_db.py` are sample records inspired by names visible in the report screenshot (Scorpio, Ford Figo, Maruti Alto K10, Tata Indica and Honda City). They are not recovered original database records. The bank-selection page is only a demonstration screen; no real payment is taken.

## Features

- Home page and car catalogue with search/category filtering
- Car details with registration number, segment, seats, AC support, rate per kilometre and features
- Customer registration and login
- Booking form with customer and rental details
- Date-overlap check to prevent two active bookings for the same car on overlapping dates
- Checkout summary, booking code and bank-preference demo page
- Customer booking history and pending-booking cancellation
- Admin login and dashboard
- Admin car add/edit/remove (remove hides the car but preserves booking history)
- Admin booking review and Pending / Confirmed / Cancelled status updates
- Customer feedback form and admin feedback view

## Requirements

- Python 3.10 or newer
- MySQL Server 8.x (or a compatible MySQL/MariaDB server)
- A web browser

## Windows setup

1. Install Python and MySQL Server. Start the MySQL service.
2. Open this project folder in VS Code or Command Prompt.
3. Create a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt:

   ```bat
   venv\Scripts\activate.bat
   ```

4. Install packages:

   ```bash
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and edit `DB_USER`, `DB_PASSWORD`, `SECRET_KEY`, `ADMIN_EMAIL` and `ADMIN_PASSWORD`.
6. Create the database and sample data:

   ```bash
   python init_db.py
   ```

   The database setup script creates the database and tables, adds the five demonstration cars, and creates the admin login if it does not already exist.

7. Start the website:

   ```bash
   python app.py
   ```

8. Open `http://127.0.0.1:5000`.

## Default admin login

The admin email and password are the values you set in `.env` under `ADMIN_EMAIL` and `ADMIN_PASSWORD`. The example file uses:

- Email: `admin@bookmycar.local`
- Password: `Admin@12345`

Change these values before using the application beyond a local demonstration. If the admin row already exists, changing `.env` does not automatically reset its password; update it in MySQL or delete the admin row and rerun `python init_db.py`.

Admin page: `http://127.0.0.1:5000/admin/login`

## Database tables

- `users` — customer registration and login
- `admins` — administrator login
- `cars` — vehicle catalogue
- `bookings` — customer booking requests and status
- `feedback` — customer comments

## External/practical demonstration flow

1. Open Home → Car Catalogue.
2. Open Details for a car.
3. Select Book This Car and fill in the booking form.
4. Review the Checkout summary.
5. Select a bank on the bank-selection screen. This only saves the selected bank name as a demonstration; it does not contact a bank or process payment.
6. Log in to the Admin Panel and confirm/cancel the booking.

## Notes before presenting

- Explain that this is a reconstructed version based on the submitted report/PPT, not the lost original code.
- The sample cars and sample registration numbers are recreated demonstration data.
- The original report screenshots show the catalogue/booking/summary/bank-selection workflow. The current templates reproduce those screens with a responsive layout rather than the exact original page source.
- No live payment gateway, insurance service, GPS tracking, email verification, or real bank connection is implemented. These are not supplied as working source or credentials in the materials.
- For a public deployment, add CSRF protection, HTTPS, stronger session settings, password reset, email verification, rate limiting and proper production secrets. Do not use the Flask development server for production.
