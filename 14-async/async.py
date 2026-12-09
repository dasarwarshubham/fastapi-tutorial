"""
================================================================================
COMPLETE PYTHON ASYNCIO MASTERCLASS (main.py)
================================================================================
Run in CMD / Terminal:
    python main.py

Covers everything from basic `async`/`await` to `TaskGroup`, `Semaphore`,
`Queue`, `Timeout`, `async for`, and offloading blocking code with `to_thread`.
Compatible with Python 3.9+ (automatically uses Python 3.11+ features when available).
================================================================================
"""

import asyncio
import sys
import time
from typing import AsyncGenerator


def header(title: str) -> None:
    print(f"\n{'=' * 72}")
    print(f" {title}")
    print(f"{'=' * 72}")


# ==============================================================================
# 1. SYNC vs. ASYNC: Sequential Await vs. Concurrent Execution
# ==============================================================================
def blocking_task(name: str, seconds: float) -> str:
    """Synchronous function: freezes the entire thread during time.sleep()."""
    time.sleep(seconds)
    return f"{name} finished (blocking)"


async def async_task(name: str, seconds: float) -> str:
    """Coroutine function: yields control to the Event Loop during await."""
    await asyncio.sleep(seconds)
    return f"{name} finished (async)"


async def lesson_1_sync_vs_async() -> None:
    header("LESSON 1: Sync vs. Sequential Await vs. Concurrent Async")

    # A. Synchronous (Blocking): 0.5s + 0.5s = ~1.0s
    t0 = time.perf_counter()
    r1 = blocking_task("Sync-1", 0.5)
    r2 = blocking_task("Sync-2", 0.5)
    print(f"[Sync]             {r1}, {r2} -> took {time.perf_counter() - t0:.2f}s")

    # B. Common Beginner Mistake: Calling `await` one-by-one!
    # Awaiting directly pauses here until Task-1 finishes, THEN starts Task-2.
    t0 = time.perf_counter()
    r1 = await async_task("SeqAsync-1", 0.5)
    r2 = await async_task("SeqAsync-2", 0.5)
    print(
        f"[Sequential await] {r1}, {r2} -> took {time.perf_counter() - t0:.2f}s (still sequential!)"
    )

    # C. True Concurrency: Schedule both on the Event Loop at the same time!
    # 0.5s + 0.5s runs concurrently -> ~0.50s total!
    t0 = time.perf_counter()
    results = await asyncio.gather(
        async_task("Concurrent-1", 0.5),
        async_task("Concurrent-2", 0.5),
    )
    print(f"[Concurrent]       {results} -> took {time.perf_counter() - t0:.2f}s")


# ==============================================================================
# 2. COROUTINES vs. TASKS & CANCELLATION (`asyncio.create_task`)
# ==============================================================================
async def background_worker(job_id: int) -> str:
    try:
        print(f"  [Job {job_id}] Started working...")
        await asyncio.sleep(1.0)
        print(f"  [Job {job_id}] Completed!")
        return f"Result-{job_id}"
    except asyncio.CancelledError:
        # Always clean up resources if a task is cancelled mid-flight
        print(f"  [Job {job_id}] Was cancelled cleanly!")
        raise


async def lesson_2_tasks_and_cancellation() -> None:
    header("LESSON 2: Tasks (create_task) & Cancellation")

    # Calling async_task() without await creates a coroutine object (does NOT run yet)
    coro = async_task("LazyCoroutine", 0.1)
    print(f"Created coroutine object (not running yet): {coro}")
    await coro  # Now it runs

    # Wrapping in create_task() schedules it immediately on the Event Loop
    task_a = asyncio.create_task(background_worker(1), name="Worker-1")
    task_b = asyncio.create_task(background_worker(2), name="Worker-2")

    await asyncio.sleep(0.2)  # Let both start running
    print(f"Is {task_a.get_name()} done? {task_a.done()}")

    # Cancel task_b before its 1.0s sleep finishes
    task_b.cancel()
    try:
        await task_b
    except asyncio.CancelledError:
        print("Main caught CancelledError from Worker-2.")

    # Wait for task_a to finish normally
    result_a = await task_a
    print(f"Worker-1 returned: {result_a}")


# ==============================================================================
# 3. `asyncio.gather()` & ERROR HANDLING (`return_exceptions=True`)
# ==============================================================================
async def fetch_service(name: str, delay: float, should_fail: bool = False) -> str:
    await asyncio.sleep(delay)
    if should_fail:
        raise ValueError(f"{name} crashed with 500 error!")
    return f"{name}: OK"


async def lesson_3_gather_and_errors() -> None:
    header("LESSON 3: asyncio.gather() & Error Handling")

    # By default, gather() raises the first exception immediately.
    # With return_exceptions=True, exceptions are returned as values in the list.
    outcomes = await asyncio.gather(
        fetch_service("AuthService", 0.2),
        fetch_service("BillingService", 0.3, should_fail=True),
        fetch_service("ProfileService", 0.1),
        return_exceptions=True,
    )

    for outcome in outcomes:
        if isinstance(outcome, Exception):
            print(f"  [Handled Error] -> {type(outcome).__name__}: {outcome}")
        else:
            print(f"  [Success]       -> {outcome}")


