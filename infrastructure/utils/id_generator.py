#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : id_generator.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import random
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime


class IdGenerator(ABC):
    """ID generation strategy interface."""

    @abstractmethod
    def __call__(self) -> str:
        """Generate a unique ID."""
        pass

    @property
    @abstractmethod
    def id_type(self):
        """Return the generated ID data type."""
        pass


class SnowflakeIDGenerator(IdGenerator):
    _instance = None
    _lock = threading.Lock()

    # Snowflake parameters: generates 8-10 digit numeric IDs (range: 10,000,000 ~ 9,999,999,999)
    # Uses relative timestamp (since start of day) + sequence + datacenter/worker IDs
    _EPOCH = None  # Daily epoch reset at midnight
    _WORKER_ID_BITS = 2  # Worker ID bits: 2 bits (0-3)
    _DATACENTER_ID_BITS = 2  # Datacenter ID bits: 2 bits (0-3)
    _SEQUENCE_BITS = 8  # Sequence bits: 8 bits (0-255)

    def __new__(cls, worker_id=0, datacenter_id=0):
        """Singleton implementation."""
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    # Validate ID ranges
                    max_worker = (1 << cls._WORKER_ID_BITS) - 1
                    max_dc = (1 << cls._DATACENTER_ID_BITS) - 1
                    if worker_id > max_worker or worker_id < 0:
                        raise ValueError(f"Worker ID必须在0~{max_worker}之间")
                    if datacenter_id > max_dc or datacenter_id < 0:
                        raise ValueError(f"Datacenter ID必须在0~{max_dc}之间")

                    cls._instance = super().__new__(cls)
                    cls._instance.worker_id = worker_id
                    cls._instance.datacenter_id = datacenter_id
                    cls._instance.sequence = 0
                    cls._instance.last_timestamp = -1
                    # Bit shift offsets
                    cls._instance._timestamp_shift = (
                        cls._SEQUENCE_BITS + cls._WORKER_ID_BITS + cls._DATACENTER_ID_BITS
                    )
                    cls._instance._datacenter_shift = cls._SEQUENCE_BITS + cls._WORKER_ID_BITS
                    cls._instance._worker_shift = cls._SEQUENCE_BITS
                    cls._instance._sequence_mask = (1 << cls._SEQUENCE_BITS) - 1
        return cls._instance

    def _get_daily_epoch(self):
        """Get the midnight timestamp for the current day."""
        now = datetime.now()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return int(today.timestamp())

    def _current_time(self):
        """Get the current Unix timestamp in seconds."""
        return int(time.time())

    def _wait_next_second(self, last_timestamp):
        """Wait until the next second."""
        timestamp = self._current_time()
        while timestamp <= last_timestamp:
            time.sleep(0.01)
            timestamp = self._current_time()
        return timestamp

    def __call__(self):
        """Generate a globally unique ID (8-10 digits)."""
        with self._lock:  # Thread-safety lock
            timestamp = self._current_time()
            daily_epoch = self._get_daily_epoch()

            # Clock rollback check
            if timestamp < self.last_timestamp:
                raise ValueError(
                    f"时钟回拨异常，拒绝生成ID。回拨时间：{self.last_timestamp - timestamp}s"
                )

            # Increment sequence within the same second
            if timestamp == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self._sequence_mask
                if self.sequence == 0:  # Sequence exhausted for the current second
                    timestamp = self._wait_next_second(self.last_timestamp)
            else:
                self.sequence = 0

            self.last_timestamp = timestamp

            # Elapsed seconds since midnight (0-86399, requires 17 bits)
            seconds_of_day = timestamp - daily_epoch

            # Assemble ID:
            # seconds_of_day (17 bits) + datacenter_id (2 bits) + worker_id (2 bits) + sequence (8 bits) = 29 bits
            # Max value: 2^29 - 1 = 536,870,911 (9 digits)
            return (
                (seconds_of_day << self._timestamp_shift)
                | (self.datacenter_id << self._datacenter_shift)
                | (self.worker_id << self._worker_shift)
                | self.sequence
            )

    @property
    def id_type(self):
        return int


class FileIDGenerator(IdGenerator):
    def __call__(self):
        """Generate a random timestamped file ID."""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"{timestamp}_{random.randint(100, 999)}"

    @property
    def id_type(self):
        return str


# Usage example
if __name__ == "__main__":
    pass
