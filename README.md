# Smart Attendance System

An academic attendance prototype connecting an ESP32 RFID reader to a Python desktop instructor dashboard through a Flask API and SQLite database. The dashboard tracks attendance across 14 teaching weeks and exports Excel reports.

This portfolio edition is adapted from the original team project. It retains the original architecture and interfaces, replaces personal data and network credentials with fictional examples, and includes documentation and targeted fixes prepared with AI assistance. Confirm publication permission from the project team and instructor before sharing publicly.

## Features

- Contactless RFID card scans using an ESP32 and MFRC522 reader
- Course and student enrollment checks; duplicate scan rejection
- Start, close and reopen weekly attendance sessions
- Automatically refreshed instructor dashboard and manual present marking
- Attendance timestamps, weekly summaries and Excel export
- LCD, LED and buzzer feedback on the reader

## Architecture

```mermaid
flowchart LR
    A[RFID card] --> B[ESP32 + MFRC522]
    B -->|HTTP POST /api/scan| C[Flask API]
    C <--> D[(SQLite)]
    E[CustomTkinter dashboard] <--> D
    D --> F[Excel exporter]
    C --> B
    B --> G[LCD / LEDs / buzzer]
```

## Run locally (Windows)

Install Python 3.11–3.13 with Tk support. Open PowerShell in the extracted project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_system.py
```

The launcher starts the server on port 5000 and opens the dashboard. The database is created automatically with ten fictional students, five courses and four fictional card IDs. After setup, `START.bat` is an alternative launcher.

To use separate terminals instead:

```powershell
.\.venv\Scripts\python.exe backend/app.py
```

```powershell
.\.venv\Scripts\python.exe gui/main_window.py
```

## Demo without hardware

1. Select CENG101 and Week 1 in the dashboard; click **Start Session**.
2. In another PowerShell window, simulate a fictional RFID card scan:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/scan -ContentType 'application/json' -Body '{"card_uid":"DE AD BE 01"}'
```

3. Expect `SUCCESS`; the dashboard should refresh within three seconds. Repeating the same request should return HTTP 409. Close the session and export the Excel report.
4. To reset the demo, close the GUI and server, then back up or remove the generated `database/attendance.db` and `database/attendance.db.seeded` together.

## ESP32 hardware

Use Arduino IDE with ESP32 board support and the MFRC522 and LiquidCrystal_I2C libraries. Open `esp32_firmware/esp32_firmware.ino`. Copy `config.example.h` to `config.h` locally; configure your own network and computer LAN address. Do not commit this file. Register the actual card UIDs in a local database for hardware tests, never in the public repository.

| Component | ESP32 pins |
|---|---|
| MFRC522 SPI | SCK 18, MISO 19, MOSI 23, SS 5, RST 27 |
| I2C LCD (0x27) | SDA 21, SCL 22 |
| Green LED | 26 |
| Red LED | 25 |
| Buzzer | 32 |

Check supply voltage, grounding, current limiting and I2C voltage compatibility for the actual modules. The MFRC522 is a 3.3 V device. To allow the reader to connect, set `$env:ATTENDANCE_HOST='0.0.0.0'` in PowerShell before starting the backend, on an isolated trusted test network only. The prototype uses unauthenticated HTTP and RFID UIDs, which are not secure identity credentials. Do not expose this API to the internet or use it for real student records without appropriate authentication, transport security and privacy controls.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The four automated database/Excel tests passed again during release preparation. The automated Flask endpoint test was skipped because Flask was not installed in that environment. The Windows dashboard and local Flask API were exercised manually by the project student with synthetic data on December 18, 2026.

| Manual test | Observed result |
|---|---|
| Launch dashboard | 10 demo students and weekly attendance grid displayed |
| Start Week 1 | Session became active |
| Simulated RFID scan via HTTP | Demo Student 01 marked present at 14:12 |
| Duplicate scan | Rejected with `ALREADY_EXISTS`; count remained one |
| Close session | One present, nine absent; session completed |
| Export Excel | Workbook opened; Week 1 showed one present and nine absent, with the attendance timestamp |

ESP32 compilation and physical RFID/LCD integration were not verified in this portfolio release. The HTTP scan was a simulation, not a physical card read. No physical attendance measurement is claimed here.

## Screenshots

All images show synthetic demonstration records.

### Instructor dashboard

![Instructor dashboard](screenshots/dashboard.png)

### Active attendance session

![Active session](screenshots/active-session.png)

### Completed session

![Completed session](screenshots/completed-session.png)

### Excel export

![Excel report](screenshots/excel-report.png)

## Data and publication

Original database, generated reports, virtual environment, real student identifiers and Wi-Fi credentials are excluded. The demo creates synthetic data locally. The repository does not include the original team's private records. Original contributors should be credited with their permission.