# ==============================================================================
# 4. STRUCTURED CONCURRENCY: `asyncio.TaskGroup` (Python 3.11+)
# ==============================================================================
async def lesson_4_task_group() -> None:
    header("LESSON 4: Structured Concurrency with asyncio.TaskGroup (Python 3.11+)")

    # TaskGroup guarantees:
    # 1. All tasks created inside `async with` finish before exiting the block.
    # 2. If ANY task raises an exception, all remaining sibling tasks are
    #    automatically cancelled (no orphaned background tasks!).
    if hasattr(asyncio, "TaskGroup"):
        async with asyncio.TaskGroup() as tg:
            t1 = tg.create_task(fetch_service("Inventory", 0.2))
            t2 = tg.create_task(fetch_service("Shipping", 0.3))
            t3 = tg.create_task(fetch_service("Notifications", 0.1))
        print("TaskGroup results:", [t1.result(), t2.result(), t3.result()])
    else:
        # Fallback for Python 3.9 / 3.10
        results = await asyncio.gather(
            fetch_service("Inventory", 0.2),
            fetch_service("Shipping", 0.3),
            fetch_service("Notifications", 0.1),
        )
        print(
            f"Python {sys.version_info.major}.{sys.version_info.minor} gather fallback:",
            results,
        )


# ==============================================================================
# 5. TIMEOUTS: `asyncio.wait_for()` & `asyncio.timeout()`
# ==============================================================================
async def slow_external_api() -> str:
    await asyncio.sleep(2.0)
    return "Finally responded"


async def lesson_5_timeouts() -> None:
    header("LESSON 5: Enforcing Deadlines (wait_for & asyncio.timeout)")

    # Method A: asyncio.wait_for() for a single awaitable
    try:
        await asyncio.wait_for(slow_external_api(), timeout=0.25)
    except (asyncio.TimeoutError, TimeoutError):
        print("  [wait_for] API timed out after 0.25s and was cancelled!")

    # Method B: asyncio.timeout() context manager (Python 3.11+) for multiple steps
    if hasattr(asyncio, "timeout"):
        try:
            async with asyncio.timeout(0.25):
                await asyncio.sleep(0.1)
                await slow_external_api()
        except TimeoutError:
            print("  [asyncio.timeout] Block exceeded 0.25s budget!")
    else:
        print("  [asyncio.timeout] Available in Python 3.11+ (use wait_for on 3.10).")


# ==============================================================================
# 6. `asyncio.as_completed()`: Process Fastest Results First
# ==============================================================================
async def query_mirror(mirror: str, latency: float) -> str:
    await asyncio.sleep(latency)
    return f"{mirror} ({latency:.2f}s)"


async def lesson_6_as_completed() -> None:
    header("LESSON 6: Streaming Fastest Results First (asyncio.as_completed)")

    tasks = [
        query_mirror("US-East", 0.40),
        query_mirror("Mumbai-South", 0.10),
        query_mirror("EU-Central", 0.25),
    ]

    # Yields futures in completion order (Mumbai -> EU -> US), not list order
    for completed_coro in asyncio.as_completed(tasks):
        result = await completed_coro
        print(f"  Received first available response: {result}")


# ==============================================================================
# 7. `asyncio.Semaphore`: Rate-Limiting Concurrent Operations
# ==============================================================================
async def download_page(page_num: int, sem: asyncio.Semaphore) -> str:
    # At most `limit` coroutines can enter this `async with sem:` block at once
    async with sem:
        print(f"  -> Downloading page {page_num}...")
        await asyncio.sleep(0.2)
        return f"Page-{page_num}"


async def lesson_7_semaphore() -> None:
    header("LESSON 7: Concurrency Limiting with asyncio.Semaphore")

    # Allow max 2 concurrent downloads out of 5 total pages
    sem = asyncio.Semaphore(2)
    pages = await asyncio.gather(*(download_page(i, sem) for i in range(1, 6)))
    print("Downloaded all pages safely:", pages)


# ==============================================================================
# 8. `asyncio.Lock`: Protecting Shared State Across `await` Points
# ==============================================================================
class AsyncBankAccount:
    def __init__(self, balance: int) -> None:
        self.balance = balance
        self._lock = asyncio.Lock()

    async def withdraw(self, who: str, amount: int) -> None:
        # Without a Lock, both coroutines could read balance=100 before either deducts!
        async with self._lock:
            if self.balance >= amount:
                await asyncio.sleep(0.1)  # Simulated async DB write
                self.balance -= amount
                print(f"  [{who}] Withdrew {amount}. Remaining balance: {self.balance}")
            else:
                print(
                    f"  [{who}] Insufficient funds for {amount}. Balance: {self.balance}"
                )


async def lesson_8_lock() -> None:
    header("LESSON 8: Preventing Race Conditions with asyncio.Lock")

    account = AsyncBankAccount(balance=100)
    await asyncio.gather(
        account.withdraw("Alice", 80),
        account.withdraw("Bob", 80),
    )


