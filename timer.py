#!/usr/bin/env python3
"""
Focus Sprint Timer — Pomodoro CLI
Comandi: focus-sprint-timer> python timer.py
"""

import time
import json
import os
import sys
import threading
from datetime import date, datetime
from pathlib import Path

try:
    import winsound
    PLATFORM = "windows"
except ImportError:
    PLATFORM = "unix"

# ── Config ────────────────────────────────────────────────────────────────────

DATA_FILE = Path(__file__).parent / "stats.json"

DEFAULT_CONFIG = {
    "work_minutes": 25,
    "short_break_minutes": 5,
    "long_break_minutes": 15,
    "sessions_before_long_break": 4,
}

# ── ANSI colors ───────────────────────────────────────────────────────────────

class C:
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    CYAN   = "\033[96m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    RESET  = "\033[0m"

def colored(text, color):
    return f"{color}{text}{C.RESET}"

# ── Stats persistence ─────────────────────────────────────────────────────────

def load_stats():
    if DATA_FILE.exists():
        with open(DATA_FILE) as f:
            return json.load(f)
    return {}

def save_stats(stats):
    with open(DATA_FILE, "w") as f:
        json.dump(stats, f, indent=2)

def record_session(label, minutes):
    stats = load_stats()
    today = str(date.today())
    if today not in stats:
        stats[today] = {"work": 0, "sessions": 0, "breaks": 0}
    if label == "work":
        stats[today]["work"] += minutes
        stats[today]["sessions"] += 1
    else:
        stats[today]["breaks"] += minutes
    save_stats(stats)

def show_stats():
    stats = load_stats()
    if not stats:
        print(colored("Nessuna statistica ancora. Completa il tuo primo sprint!", C.DIM))
        return

    print(f"\n{colored('── Statistiche ──────────────────────────', C.BOLD)}")
    sorted_days = sorted(stats.keys(), reverse=True)[:7]
    for day in sorted_days:
        d = stats[day]
        bar = colored("█" * min(d["sessions"], 8), C.RED) + colored("░" * max(0, 8 - d["sessions"]), C.DIM)
        marker = colored(" ← oggi", C.YELLOW) if day == str(date.today()) else ""
        print(f"  {colored(day, C.CYAN)}  {bar}  {d['sessions']} sprint · {d['work']} min{marker}")
    print()

# ── Notification ──────────────────────────────────────────────────────────────

def notify(title, message):
    """Desktop notification — cross-platform best effort."""
    if PLATFORM == "windows":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x00001040)
        except Exception:
            pass
        try:
            winsound.Beep(1000, 400)
            winsound.Beep(1200, 300)
        except Exception:
            pass
    else:
        os.system(f'notify-send "{title}" "{message}" 2>/dev/null || true')
        print("\a", end="", flush=True)

# ── Countdown display ─────────────────────────────────────────────────────────

def countdown(total_seconds, label, color):
    start = time.time()
    stop_event = threading.Event()

    def _input_listener():
        input()
        stop_event.set()

    t = threading.Thread(target=_input_listener, daemon=True)
    t.start()

    try:
        while True:
            elapsed = time.time() - start
            remaining = max(0, total_seconds - elapsed)
            mins, secs = divmod(int(remaining), 60)
            bar_filled = int(30 * elapsed / total_seconds)
            bar = colored("█" * bar_filled, color) + colored("░" * (30 - bar_filled), C.DIM)
            line = f"\r  {colored(label, color + C.BOLD)}  {bar}  {colored(f'{mins:02d}:{secs:02d}', C.BOLD)}  {colored('[Invio per saltare]', C.DIM)}"
            print(line, end="", flush=True)

            if stop_event.is_set():
                print(f"\r{' ' * 80}\r  {colored('Saltato.', C.DIM)}")
                return False
            if remaining <= 0:
                print(f"\r{' ' * 80}\r  {colored('✓ Completato!', C.GREEN)}")
                return True
            time.sleep(0.25)
    except KeyboardInterrupt:
        print()
        raise

# ── Main loop ─────────────────────────────────────────────────────────────────

