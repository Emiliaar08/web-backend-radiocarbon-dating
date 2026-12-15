import re
import secrets

from fastapi import HTTPException, Request, Response
from redis.exceptions import LockError
from sqlalchemy import Integer, all_, bindparam, func, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from models.remains import Remains

FEED_SIZE = 100
FEED_TTL = 24 * 60 * 60
FEED_COOKIE = "radiocarbon_feed"


def feed_key(request: Request, response: Response) -> str:
    token = request.cookies.get(FEED_COOKIE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        token = secrets.token_urlsafe(32)
        response.set_cookie(
            FEED_COOKIE, token, max_age=FEED_TTL, httponly=True,
            secure=settings.SESSION_COOKIE_SECURE, samesite="lax", path="/",
        )
    response.headers["Cache-Control"] = "no-store"
    return f"radiocarbon:feed:{token}"


async def random_published_ids(db: AsyncSession, excluded: list[int], limit: int) -> list[int]:
    statement = select(Remains.id).where(Remains.status == "published")
    if excluded:
        ids = bindparam("excluded", excluded, type_=ARRAY(Integer))
        statement = statement.where(Remains.id != all_(ids))
    return list(await db.scalars(statement.order_by(func.random()).limit(limit)))


async def feed_batch(
    request: Request, db: AsyncSession, key: str, previous: list[int] | None = None,
) -> list[int]:
    redis = request.app.state.redis
    current = [int(value) for value in await redis.zrange(key, 0, -1)]
    if current and current != previous:
        return current

    try:
        async with redis.lock(f"{key}:lock", timeout=15, blocking_timeout=5):
            current = [int(value) for value in await redis.zrange(key, 0, -1)]
            if current and current != previous:
                return current

            history_key = f"{key}:seen"
            seen = [int(value) for value in await redis.smembers(history_key)]
            ids = await random_published_ids(db, seen, FEED_SIZE)
            cycle_complete = bool(seen) and len(ids) < FEED_SIZE
            if cycle_complete:
                # A new cycle starts after all published cards have been used.
                # Prefer cards from older batches to avoid immediate repetitions.
                ids.extend(await random_published_ids(db, ids + current, FEED_SIZE - len(ids)))
                if len(ids) < FEED_SIZE:
                    ids.extend(await random_published_ids(db, ids, FEED_SIZE - len(ids)))
            if not ids:
                return []

            async with redis.pipeline(transaction=True) as pipe:
                pipe.delete(key)
                if cycle_complete:
                    pipe.delete(history_key)
                pipe.zadd(key, {str(remain_id): position for position, remain_id in enumerate(ids, 1)})
                pipe.sadd(history_key, *ids)
                pipe.expire(key, FEED_TTL)
                pipe.expire(history_key, FEED_TTL)
                await pipe.execute()
            return ids
    except LockError as error:
        raise HTTPException(503, "Лента обновляется. Повторите запрос.") from error
