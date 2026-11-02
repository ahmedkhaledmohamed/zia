"""Run native UI journeys against owned local services and explicit synthetic inference."""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

from bootstrap import BLOCKER, INJECT
from safety import require_local_docker_host

HERE = Path(__file__).resolve().parent


def run(args, *, cwd=None, env=None, log=None, timeout=120):
    stream = log.open("w") if log else None
    process = subprocess.Popen(
        args,
        cwd=cwd,
        env=env,
        stdout=stream or subprocess.PIPE,
        stderr=subprocess.STDOUT if stream else subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout)
        if process.returncode:
            raise subprocess.CalledProcessError(
                process.returncode, args, stdout, stderr
            )
        return (stdout or "").strip()
    except (subprocess.SubprocessError, KeyboardInterrupt):
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.communicate(timeout=5)
            except ProcessLookupError:
                pass
        raise
    finally:
        if stream:
            stream.close()


def case_durations(log):
    durations = {}
    for name, seconds in re.findall(
        r"Test Case '-\[AcceptanceTests.Flows (\w+)\]' (?:passed|failed) \(([0-9.]+) seconds\)",
        log,
    ):
        durations[name] = max(durations.get(name, 0), float(seconds))
    return durations


def require_bounded_durations(selected, durations):
    if set(durations) != set(selected):
        raise RuntimeError("Missing selected journey durations")
    if any(not 0 <= seconds <= 120 for seconds in durations.values()):
        raise RuntimeError(
            "A journey exceeded 120 seconds; inspect UI and host sleep logs"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=HERE.parents[1])
    parser.add_argument("--output", type=Path, help="A new private artifact directory")
    parser.add_argument(
        "--package-cache",
        type=Path,
        help="Optional existing Xcode SourcePackages directory",
    )
    parser.add_argument(
        "--only", action="append", default=[], help="A test method name, repeatable"
    )
    parser.add_argument(
        "--delay-notification-seconds",
        type=int,
        default=0,
        help="Inject a bounded permission callback delay only in the copied test app",
    )
    parser.add_argument(
        "--runtime", help="An installed iOS runtime identifier; defaults to the newest"
    )
    args = parser.parse_args()
    if not 0 <= args.delay_notification_seconds <= 60:
        parser.error("Notification delay must be between 0 and 60 seconds")
    source = args.source_root.resolve()
    if sys.version_info < (3, 11):  # noqa: UP036 -- fail before provisioning on older system Python
        parser.error("Use Python3.11+ with backend/api/requirements.txt installed")
    try:
        require_local_docker_host(os.environ)
    except RuntimeError as error:
        parser.error(str(error))
    for name in ["psycopg", "cryptography", "uvicorn"]:
        if importlib.util.find_spec(name) is None:
            parser.error(
                "Install backend/api/requirements.txt in a dedicated virtual environment first"
            )
    tools = {}
    for name in ["docker", "xcrun", "xcodebuild", "xcodegen", "git"]:
        path = shutil.which(name) or str(Path("/opt/homebrew/bin") / name)
        if not Path(path).is_file():
            parser.error("Missing prerequisite: " + name)
        tools[name] = path
    template = (HERE / "Flows.swift.in").read_text()
    cases = re.findall(r"func (test\w+)\(", template)
    if set(args.only) - set(cases):
        parser.error("Unknown test method")
    selected = args.only or cases
    if not run(
        [
            tools["docker"],
            "context",
            "inspect",
            "--format",
            "{{.Endpoints.docker.Host}}",
        ]
    ).startswith("unix://"):
        parser.error("Only a local Docker context is permitted")
    if args.output:
        output = args.output.resolve()
        output.mkdir(mode=0o700, parents=True, exist_ok=False)
    else:
        output = Path(tempfile.mkdtemp(prefix="zia-ios-acceptance-"))
    print("Acceptance artifacts:", output, flush=True)
    nonce = uuid.uuid4().hex
    containers = []
    simulator = None
    server = None
    server_log = None
    report = {
        "source_commit": run(["git", "-C", str(source), "rev-parse", "HEAD"]),
        "synthetic_inference_and_retrieval": True,
        "production_writes": False,
        "shipping_source_modified": False,
        "expected_cases": selected,
        "status": "running",
    }

    source_diff = run(
        [
            "git",
            "-C",
            str(source),
            "diff",
            "HEAD",
            "--",
            "apps/ios",
            "backend",
            "contracts",
        ]
    )
    report["xcode"] = run([tools["xcodebuild"], "-version"])
    execution_files = sorted(
        path
        for path in HERE.iterdir()
        if path.suffix in {".py", ".in", ".yml", ".toml"}
    )
    report["harness_sha256"] = hashlib.sha256(
        b"".join(
            path.name.encode() + b"\0" + path.read_bytes() for path in execution_files
        )
    ).hexdigest()
    report["source_has_changes"] = bool(source_diff)
    report["source_diff_sha256"] = hashlib.sha256(source_diff.encode()).hexdigest()

    def container(image, port, extra=()):
        cid = run(
            [
                tools["docker"],
                "run",
                "--rm",
                "--label",
                "zia.acceptance.run=" + nonce,
                "-p",
                "127.0.0.1::" + str(port),
                *extra,
                "-d",
                image,
            ]
        )
        containers.append(cid)
        binding = run([tools["docker"], "port", cid, str(port) + "/tcp"])
        assert binding.startswith("127.0.0.1:")
        return cid, int(binding.rsplit(":", 1)[1])

    try:
        preflight = output / "UITest-preflight.swift"
        preflight.write_text(template)
        run(
            [tools["xcrun"], "swiftc", "-frontend", "-parse", str(preflight)],
            log=output / "template-parse.log",
        )
        import psycopg
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        cid, db_port = container(
            "pgvector/pgvector:pg16",
            5432,
            [
                "-e",
                "POSTGRES_HOST_AUTH_METHOD=trust",
                "-e",
                "POSTGRES_DB=zia_acceptance",
                "--tmpfs",
                "/var/lib/postgresql/data",
            ],
        )
        _, redis_port = container("redis:7-alpine", 6379)
        dsn = f"postgresql://postgres@127.0.0.1:{db_port}/zia_acceptance"
        for _ in range(80):
            try:
                with psycopg.connect(dsn, connect_timeout=1):
                    break
            except psycopg.OperationalError:
                time.sleep(0.25)
        else:
            raise RuntimeError("Owned PostgreSQL did not become ready")
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        for name, data in [
            (
                "jwt-private.pem",
                key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                ),
            ),
            (
                "jwt-public.pem",
                key.public_key().public_bytes(
                    serialization.Encoding.PEM,
                    serialization.PublicFormat.SubjectPublicKeyInfo,
                ),
            ),
        ]:
            path = output / name
            path.write_bytes(data)
            path.chmod(0o600)
        env = {
            key: os.environ[key]
            for key in ["PATH", "HOME", "TMPDIR", "LANG"]
            if key in os.environ
        }
        for variable in ["DOCKER_CONTEXT", "DOCKER_HOST"]:
            if variable in os.environ:
                env[variable] = os.environ[variable]
        env.update(
            DATABASE_URL=dsn,
            REDIS_URL=f"redis://127.0.0.1:{redis_port}/0",
            PYTHONPATH=str(source / "backend/gateway"),
            VERCEL="1",
            JWT_SIGNING_KEY_PATH=str(output / "jwt-private.pem"),
            JWT_VERIFY_KEY_PATH=str(output / "jwt-public.pem"),
            TOGETHER_API_KEY="synthetic-local-only",
            OPENAI_API_KEY="synthetic-local-only",
            ANTHROPIC_API_KEY="synthetic-local-only",
            ROUTING_CHEAP_MODEL="together/Qwen/Qwen3.5-9B",
            ROUTING_EXPENSIVE_MODEL="together/Qwen/Qwen3.5-9B",
            ONLINE_EVAL_SAMPLE_PCT="0",
            USE_LLM_CACHE="0",
            POSTHOG_API_KEY="",
            SENTRY_DSN="",
            OTEL_SDK_DISABLED="true",
            PYTHON_DOTENV_DISABLED="1",
            ZIA_ACCEPTANCE_DB_ID=cid,
            ZIA_ACCEPTANCE_RUN=nonce,
            ZIA_ACCEPTANCE_SOURCE_COMMIT=report["source_commit"],
        )
        config = output / "environment.json"
        config.write_text(json.dumps(env))
        config.chmod(0o600)
        run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=source / "backend/gateway",
            env=env,
            log=output / "migrations.log",
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        (output / "server-port").write_text(str(port))
        server_log = (output / "server.log").open("w")
        server = subprocess.Popen(
            [sys.executable, str(HERE / "server.py"), str(output), str(source)],
            env=env,
            stdout=server_log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        for _ in range(80):
            if server.poll() is not None:
                raise RuntimeError("Local server exited; inspect server.log")
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/test/status", timeout=1
                ):
                    break
            except OSError:
                time.sleep(0.25)
        else:
            raise RuntimeError("Local server did not become ready")

        # Build only from tracked native files copied to private temporary storage.
        # No in-place source injection, signing material, env files or ignored app data.
        project = output / "source"
        files = run(["git", "-C", str(source), "ls-files", "apps/ios"]).splitlines()
        for relative in files:
            original = source / relative
            if original.is_symlink():
                raise RuntimeError("Unexpected symlink in native sources")
            target = project / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, target)
        app_source = project / "apps/ios/ParentingAssistant/ParentingAssistantApp.swift"
        ordinary = app_source.read_text()
        marker = "    init() {\n        // Configure global navigation"
        if ordinary.count(marker) != 1:
            raise RuntimeError("App initialization changed; review the test bootstrap")
        changed = ordinary.replace(
            marker,
            "    init() {\n" + INJECT + "        // Configure global navigation",
            1,
        )
        changed = changed.replace("        Analytics.configure()", "").replace(
            "        ErrorTracking.configure()", ""
        )
        app_source.write_text(changed + BLOCKER)
        report["notification_delay_seconds"] = args.delay_notification_seconds
        if args.delay_notification_seconds:
            manager = (
                project
                / "apps/ios/ParentingAssistant/Services/NotificationManager.swift"
            )
            text = manager.read_text()
            marker = "    func requestPushNotificationAuthorization() async -> Bool {"
            if text.count(marker) != 1:
                raise RuntimeError(
                    "Notification callback changed; review fault injection"
                )
            manager.write_text(
                text.replace(
                    marker,
                    marker
                    + "\n        try? await Task.sleep(nanoseconds: "
                    + str(args.delay_notification_seconds * 1_000_000_000)
                    + ")",
                    1,
                )
            )
        report["ordinary_app_sha256"] = hashlib.sha256(ordinary.encode()).hexdigest()
        command = [
            tools["xcodebuild"],
            "-project",
            "ParentingAssistant.xcodeproj",
            "-scheme",
            "ParentingAssistant",
            "-configuration",
            "Debug",
            "-destination",
            "generic/platform=iOS Simulator",
            "-derivedDataPath",
            str(output / "derived-app"),
            "CODE_SIGNING_ALLOWED=NO",
            "COMPILER_INDEX_STORE_ENABLE=NO",
            "ARCHS=arm64",
            "ONLY_ACTIVE_ARCH=YES",
            "build",
        ]
        if args.package_cache:
            command[1:1] = [
                "-clonedSourcePackagesDirPath",
                str(args.package_cache.resolve()),
            ]
        run(
            command, cwd=project / "apps/ios", log=output / "app-build.log", timeout=900
        )
        available = json.loads(
            run([tools["xcrun"], "simctl", "list", "devices", "available", "--json"])
        )
        phones = [
            (runtime, device["deviceTypeIdentifier"])
            for runtime, devices in available["devices"].items()
            if ".iOS-" in runtime
            for device in devices
            if device["name"].startswith("iPhone") and device.get("isAvailable")
        ]
        if args.runtime:
            phones = [phone for phone in phones if phone[0] == args.runtime]
        if not phones:
            raise RuntimeError(
                "Install an iOS runtime with an available iPhone simulator first"
            )
        runtime, device_type = max(
            phones,
            key=lambda phone: tuple(
                int(part) for part in phone[0].split(".iOS-", 1)[1].split("-")
            ),
        )
        report.update(runtime=runtime, device_type=device_type)
        simulator = run(
            [
                tools["xcrun"],
                "simctl",
                "create",
                "Zia acceptance " + nonce[:8],
                device_type,
                runtime,
            ]
        )
        report["simulator_id"] = simulator
        (output / "run-state.json").write_text(
            json.dumps(
                {
                    "simulator_id": simulator,
                    "containers": containers,
                    "run_label": nonce,
                    "backend_pid": server.pid,
                    "source_commit": report["source_commit"],
                },
                indent=2,
            )
        )
        run([tools["xcrun"], "simctl", "boot", simulator])
        run([tools["xcrun"], "simctl", "bootstatus", simulator, "-b"], timeout=180)
        run(
            [
                tools["xcrun"],
                "simctl",
                "install",
                simulator,
                str(
                    output
                    / "derived-app/Build/Products/Debug-iphonesimulator/ParentingAssistant.app"
                ),
            ]
        )
        (output / "UITests").mkdir()
        (output / "UITests/Flows.swift").write_text(
            template.replace("__PORT__", str(port))
        )
        shutil.copyfile(HERE / "project.yml", output / "project.yml")
        run([tools["xcodegen"], "generate"], cwd=output, log=output / "project.log")
        result = output / "acceptance.xcresult"
        command = [
            tools["xcodebuild"],
            "test",
            "-project",
            "ZiaSimulatorAcceptance.xcodeproj",
            "-scheme",
            "Acceptance",
            "-destination",
            "platform=iOS Simulator,id=" + simulator,
            "-derivedDataPath",
            str(output / "derived-tests"),
            "-resultBundlePath",
            str(result),
            "-test-timeouts-enabled",
            "YES",
            "-default-test-execution-time-allowance",
            "120",
            "-maximum-test-execution-time-allowance",
            "120",
            "CODE_SIGNING_ALLOWED=NO",
        ]
        command.extend(
            "-only-testing:AcceptanceTests/Flows/" + name for name in selected
        )
        try:
            run(
                command,
                cwd=output,
                log=output / "ui-tests.log",
                timeout=min(1200, max(180, len(selected) * 120 + 60)),
            )
        finally:
            text = (output / "ui-tests.log").read_text()
            report["cases"] = dict(
                re.findall(
                    r"Test Case '-\[AcceptanceTests.Flows (\w+)\]' (passed|failed)",
                    text,
                )
            )
            report["case_duration_seconds"] = case_durations(text)
            report["over_budget_cases"] = [
                name
                for name, seconds in report["case_duration_seconds"].items()
                if seconds > 120
            ]
        require_bounded_durations(selected, report["case_duration_seconds"])
        if report["cases"] != dict.fromkeys(selected, "passed"):
            raise RuntimeError("Selected journeys did not all pass")
        run(
            [
                tools["xcrun"],
                "xcresulttool",
                "export",
                "attachments",
                "--path",
                str(result),
                "--output-path",
                str(output / "screenshots"),
                "--filter",
                "*.png",
            ]
        )
        report["status"] = "passed"
    except (
        RuntimeError,
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        AssertionError,
        ImportError,
        KeyboardInterrupt,
    ) as error:
        report["status"] = "failed"
        # Avoid echoing process environments/arguments that can contain local credentials.
        report["error_type"] = type(error).__name__
        print("Acceptance failed; inspect retained phase logs.", flush=True)
    finally:
        cleanup = []
        if server and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(server.pid, signal.SIGKILL)
                server.wait(timeout=5)
        if server_log:
            server_log.close()
        if simulator:
            for action in ["shutdown", "delete"]:
                try:
                    run([tools["xcrun"], "simctl", action, simulator])
                except (OSError, subprocess.SubprocessError):
                    cleanup.append("simulator " + action)
        # Discover a container created just before an interrupted Docker command returned its ID.
        try:
            discovered = run(
                [
                    tools["docker"],
                    "ps",
                    "--no-trunc",
                    "-aq",
                    "--filter",
                    "label=zia.acceptance.run=" + nonce,
                ]
            )
            containers = list(dict.fromkeys([*containers, *discovered.splitlines()]))
        except (OSError, subprocess.SubprocessError):
            cleanup.append("owned container discovery")
        for cid in containers:
            try:
                info = json.loads(run([tools["docker"], "inspect", cid]))[0]
                if info["Config"]["Labels"]["zia.acceptance.run"] != nonce:
                    raise RuntimeError("Container ownership changed; refusing cleanup")
                run([tools["docker"], "rm", "-f", cid])
            except (
                OSError,
                subprocess.SubprocessError,
                ValueError,
                KeyError,
                RuntimeError,
            ):
                cleanup.append("owned container removal")
        for name in ["environment.json", "jwt-private.pem", "jwt-public.pem"]:
            (output / name).unlink(missing_ok=True)
        report["cleanup_errors"] = cleanup
        if cleanup:
            report["status"] = "failed"
        (output / "summary.json").write_text(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1


def cancel_run(signum, frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, cancel_run)
    raise SystemExit(main())