# ==============================================================================
# 9. `asyncio.Queue`: Producer-Consumer Pattern
# ==============================================================================
async def producer(queue: asyncio.Queue[str], count: int) -> None:
    for i in range(1, count + 1):
        await asyncio.sleep(0.08)
        item = f"Event-{i}"
        await queue.put(item)
        print(f"  [Producer] Queued {item}")


async def consumer(name: str, queue: asyncio.Queue[str]) -> None:
    while True:
        item = await queue.get()
        try:
            await asyncio.sleep(0.15)  # Simulate async processing
            print(f"  [{name}] Processed {item}")
        finally:
            queue.task_done()  # Signal that this item is finished


async def lesson_9_queue() -> None:
    header("LESSON 9: Producer-Consumer Pipeline with asyncio.Queue")

    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=3)

    # Start 2 background consumer workers
    workers = [
        asyncio.create_task(consumer("Worker-A", queue)),
        asyncio.create_task(consumer("Worker-B", queue)),
    ]

    # Produce 4 items and wait until queue is completely drained
    await producer(queue, count=4)
    await queue.join()

    # Shut down infinite consumer loops cleanly
    for w in workers:
        w.cancel()


# ==============================================================================
# 10. `async with` & `async for`: Async Context Managers & Generators
# ==============================================================================
class AsyncDBConnection:
    async def __aenter__(self) -> "AsyncDBConnection":
        await asyncio.sleep(0.05)
        print("  [DB] Connection opened")
        return self

    async def query(self, sql: str) -> str:
        await asyncio.sleep(0.05)
        return f"Rows for `{sql}`"

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await asyncio.sleep(0.05)
        print("  [DB] Connection closed")


async def token_stream(tokens: list[str]) -> AsyncGenerator[str, None]:
    """Async generator yielding chunks over time (like streaming LLM tokens)."""
    for tok in tokens:
        await asyncio.sleep(0.08)
        yield tok


async def lesson_10_async_iterators_and_context() -> None:
    header("LESSON 10: `async with` & `async for` (Streaming)")

    async with AsyncDBConnection() as db:
        res = await db.query("SELECT * FROM users")
        print(f"  [DB] {res}")

    print("  [Stream] ", end="", flush=True)
    async for chunk in token_stream(
        ["Hello", " ", "from", " ", "async", " ", "generator!"]
    ):
        print(chunk, end="", flush=True)
    print()


# ==============================================================================
# 11. BRIDGING BLOCKING CODE: `asyncio.to_thread()`
# ==============================================================================
def legacy_blocking_io(seconds: float) -> str:
    """Simulates standard `requests.get()`, `sqlite3`, or file I/O."""
    time.sleep(seconds)
    return "Legacy I/O finished without blocking Event Loop!"


async def lesson_11_to_thread() -> None:
    header("LESSON 11: Offloading Blocking I/O with asyncio.to_thread()")

    t0 = time.perf_counter()
    # Runs blocking_task in a background thread pool while async_task runs on Event Loop
    res_thread, res_async = await asyncio.gather(
        asyncio.to_thread(legacy_blocking_io, 0.3),
        async_task("Heartbeat", 0.3),
    )
    print(f"  {res_thread}")
    print(f"  {res_async} (Total time: {time.perf_counter() - t0:.2f}s)")


# ==============================================================================
# 12. REAL-WORLD MINI EXAMPLE: Concurrent User Dashboard Aggregator
# ==============================================================================
async def get_user_dashboard(user_id: int) -> dict:
    """Combines Semaphore + Timeout + gather like a FastAPI endpoint handler."""
    sem = asyncio.Semaphore(3)

    async def safe_call(endpoint: str, delay: float) -> dict:
        async with sem:
            await asyncio.sleep(delay)
            return {endpoint: f"data_for_user_{user_id}"}

    profile, orders, alerts = await asyncio.wait_for(
        asyncio.gather(
            safe_call("profile", 0.15),
            safe_call("orders", 0.25),
            safe_call("alerts", 0.10),
        ),
        timeout=1.0,
    )

    return {
        "user_id": user_id,
        **profile,
        **orders,
        **alerts,
    }


async def lesson_12_real_world_example() -> None:
    header("LESSON 12: Real-World Dashboard Aggregator")
    t0 = time.perf_counter()
    dashboard = await get_user_dashboard(user_id=42)
    print(f"  Dashboard payload: {dashboard}")
    print(f"  Aggregated 3 microservices in {time.perf_counter() - t0:.2f}s!")


# ==============================================================================
# ENTRY POINT: `asyncio.run()` boots the Event Loop, runs `main()`, and closes it
# ==============================================================================
async def main() -> None:
    await lesson_1_sync_vs_async()
    await lesson_2_tasks_and_cancellation()
    await lesson_3_gather_and_errors()
    await lesson_4_task_group()
    await lesson_5_timeouts()
    await lesson_6_as_completed()
    await lesson_7_semaphore()
    await lesson_8_lock()
    await lesson_9_queue()
    await lesson_10_async_iterators_and_context()
    await lesson_11_to_thread()
    await lesson_12_real_world_example()


if __name__ == "__main__":
    asyncio.run(main())