def configure(config):
    print(f"\n{colored('── Configura i tuoi sprint ──────────────', C.BOLD)}")
    fields = [
        ("work_minutes",                "Minuti di lavoro",              "25"),
        ("short_break_minutes",         "Minuti pausa breve",             "5"),
        ("long_break_minutes",          "Minuti pausa lunga",            "15"),
        ("sessions_before_long_break",  "Sprint prima della pausa lunga", "4"),
    ]
    for key, label, default in fields:
        val = input(f"  {label} [{colored(str(config[key]), C.CYAN)}]: ").strip()
        if val:
            try:
                config[key] = int(val)
            except ValueError:
                print(colored("  Valore non valido, mantenuto il precedente.", C.DIM))
    print()
    return config

def print_header():
    os.system("cls" if os.name == "nt" else "clear")
    print(f"\n{colored('  ██████╗ Focus Sprint Timer', C.RED + C.BOLD)}")
    print(f"  {colored('Pomodoro CLI — premi Ctrl+C per uscire', C.DIM)}\n")

def main():
    config = DEFAULT_CONFIG.copy()
    session_count = 0

    print_header()
    print(f"  {colored('[s]', C.CYAN)} Inizia  {colored('[c]', C.CYAN)} Configura  {colored('[t]', C.CYAN)} Statistiche  {colored('[q]', C.CYAN)} Esci\n")

    while True:
        try:
            cmd = input(colored("  > ", C.BOLD)).strip().lower()
        except KeyboardInterrupt:
            print(f"\n{colored('  Arrivederci!', C.DIM)}\n")
            sys.exit(0)
        except EOFError:
            sys.exit(0)

        if cmd in ("q", "esci", "exit"):
            print(f"\n{colored('  Arrivederci!', C.DIM)}\n")
            break

        elif cmd in ("t", "stats", "statistiche"):
            show_stats()

        elif cmd in ("c", "configura", "config"):
            config = configure(config)
            print_header()
            print(f"  {colored('[s]', C.CYAN)} Inizia  {colored('[c]', C.CYAN)} Configura  {colored('[t]', C.CYAN)} Statistiche  {colored('[q]', C.CYAN)} Esci\n")

        elif cmd in ("s", "start", "inizia", ""):
            print_header()
            print(f"  Sessione iniziata — {colored(str(config['work_minutes']) + ' min lavoro', C.RED)}, "
                  f"{colored(str(config['short_break_minutes']) + ' min pausa', C.GREEN)}\n")

            while True:
                session_count += 1
                long_break = (session_count % config["sessions_before_long_break"] == 0)
                sprint_label = f"Sprint #{session_count}"

                print(f"\n  {colored(sprint_label, C.BOLD + C.RED)} — {colored(str(datetime.now().strftime('%H:%M')), C.DIM)}")
                completed = countdown(config["work_minutes"] * 60, sprint_label, C.RED)

                if completed:
                    record_session("work", config["work_minutes"])
                    notify("Focus Sprint", f"Sprint #{session_count} completato! Prenditi una pausa.")

                if long_break:
                    break_mins = config["long_break_minutes"]
                    break_label = f"Pausa lunga ({break_mins} min)"
                    break_color = C.BLUE
                else:
                    break_mins = config["short_break_minutes"]
                    break_label = f"Pausa breve ({break_mins} min)"
                    break_color = C.GREEN

                print(f"\n  {colored(break_label, break_color + C.BOLD)}")
                b_completed = countdown(break_mins * 60, break_label, break_color)
                if b_completed:
                    record_session("break", break_mins)
                    notify("Focus Sprint", "Pausa finita — pronto per il prossimo sprint?")

                print(f"\n  {colored('[Invio]', C.CYAN)} Prossimo sprint  {colored('[q]', C.CYAN)} Menu principale\n")
                try:
                    nxt = input(colored("  > ", C.BOLD)).strip().lower()
                except (KeyboardInterrupt, EOFError):
                    print()
                    break
                if nxt in ("q", "esci", "menu"):
                    break

            print_header()
            show_stats()
            print(f"  {colored('[s]', C.CYAN)} Inizia  {colored('[c]', C.CYAN)} Configura  {colored('[t]', C.CYAN)} Statistiche  {colored('[q]', C.CYAN)} Esci\n")

        else:
            print(colored("  Comando non riconosciuto. Usa s / c / t / q.", C.DIM))


if __name__ == "__main__":
    main()
