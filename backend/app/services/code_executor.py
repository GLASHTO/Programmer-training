import asyncio
import uuid
from dataclasses import dataclass

from app.core.config import settings

MAX_OUTPUT = 10_000
# Запас на старт контейнера сверх времени, отведённого самому коду
STARTUP_GRACE = 10


class SandboxUnavailable(Exception):
    """Песочница не запустилась: вины участника нет, попытку не засчитываем."""


@dataclass
class ExecutionResult:
    success: bool
    output: str
    error: str | None = None


_slots = asyncio.Semaphore(settings.SANDBOX_CONCURRENCY)


class _OutputLimit(Exception):
    pass


async def _read_limited(stream: asyncio.StreamReader, kept: bytearray) -> None:
    while chunk := await stream.read(4096):
        kept += chunk
        if len(kept) > MAX_OUTPUT:
            raise _OutputLimit


async def _kill_container(name: str) -> None:
    proc = await asyncio.create_subprocess_exec(
        "docker", "kill", name, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL
    )
    await proc.wait()


async def run_python(code: str) -> ExecutionResult:
    async with _slots:
        return await _run(code)


async def _run(code: str) -> ExecutionResult:
    limit = settings.SANDBOX_TIMEOUT
    name = f"arena-{uuid.uuid4().hex}"
    command = [
        "docker", "run", "--rm", "-i", "--name", name,
        "--init",  # иначе python получит PID 1, а его timeout убить не может
        "--network", "none",
        "--memory", "128m", "--memory-swap", "128m",
        "--cpus", "0.5",
        "--pids-limit", "64",
        "--read-only", "--tmpfs", "/tmp:size=16m",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        settings.SANDBOX_IMAGE,
        # Таймер внутри контейнера: время его запуска не съедает лимит участника
        "timeout", "-s", "KILL", str(limit), "python", "-",
    ]  # fmt: skip

    try:
        proc = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise SandboxUnavailable("Docker не установлен") from exc

    async def feed() -> None:
        try:
            proc.stdin.write(code.encode("utf-8", errors="replace"))
            await proc.stdin.drain()
        except (BrokenPipeError, ConnectionResetError):
            pass
        proc.stdin.close()

    stdout, stderr = bytearray(), bytearray()

    def decoded(raw: bytearray) -> str:
        return raw[:MAX_OUTPUT].decode("utf-8", errors="replace")

    readers = [
        asyncio.create_task(coro)
        for coro in (_read_limited(proc.stdout, stdout), _read_limited(proc.stderr, stderr), feed())
    ]
    try:
        await asyncio.wait_for(asyncio.gather(*readers), limit + STARTUP_GRACE)
        exit_code = await asyncio.wait_for(proc.wait(), STARTUP_GRACE)
    except _OutputLimit:
        return ExecutionResult(False, decoded(stdout), f"Слишком длинный вывод: больше {MAX_OUTPUT} байт")
    except asyncio.TimeoutError:
        return ExecutionResult(False, decoded(stdout), f"Превышен лимит времени: {limit} с")
    finally:
        for task in readers:
            task.cancel()
        if proc.returncode is None:
            # Сначала клиент: пока он ждёт чтения вывода, docker kill зависает.
            # Сам контейнер от этого не останавливается — его гасим отдельно.
            proc.kill()
            await asyncio.gather(*readers, return_exceptions=True)
            await asyncio.gather(proc.stdout.read(), proc.stderr.read())
            await proc.wait()
            await _kill_container(name)

    output, error = decoded(stdout), decoded(stderr)
    if exit_code == 125:  # ошибка самого docker: нет образа, не запущен демон
        raise SandboxUnavailable(error.strip())
    if exit_code == 137:
        return ExecutionResult(False, output, f"Превышен лимит времени ({limit} с) или памяти (128 МБ)")
    if exit_code != 0:
        return ExecutionResult(False, output, error.strip() or f"Код завершения {exit_code}")
    return ExecutionResult(True, output)


def matches(output: str, expected: str) -> bool:
    """Сравнивает вывод с эталоном без учёта пробелов в конце строк и пустых строк по краям."""

    def normalize(text: str) -> list[str]:
        return [line.rstrip() for line in text.strip().splitlines()]

    return normalize(output) == normalize(expected)
