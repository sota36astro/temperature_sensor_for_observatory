import csv
import json
import math
import subprocess
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import adafruit_bme280.basic as adafruit_bme280
import board
import busio
import matplotlib.dates as mdates
import matplotlib.pyplot as plt


I2C_ADDRESS = 0x76
INTERVAL_SEC = 60
PLOT_MAX_POINTS = 1440 #24h
#PLOT_MAX_POINTS = 720 #12h

ENABLE_COPY = True
COPY_TARGET_DIR = "skycamera@irsf.sci.kagoshima-u.ac.jp:/home/skycamera/public_html/obsstatus/"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PUBLISH_DIR = BASE_DIR / "publish"
CSV_FILE = DATA_DIR / "bme280_log.csv"
LATEST_JSON = PUBLISH_DIR / "latest.json"
PLOT_FILE = PUBLISH_DIR / "bme280_plot.png"
DEW_POINT_PLOT_FILE = PUBLISH_DIR / "bme280_dew_point_plot.png"
CSV_FIELDS = ("timestamp", "temperature_C", "humidity_percent", "pressure_hPa", "dew_point_C")


def setup():
    DATA_DIR.mkdir(exist_ok=True)
    PUBLISH_DIR.mkdir(exist_ok=True)

    ensure_csv_header()

    i2c = busio.I2C(board.SCL, board.SDA)
    return adafruit_bme280.Adafruit_BME280_I2C(i2c, address=I2C_ADDRESS)


def ensure_csv_header():
    if not CSV_FILE.exists():
        with CSV_FILE.open("w", newline="") as f:
            csv.writer(f).writerow(CSV_FIELDS)
        return

    with CSV_FILE.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames == list(CSV_FIELDS):
            return
        rows = list(reader)

    with CSV_FILE.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(normalize_row(row))


def calculate_dew_point(temperature_C, humidity_percent):
    humidity_percent = max(0.01, min(100.0, humidity_percent))
    a = 17.62
    b = 243.12
    gamma = (a * temperature_C / (b + temperature_C)) + math.log(humidity_percent / 100.0)
    return (b * gamma) / (a - gamma)


def read_sensor(sensor):
    temperature_C = round(sensor.temperature, 2)
    humidity_percent = round(sensor.relative_humidity, 2)
    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "temperature_C": temperature_C,
        "humidity_percent": humidity_percent,
        "pressure_hPa": round(sensor.pressure, 2),
        "dew_point_C": round(calculate_dew_point(temperature_C, humidity_percent), 2),
    }


def append_csv(sample):
    with CSV_FILE.open("a", newline="") as f:
        csv.DictWriter(f, fieldnames=CSV_FIELDS).writerow(sample)


def write_latest_json(sample):
    with LATEST_JSON.open("w", encoding="utf-8") as f:
        json.dump(sample, f, ensure_ascii=False, indent=2)


def normalize_row(row):
    normalized = {field: row.get(field, "") for field in CSV_FIELDS}
    if not normalized["dew_point_C"]:
        try:
            temperature_C = float(normalized["temperature_C"])
            humidity_percent = float(normalized["humidity_percent"])
            normalized["dew_point_C"] = round(calculate_dew_point(temperature_C, humidity_percent), 2)
        except ValueError:
            pass
    return normalized


def load_recent_data():
    if not CSV_FILE.exists():
        return [], [], [], []

    rows = deque(maxlen=PLOT_MAX_POINTS)
    with CSV_FILE.open(newline="") as f:
        rows.extend(normalize_row(row) for row in csv.DictReader(f))

    times, temps, hums, dews = [], [], [], []
    for row in rows:
        try:
            times.append(datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S"))
            temps.append(float(row["temperature_C"]))
            hums.append(float(row["humidity_percent"]))
            dews.append(float(row["dew_point_C"]))
        except (KeyError, ValueError):
            continue

    return times, temps, hums, dews


def make_plot():
    times, temps, hums, dews = load_recent_data()
    if not times:
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5), sharex=True)

    ax1.scatter(times, temps, color="tab:red", label="Temperature [C]", s=3)
    ax1.scatter(times, dews, color="tab:green", label="Dew point [C]", s=3)
    #ax1.plot(times, temps, color="tab:red", label="Temperature [C]", linewidth=2)
    #ax1.set_xlabel("Time")
    ax1.set_ylabel("Temperature [C]")
    ax1.set_ylim(5, 35)
    ax1.tick_params(axis="both", colors="black")
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="upper left")
    ax1.set_title("Temperature")
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d\n%H:%M"))

    ax2.axhspan(90, 100, color="tab:red", alpha=0.15, zorder=0)
    ax2.scatter(times, hums, color="tab:blue", label="Humidity [%]", s=3)
    #ax2.set_xlabel("Time")
    ax2.set_ylabel("Humidity [%]")
    ax2.set_ylim(0, 100)
    ax2.tick_params(axis="both", colors="black")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="upper left")
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d\n%H:%M"))
    ax2.set_title("Humidity")

    #fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(PLOT_FILE, dpi=150, facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.scatter(times, dews, color="tab:green", label="Dew point [C]", s=3)
    ax.set_xlabel("Time")
    ax.set_ylabel("Dew point [C]")
    dew_min = min(dews)
    dew_max = max(dews)
    dew_margin = max(2.0, (dew_max - dew_min) * 0.1)
    ax.set_ylim(dew_min - dew_margin, dew_max + dew_margin)
    ax.tick_params(axis="both", colors="black")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right")
    ax.set_title("Dew point")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d\n%H:%M"))

    fig.tight_layout()
    fig.savefig(DEW_POINT_PLOT_FILE, dpi=150, facecolor="white")
    plt.close(fig)


def copy_to_server():
    if not ENABLE_COPY:
        return

    try:
        subprocess.run(
            ["scp", "-P", "30022", str(LATEST_JSON), str(PLOT_FILE), str(DEW_POINT_PLOT_FILE), COPY_TARGET_DIR],
            check=True,
        )
        print("Files copied to server.")
    except subprocess.CalledProcessError as e:
        print(f"Copy failed: {e}")


def main():
    sensor = setup()

    print("BME280 logger/publisher started.")
    print(f"CSV:   {CSV_FILE}")
    print(f"JSON:  {LATEST_JSON}")
    print(f"Plot:  {PLOT_FILE}")
    print(f"Dew point plot: {DEW_POINT_PLOT_FILE}")
    print(f"Interval: {INTERVAL_SEC} sec")
    print("Press Ctrl+C to stop.\n")

    while True:
        try:
            sample = read_sensor(sensor)
            append_csv(sample)
            write_latest_json(sample)
            make_plot()
            copy_to_server()

            print(
                f"{sample['timestamp']}, "
                f"T={sample['temperature_C']:.2f} C, "
                f"RH={sample['humidity_percent']:.2f} %, "
                f"P={sample['pressure_hPa']:.2f} hPa, "
                f"DP={sample['dew_point_C']:.2f} C"
            )
            time.sleep(INTERVAL_SEC)
        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    main()
