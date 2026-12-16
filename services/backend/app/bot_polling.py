"""Normalize incoming Telegram batches before aiogram schedules the handlers."""
from asyncio import sleep
from collections import OrderedDict
from time import monotonic

from aiogram.exceptions import TelegramRetryAfter
from aiogram.methods import GetUpdates


class PollingUpdates:
    """One bounded replay window per polling session. Store IDs only, never message bodies."""

    MAX_RECENT = 4096
    IDLE_RESET = 24 * 60 * 60  # Telegram retains pending updates for at most a day.

    def __init__(self):
        self._recent: OrderedDict[int, None] = OrderedDict()
        self._offset: int | None = None
        self._last_update = monotonic()

    async def __call__(self, make_request, bot, method):
        if not isinstance(method, GetUpdates):
            return await make_request(bot, method)

        # After a long idle period Telegram can restart numbering at a lower ID.
        if self._offset is not None and monotonic() - self._last_update >= self.IDLE_RESET:
            self._recent.clear()
            self._offset = method.offset = None
        elif self._offset is not None:
            # A late, previously unseen ID must not rewind the next confirmation.
            method.offset = max(self._offset, method.offset or 0)

        try:
            batch = await make_request(bot, method)
        except TelegramRetryAfter as exc:
            # Respect the server's minimum delay before aiogram retries with its own backoff.
            await sleep(exc.retry_after)
            raise

        # Check the whole response before eviction. A late ID must not evict a
        # duplicate that appears further down in this same response.
        fresh = {}
        for update in batch:
            if update.update_id not in self._recent:
                fresh.setdefault(update.update_id, update)
        ids = sorted(fresh)
        if ids:
            self._recent.update(dict.fromkeys(ids))
            while len(self._recent) > self.MAX_RECENT:
                self._recent.popitem(last=False)
            self._offset = max(method.offset or 0, ids[-1] + 1)
            self._last_update = monotonic()
        return [fresh[key] for key in ids]
