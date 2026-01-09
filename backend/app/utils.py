import time
from redis import Redis
from datetime import datetime, timezone, timedelta


class MockRedis:
    def __init__(self):
        self.store = {}
        self.lists = {}
        self.hashes = {}

    def setex(self, name, time, value):
        self.store[name] = value

    def get(self, name):
        val = self.store.get(name)
        if isinstance(val, str):
            return val.encode("utf-8")
        return val

    def delete(self, name):
        if name in self.store:
            del self.store[name]
        if name in self.lists:
            del self.lists[name]
        if name in self.hashes:
            del self.hashes[name]

    def expire(self, name, time):
        return True

    def hset(self, name, key, value):
        if name not in self.hashes:
            self.hashes[name] = {}
        self.hashes[name][key] = value

    def hmset(self, name, mapping):
        if name not in self.hashes:
            self.hashes[name] = {}
        for k, v in mapping.items():
            self.hashes[name][k] = v

    def hgetall(self, name):
        result = {}
        data = self.hashes.get(name, {})
        for k, v in data.items():
            kb = k.encode("utf-8") if isinstance(k, str) else k
            vb = v.encode("utf-8") if isinstance(v, str) else v
            result[kb] = vb
        return result

    def rpush(self, name, value):
        if name not in self.lists:
            self.lists[name] = []
        self.lists[name].append(value)

    def blpop(self, name, timeout=0):
        waited = 0
        step = 1
        while True:
            lst = self.lists.get(name, [])
            if lst:
                v = lst.pop(0)
                vb = str(v).encode("utf-8") if not isinstance(v, bytes) else v
                return (name.encode("utf-8"), vb)
            if timeout and waited >= timeout:
                return None
            time.sleep(step)
            waited += step


class RedisWrapper:
    def __init__(self):
        self.client = None

    def init_app(self, app):
        try:
            self.client = Redis.from_url(
                app.config["REDIS_URL"], socket_timeout=1, socket_connect_timeout=1
            )
            self.client.ping()
            print(f"Redis connected successfully: {app.config['REDIS_URL']}")
        except Exception as e:
            print(f"Warning: Redis not available ({e}), using in-memory mock.")
            self.client = MockRedis()

    def __getattr__(self, name):
        return getattr(self.client, name)


class TimeUtil:
    TZ_SH = timezone(timedelta(hours=8))
    FMT = "%Y-%m-%d %H:%M:%S"

    @classmethod
    def to_shanghai(cls, dt):
        if dt is None:
            return None
        if isinstance(dt, (int, float)):
            return datetime.fromtimestamp(dt, tz=cls.TZ_SH)
        if isinstance(dt, str):
            try:
                dt = datetime.fromisoformat(dt)
            except ValueError:
                return None
        if dt.tzinfo is None:
            return dt.replace(tzinfo=cls.TZ_SH)
        return dt.astimezone(cls.TZ_SH)

    @classmethod
    def format(cls, dt):
        d = cls.to_shanghai(dt)
        return d.strftime(cls.FMT) if d else None

    @classmethod
    def now_str(cls):
        return cls.now().strftime(cls.FMT)

    @classmethod
    def now(cls):
        return datetime.now(cls.TZ_SH)
