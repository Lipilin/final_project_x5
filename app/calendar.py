import asyncio
from collections import defaultdict
from collections.abc import AsyncIterator
from datetime import date
from random import uniform
from typing import NamedTuple

import httpx
from pydantic import HttpUrl

from app.settings import CalendarSettings


class CalendarDay(NamedTuple):
    is_working_day: bool
    stale: bool = False


class CalendarClient:
    def __init__(self, client: httpx.AsyncClient, settings: CalendarSettings) -> None:
        self.client = client
        self.stub = settings.stub_url
        self.primary = settings.base_url or self.stub
        self.days: dict[date, CalendarDay] = {}
        self.locks: defaultdict[date, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def get_day(self, day: date) -> CalendarDay:
        async with self.locks[day]:
            if day in self.days:
                return self.days[day]
            working = await self._request(self.primary, day)
            if working is not None:
                self.days[day] = CalendarDay(working)
                return self.days[day]
            if self.primary != self.stub:
                working = await self._request(self.stub, day)
            return CalendarDay(working if working is not None else day.weekday() < 5, stale=True)

    async def _request(self, base: HttpUrl, day: date) -> bool | None:
        url = f"{str(base).rstrip('/')}/{day:%Y%m%d}"
        for delay in (0, 0.1, 0.2):
            if delay:
                await asyncio.sleep(delay + uniform(0, 0.05))
            try:
                response = await self.client.get(url)
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                continue
            if response.is_success:
                return {"0": True, "1": False}.get(response.text.strip())
            if not response.is_server_error:
                break
        return None


async def get_calendar() -> AsyncIterator[CalendarClient]:
    async with httpx.AsyncClient(timeout=httpx.Timeout(1.0, connect=0.5)) as client:
        yield CalendarClient(client, CalendarSettings())
