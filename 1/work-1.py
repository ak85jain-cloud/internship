from datetime import datetime, timedelta
import os
import time
from zoneinfo import ZoneInfo


# Clear the screen
def clear_s() -> None:
    os.system("clear")


def timezone_current(timezone: str) -> datetime:
    if timezone == "IST":
        return datetime.now(ZoneInfo("Asia/Kolkata"))

    return datetime.now(ZoneInfo("UTC"))
# Timezone


def format_time(dt: datetime, use_24h: bool) -> str:
    if use_24h:
        return dt.strftime("%H:%M:%S")

    return dt.strftime("%I:%M:%S %p")
#12H or 24H
# Convert input into hours and minutes
def intime_h_m(Xinput: str) -> tuple[int, int] | None:
    cleaned = Xinput.strip()
    parts = cleaned.split(":")

    if len(parts) != 2:
        return None

    hourT, minuteT = parts

    if not (hourT.isdigit() and minuteT.isdigit()):
        return None

    if len(hourT) not in (1, 2) or len(minuteT) != 2:
        return None

    hour = int(hourT)
    minute = int(minuteT)

    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None

    return hour, minute


# Ask for valid HH:MM input
def ask_hh_mm(ask_text: str) -> tuple[int, int] | None:
    while True:
        user_in = input(ask_text).strip()

        if user_in.lower() == "x":
            return None

        intime = intime_h_m(user_in)

        if intime is not None:
            return intime

        print("Incorrect time. Give 24-hour time in HH:MM or 'x' to go back.")


def clock_mode(settings: dict) -> None:
    try:
        while True:
            now = timezone_current(settings["tz"])
            formatted = format_time(now, settings["24h"])

            if settings["24h"]:
                f_label = "24H"
            else:
                f_label = "12H"

            clear_s()

            print("-" * 44)
            print("               CLOCK MODE")
            print("-" * 44)

            print(formatted + " [" + settings["tz"] + "]")
            print("\nFormat: " + f_label + "   Timezone: " + settings["tz"])
            print("\n  Press Ctrl+C to return to menu.")
            print("-" * 44)

            # Aligning clock updates
            now_update = timezone_current(settings["tz"])
            rest = max(0.05, 1.0 - (now_update.microsecond / 1_000_000))

            time.sleep(rest)

    except KeyboardInterrupt:
        print("\nGoing to main menu")
        time.sleep(0.5)


# Display alarm till ENTER is pressed
def alarm_alert(alarm_hhmm: str, tz_name: str) -> None:
    while True:
        clear_s()

        print("!" * 48)
        print("              ALARM!")
        print(f" Alarm Time {alarm_hhmm} {tz_name} reached!")
        print("!" * 48)

        print("\nPress ENTER to dismiss: ", flush=True)

        line = input().strip().lower()

        if line == "":
            break

    print("\nAlarm acknowledged.")
    time.sleep(0.5)


def run_alarm_mode(settings: dict) -> None:
    clear_s()

    print("-" * 44)
    print("               ALARM MODE")
    print("-" * 44)
    print(f"Current Timezone: {settings['tz']}")

    alarm = ask_hh_mm("Enter alarm time HH:MM or 'x' to cancel: ")

    if alarm is None:
        return

    alarm_hour, alarm_minute = alarm
    alarm_label = f"{alarm_hour:02d}:{alarm_minute:02d}"

    try:
        while True:
            now = timezone_current(settings["tz"])

            if now.hour == alarm_hour and now.minute == alarm_minute:
                alarm_alert(alarm_label, settings["tz"])
                return

            clear_s()

            print("-" * 44)
            print("               ALARM MODE")
            print("-" * 44)

            print(f"\n  Alarm Set For : {alarm_label} ({settings['tz']})")
            print(f"  Current Time  : {format_time(now, settings['24h'])} ({settings['tz']})")
            print("\n  Waiting for alarm time... Press Ctrl+C to return to menu")
            print("-" * 44)

            time.sleep(1)

    except KeyboardInterrupt:
        print("\nAlarm cancelled.")
        time.sleep(0.7)


