"""Entry point. Installer/diagnostic commands never start the resident UI."""
import argparse
from datetime import datetime
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import time


def installed_profile(executable):
    """Direct launches must use the same profile as setup and the shortcuts."""
    directory = Path(executable).resolve().parent
    try:
        manifest = json.loads((directory / "bundle-install.json").read_text(encoding="utf-8-sig"))
        data = Path(manifest["DataDir"])
        if (manifest["Marker"] == "GameTimeMonitor.bundle.v1"
                and Path(manifest["InstallDir"]).resolve() == directory
                and data.is_absolute() and not data.resolve().is_relative_to(directory)):
            return data
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def default_data():
    # An unpacked source launcher must reuse the installed user's catalog.
    if os.name == "nt":
        import ctypes
        if getattr(sys, "frozen", False):
            profile = installed_profile(sys.executable)
            if profile is not None:
                return profile
        buffer = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buffer) == 0:
            installed = Path(buffer.value) / "GameTimeMonitor"
            if getattr(sys, "frozen", False):
                return installed / "data"
            try:
                manifest = json.loads((installed / "install.json").read_text(encoding="utf-8-sig"))
                if (manifest.get("Marker") == "GameTimeMonitor.v1" and
                        Path(manifest["InstallDir"]).resolve() == installed.resolve() and (installed / "main.py").is_file()):
                    return installed / "data"
            except (OSError, ValueError, KeyError):
                pass
    return Path(__file__).resolve().parent / "data"


