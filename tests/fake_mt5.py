"""Stands in for the MetaTrader5 module. Any call not defined here fails the test."""

from types import SimpleNamespace as NS

import numpy as np

EPOCH = 1_700_000_000  # server clock, as MT5 reports it
BAR_DTYPE = np.dtype([("time", "i8"), ("open", "f8"), ("high", "f8"), ("low", "f8"), ("close", "f8"),
                      ("tick_volume", "u8"), ("spread", "i4"), ("real_volume", "u8")])
TICK_DTYPE = np.dtype([("time", "i8"), ("bid", "f8"), ("ask", "f8"), ("last", "f8"), ("volume", "u8"),
                       ("time_msc", "i8"), ("flags", "u4"), ("volume_real", "f8")])


DEFAULT_TICK = object()


def make_tick(bid=2000.0, ask=2000.3, time=EPOCH, time_msc=None):
    return NS(bid=bid, ask=ask, time=time, time_msc=time_msc or time * 1000,
              last=0.0, volume=0, flags=6)


def make_bars(times, price=2000.0):
    return np.array([(t, price, price + 1, price - 1, price + 0.5, 10, 30, 0) for t in times], dtype=BAR_DTYPE)


def make_ticks(msc_times, bid=2000.0, ask=2000.3):
    return np.array([(t // 1000, bid, ask, 0.0, 0, t, 6, 0.0) for t in msc_times], dtype=TICK_DTYPE)


class FakeMt5:
    TIMEFRAME_M1 = 1
    TIMEFRAME_H1 = 16385
    COPY_TICKS_ALL = -1

    def __init__(self, init_ok=True, login=111222, server="Demo-1", symbols=("XAUUSD",),
                 tick=DEFAULT_TICK, connected=True):
        self.init_ok, self.login, self.server = init_ok, login, server
        self.symbols, self.connected = symbols, connected
        self.tick = make_tick() if tick is DEFAULT_TICK else tick  # None means no tick at all
        self.bars = make_bars([EPOCH - 60 * i for i in range(5, 0, -1)])
        self.ticks = make_ticks([(EPOCH - 100 + i) * 1000 for i in range(5)])
        self.closed = False
        self.rates_args = self.ticks_args = None

    def initialize(self, path=None):
        self.init_path = path
        return self.init_ok

    def last_error(self):
        return (-10003, "IPC initialize failed")

    def shutdown(self):
        self.closed = True

    def terminal_info(self):
        return NS(name="MT5", company="Broker", connected=self.connected, trade_allowed=False)

    def account_info(self):
        return NS(login=self.login, server=self.server, currency="USD", leverage=100,
                  trade_allowed=True, trade_mode=0)

    def symbol_info(self, name):
        return NS(name=name, visible=True, digits=2, point=0.01) if name in self.symbols else None

    def symbols_get(self, group):
        return tuple(NS(name=s) for s in self.symbols)

    def symbol_info_tick(self, name):
        if isinstance(self.tick, list):  # a list is played in order, the last item repeats
            return self.tick.pop(0) if len(self.tick) > 1 else self.tick[0]
        return self.tick

    def copy_rates_from_pos(self, symbol, timeframe, start_pos, count):
        self.rates_args = (symbol, timeframe, start_pos, count)
        return self.bars

    def copy_rates_range(self, symbol, timeframe, start, end):
        self.range_args = (symbol, timeframe, start, end)
        return self.bars

    def copy_ticks_range(self, symbol, start, end, flags):
        self.ticks_args = (symbol, start, end, flags)
        return self.ticks
