import aiosqlite


class Database:
    def __init__(self, path: str) -> None:
        self.path = path

    async def initialize(self) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("PRAGMA journal_mode=WAL")
            await db.execute("PRAGMA foreign_keys=ON")
            await db.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY,
                    language TEXT NOT NULL CHECK(language IN ('ru', 'en')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    primary_path TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'ready',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(telegram_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_jobs_expiry ON jobs(expires_at);
                """
            )
            await db.commit()

    async def upsert_user(self, telegram_id: int, language: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO users (telegram_id, language) VALUES (?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    language = excluded.language,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (telegram_id, language),
            )
            await db.commit()

    async def get_language(self, telegram_id: int) -> str | None:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                "SELECT language FROM users WHERE telegram_id = ?", (telegram_id,)
            )
            row = await cursor.fetchone()
        return row[0] if row else None

    async def create_job(
        self, job_id: str, user_id: int, primary_path: str, expires_at: str
    ) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT INTO jobs (id, user_id, primary_path, expires_at) VALUES (?, ?, ?, ?)",
                (job_id, user_id, primary_path, expires_at),
            )
            await db.commit()

    async def get_active_job(self, job_id: str, user_id: int) -> tuple[str, str] | None:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                """
                SELECT primary_path, status FROM jobs
                WHERE id = ? AND user_id = ? AND expires_at > CURRENT_TIMESTAMP
                """,
                (job_id, user_id),
            )
            row = await cursor.fetchone()
        return (row[0], row[1]) if row else None

    async def mark_job_completed(self, job_id: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("UPDATE jobs SET status = 'completed' WHERE id = ?", (job_id,))
            await db.commit()

    async def claim_ready_job(self, job_id: str, user_id: int) -> str | None:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                """
                UPDATE jobs SET status = 'processing'
                WHERE id = ? AND user_id = ? AND status = 'ready' AND expires_at > CURRENT_TIMESTAMP
                """,
                (job_id, user_id),
            )
            if cursor.rowcount != 1:
                await db.rollback()
                return None
            cursor = await db.execute("SELECT primary_path FROM jobs WHERE id = ?", (job_id,))
            row = await cursor.fetchone()
            await db.commit()
        return row[0] if row else None

    async def release_job(self, job_id: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE jobs SET status = 'ready' WHERE id = ? AND status = 'processing'", (job_id,)
            )
            await db.commit()

    async def delete_job(self, job_id: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            await db.commit()

    async def take_expired_paths(self) -> list[str]:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                "SELECT primary_path FROM jobs WHERE expires_at <= CURRENT_TIMESTAMP OR status = 'completed'"
            )
            paths = [row[0] for row in await cursor.fetchall()]
            await db.execute(
                "DELETE FROM jobs WHERE expires_at <= CURRENT_TIMESTAMP OR status = 'completed'"
            )
            await db.commit()
        return paths