def main():
    if sys.argv[1:] == ['--restriction-audio-guard']:
        from gametime.restriction_audio import run_guard
        run_guard(); return
    parser = argparse.ArgumentParser(description="Windows 11 Keep Improving")
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--background", action="store_true")
    parser.add_argument("--hub", action="store_true", help="Open the integrated Gaming Hub, reusing the running monitor")
    parser.add_argument("--configure", action="store_true")
    parser.add_argument("--games-root")
    parser.add_argument("--language", choices=("en", "hu"))
    parser.add_argument("--enable-hub", action="store_true")
    parser.add_argument("--sync-hub", action="store_true")
    parser.add_argument("--scan-once", action="store_true")
    parser.add_argument("--stop-wait", type=float)
    parser.add_argument("--diagnose", action="store_true")
    parser.add_argument("--report", type=Path, help="Write command results as JSON (also works without a console)")
    args = parser.parse_args()
    if args.enable_hub and not args.configure:
        parser.error("Use --enable-hub with --configure.")
    if args.language and not args.configure:
        parser.error("Use --language with --configure.")
    if args.diagnose and (args.configure or args.scan_once or args.sync_hub):
        parser.error("Run --diagnose separately from configuration and scanning.")
    if os.name != "nt":
        parser.error("Windows 11 is required.")
    if args.data_dir is None:
        args.data_dir = default_data()
    args.data_dir.mkdir(parents=True, exist_ok=True)
    from gametime.win32 import Instance
    instance = Instance(args.data_dir)
    if args.stop_wait is not None:
        deadline = time.monotonic() + args.stop_wait
        while not instance.acquired:
            (args.data_dir / "stop.request").touch()
            instance.close()
            if time.monotonic() >= deadline:
                raise RuntimeError("The monitor did not stop in time. Use Exit monitor in the tray menu.")
            time.sleep(0.2)
            instance = Instance(args.data_dir)
        instance.close()
        (args.data_dir / "stop.request").unlink(missing_ok=True)
        return
    if not instance.acquired and not args.diagnose:
        instance.close()
        if args.configure or args.scan_once or args.sync_hub:
            raise RuntimeError("Stop the running monitor before changing configuration.")
        if not args.background:
            (args.data_dir / ("show-hub.request" if args.hub else "show.request")).touch()
        return
    if instance.acquired:
        (args.data_dir / "stop.request").unlink(missing_ok=True)
    handler = RotatingFileHandler(args.data_dir / "monitor.log", maxBytes=512_000, backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    from gametime.store import Store
    store = Store(args.data_dir / "usage.sqlite3")
    def report(value):
        content = json.dumps(value, ensure_ascii=False)
        if sys.stdout is not None:
            print(content)
        if args.report:
            args.report.write_text(content, encoding="utf-8")
    try:
        if args.configure:
            settings = store.settings()
            if args.games_root:
                settings.games_root = str(Path(args.games_root).resolve())
            if args.enable_hub:
                settings.hub_enabled = True
            if args.language:
                settings.language = args.language
            store.save_settings(settings)
        if args.scan_once:
            from gametime.model import LAUNCHER_SOURCES
            from gametime.discovery import Discovery, preserve_unreadable
            discovery = Discovery(store.settings(), minecraft=True)
            launchers = preserve_unreadable(discovery.scan_launchers(), store.games(True), discovery.errors)
            games = discovery.scan_games()
            store.reconcile(launchers, lambda g: g.source in LAUNCHER_SOURCES)
            store.reconcile(games, lambda g: g.source == "Games")
            report({"games": len(launchers) + len(games), "metadata_pending": discovery.errors})
        if args.sync_hub:
            from gametime.hub import Hub
            hub = Hub(args.data_dir)
            try:
                report(hub.sync(store.settings(), store.games(True), store.rules(), store.overrides()))
            finally:
                hub.bridge.close()
        if args.diagnose:
            from gametime import __version__
            from gametime.win32 import sample
            current = sample()
            from gametime.overlay_consent import Consents,MinimizeConsents
            report({"version": __version__, "python": sys.version, "data": str(args.data_dir),
                              "interactive": current.interactive, "foreground_readable": bool(current.path),
                              "installed_games": len(store.games(True)),
                              "games_root": store.settings().games_root, "hub_enabled": store.settings().hub_enabled,
                              "language": store.settings().language,
                              "overlay_enabled": store.settings().overlay_enabled,
                              "overlay_rtss_auto": store.settings().overlay_rtss_auto,
                              "overlay_risk_consent_count": len(Consents(store).accepted),
                              "protected_game_display_enabled": Consents(store).display_enabled,
                              "minimize_risk_consent_count": len(MinimizeConsents(store).accepted),
                              "overlay_font_size": store.settings().overlay_font_size,
                              "overlay_color_normal": store.settings().overlay_color_normal,
                              "overlay_color_warning": store.settings().overlay_color_warning,
                              "custom_message_count": sum(bool(value.strip()) for value in store.settings().notification_messages.values()),
                              "notification_sound": store.settings().notification_sound,
                              "weekend_enabled": store.settings().weekend_enabled,
                              "scheduled_day_count": len(store.settings().daily_schedules),
                              "game_countdown_count": len(store.settings().game_overlays),
                              "game_limit_count": len(store.settings().game_limits),
                              "overlay_replace_warning": store.settings().overlay_replace_warning,
                              "limit_popup_enabled": store.settings().limit_popup_enabled,
                              "restriction_enabled": store.settings().restriction_enabled,
                              "restriction_seconds": store.settings().restriction_seconds,
                              "bedtime_enabled": store.settings().bedtime_enabled,
                              "bedtime_warning_minute": store.settings().bedtime_warning_minute,
                              "bedtime_minute": store.settings().bedtime_minute,
                              "bedtime_resume_minute": store.settings().bedtime_resume_minute,
                              "bedtime_minimize": store.settings().bedtime_minimize,
                              "bedtime_caps_budget": store.settings().bedtime_caps_budget,
                              "budget_reset_minute": store.settings().budget_reset_minute,
                              "check_updates": store.settings().check_updates,
                              "pause_when_idle": store.settings().pause_when_idle,
                              "idle_timeout_seconds": store.settings().idle_timeout_seconds,
                              "media_prevents_idle": store.settings().media_prevents_idle,
                              "tracking_started_on": store.tracking_started_on(),
                              "today_seconds": sum(store.totals(datetime.now().date()).values())})
        if args.configure or args.scan_once or args.diagnose or args.sync_hub:
            return
        from gametime.qt_ui import run
        logging.info("Monitor started: pid=%s data=%s background=%s", os.getpid(), args.data_dir, args.background)
        run(store, args.data_dir, args.background)
    finally:
        store.close()
        instance.close()


def startup_failure(error):
    """Keep useful diagnostics even when opening the profile itself failed."""
    import tempfile
    import traceback
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="KeepImproving-startup-",
                                         suffix=".log", delete=False) as report:
            traceback.print_exception(error, file=report)
        return f"{type(error).__name__}: {error}\n\n{report.name}"
    except OSError:
        return f"{type(error).__name__}: {error}"


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        logging.exception("Keep Improving could not start")
        if os.name == "nt":
            import ctypes
            hu = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff == 0x0e
            title = "A Keep Improving nem indult el" if hu else "Keep Improving could not start"
            ctypes.windll.user32.MessageBoxW(None, startup_failure(error), title, 0x10)
            # Report failure to setup without a second, generic frozen 'main' dialog.
            sys.exit(1)
        raise
