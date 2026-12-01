import os
from collections.abc import Callable
from contextlib import ExitStack
from typing import Literal

from pydantic import TypeAdapter, ValidationError
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

from .schemas import LocationStock


StockSource = Literal["redis", "postgresql"]
STOCK_LIST = TypeAdapter(list[LocationStock])


class AvailabilityCache:
    def __init__(self, client: Redis, ttl_seconds: int):
        self.client = client
        self.ttl_seconds = ttl_seconds

    def get_or_load(
        self, book_id: int, load: Callable[[], list[LocationStock]]
    ) -> tuple[list[LocationStock], StockSource]:
        key = f"bookflow:availability:v1:{book_id}"
        try:
            cached = self.client.get(key)
        except RedisError:
            return load(), "postgresql"

        if cached is not None:
            try:
                return STOCK_LIST.validate_json(cached, strict=True), "redis"
            except ValidationError:
                # A malformed value is replaced on the next successful read.
                pass

        stock = load()
        try:
            self.client.set(key, STOCK_LIST.dump_json(stock), ex=self.ttl_seconds)
        except RedisError:
            pass
        return stock, "postgresql"


def open_availability_cache(stack: ExitStack) -> AvailabilityCache | None:
    url = os.getenv("REDIS_URL")
    if not url:
        return None
    try:
        ttl_seconds = int(os.getenv("AVAILABILITY_CACHE_TTL_SECONDS", "5"))
        if ttl_seconds <= 0:
            raise ValueError
    except ValueError as exc:
        raise ValueError("AVAILABILITY_CACHE_TTL_SECONDS must be a positive integer") from exc

    client = Redis.from_url(
        url,
        socket_connect_timeout=0.2,
        socket_timeout=0.2,
        retry=Retry(NoBackoff(), 0),
    )
    stack.enter_context(client)
    return AvailabilityCache(client, ttl_seconds)