def countdown_mode(settings: dict) -> None:

    clear_s()

    print("-" * 44)
    print("             COUNTDOWN MODE")
    print("-" * 44)
    print(f"Current Timezone: {settings['tz']}")

    alarm = ask_hh_mm("Enter target time HH:MM or 'x' to cancel: ")

    if alarm is None:
        return

    alarm_hour, alarm_minute = alarm

    now = timezone_current(settings["tz"])

    alarm_dt = now.replace(
        hour=alarm_hour,
        minute=alarm_minute,
        second=0,
        microsecond=0
    )

    # If target time has already passed today
    if alarm_dt <= now:
        alarm_dt += timedelta(days=1)

    try:
        while True:
            now = timezone_current(settings["tz"])

            remaining_seconds = int((alarm_dt - now).total_seconds())

            if remaining_seconds <= 0:
                clear_s()

                print("-" * 44)
                print("         COUNTDOWN COMPLETE!")
                print("-" * 44)

                print(
                    f"\n  Alarm time {alarm_hour:02d}:{alarm_minute:02d} "
                    f"({settings['tz']}) reached!"
                )

                print("\nPress Enter to return to the main menu...")

                input()
                return

            clear_s()

            print("-" * 44)
            print("             COUNTDOWN MODE")
            print("-" * 44)

            print(
                f"\n  Alarm Time        : "
                f"{alarm_hour:02d}:{alarm_minute:02d} ({settings['tz']})"
            )

            print(
                f"  Current Time      : "
                f"{format_time(now, settings['24h'])} ({settings['tz']})"
            )

            print(f"  Seconds Remaining : {remaining_seconds}s")

            print("\n  Press Ctrl+C to return to the main menu.")
            print("=" * 44)

            time.sleep(1)

    except KeyboardInterrupt:
        print("\nCountdown stopped.")
        time.sleep(0.7)


#change timexone or 12/24 format
def settings_mode(settings: dict) -> None:
    while True:
        clear_s()

        fmt_display = "24-Hour" if settings["24h"] else "12-Hour"

        print("-" * 44)
        print("              SETTINGS MODE")
        print("-" * 44)
        print(f"\n  Current Time Format : {fmt_display}")
        print(f"  Current Timezone    : {settings['tz']}")
        print("\n  1. Toggle 12-Hour / 24-Hour Format")
        print("  2. Set Timezone to UTC")
        print("  3. Set Timezone to IST (UTC+05:30)")
        print("  4. Back to Main Menu")
        print("-" * 44)

        choice = input("Select an option (1-4): ").strip()

        if choice == "1":
            settings["24h"] = not settings["24h"]
            new_fmt = "24-Hour" if settings["24h"] else "12-Hour"
            print(f"Time format updated to {new_fmt}.")
            time.sleep(0.8)

        elif choice == "2":
            settings["tz"] = "UTC"
            print("Timezone updated to UTC.")
            time.sleep(0.8)

        elif choice == "3":
            settings["tz"] = "IST"
            print("Timezone updated to IST.")
            time.sleep(0.8)

        elif choice == "4":
            return

        else:
            print("Invalid choice. Please enter a number from 1 to 4.")
            time.sleep(0.9)

def display_main_menu(settings: dict) -> None:
    f_label = "24h" if settings["24h"] else "12h"

    clear_s()

    print("-" * 44)
    print("       TERMINAL DIGITAL CLOCK")
    print("-" * 44)

    print(f"  Active Settings: {f_label} format | Timezone: {settings['tz']}")

    print("-" * 44)
    print("  1. Clock Mode")
    print("  2. Alarm Mode")
    print("  3. Countdown Mode")
    print("  4. setting Mode")
    print("  5. Exit")
    print("-" * 44)


def main() -> None:

    settings = {
        "24h": True,
        "tz": "IST",
    }

    while True:
        display_main_menu(settings)

        choice = input("Choose a mode (1-4): ").strip()

        if choice == "1":
            clock_mode(settings)

        elif choice == "2":
            run_alarm_mode(settings)

        elif choice == "3":
            countdown_mode(settings)
        elif choice == "4":
            settings_mode(settings)

        elif choice == "5":
            clear_s()
            print("Goodbye!")
            break

        else:
            print("Invalid input. Please enter a number between 1 and 4.")
            time.sleep(0.9)


if __name__ == "__main__":
    main()