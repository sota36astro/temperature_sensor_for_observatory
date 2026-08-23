import time
import csv
from datetime import datetime
from pathlib import Path

import board
import busio
import adafruit_bme280.basic as adafruit_bme280


# =========================
# Settings
# =========================
I2C_ADDRESS = 0x76
INTERVAL_SEC = 5

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

CSV_FILE = DATA_DIR / "bme280_log_260601.csv"


def initialize_sensor():
    i2c = busio.I2C(board.SCL, board.SDA)
    sensor = adafruit_bme280.Adafruit_BME280_I2C(i2c, address=I2C_ADDRESS)
    return sensor


def initialize_csv():
    if not CSV_FILE.exists():
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestamp",
                "temperature_C",
                "humidity_percent",
                "pressure_hPa",
            ])


def read_sensor(sensor):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    temperature = sensor.temperature
    humidity = sensor.relative_humidity
    pressure = sensor.pressure

    return timestamp, temperature, humidity, pressure


def append_to_csv(row):
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(row)


def main():
    sensor = initialize_sensor()
    initialize_csv()

    print("BME280 logger started.")
    print(f"Output file: {CSV_FILE}")
    print(f"Interval: {INTERVAL_SEC} sec")
    print("Press Ctrl+C to stop.")
    print()

    while True:
        try:
            timestamp, temperature, humidity, pressure = read_sensor(sensor)

            row = [
                timestamp,
                f"{temperature:.2f}",
                f"{humidity:.2f}",
                f"{pressure:.2f}",
            ]

            append_to_csv(row)

            print(
                f"{timestamp}, "
                f"T={temperature:.2f} C, "
                f"RH={humidity:.2f} %, "
                f"P={pressure:.2f} hPa"
            )

            time.sleep(INTERVAL_SEC)

        except KeyboardInterrupt:
            print("\nLogger stopped.")
            break

        except Exception as e:
            print(f"Error: {e}")
            time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    main()
