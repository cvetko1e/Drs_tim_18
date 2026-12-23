"""Neuspešne prijave i odjavljeni tokeni u Redis-u.

Ključevi:
    login:fail:{email}   broj neuspešnih pokušaja, TTL 15 min
    login:block:{email}  blokada posle trećeg neuspeha, TTL 15 min
    jwt:blacklist:{jti}  odjavljen token, TTL do isteka tokena
"""

import time

from ..extensions import get_redis

MAX_ATTEMPTS = 3
BLOCK_SECONDS = 15 * 60

# Lua skripta se u Redis-u izvršava atomski: brojanje, rok i blokada su jedna
# operacija, pa istovremeni pokušaji ne mogu da preskoče blokadu.
_REGISTER_FAILURE = """
if redis.call('EXISTS', KEYS[2]) == 1 then
    return tonumber(ARGV[1])
end
local attempts = redis.call('INCR', KEYS[1])
if attempts == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[2])
end
if attempts >= tonumber(ARGV[1]) then
    redis.call('SET', KEYS[2], '1', 'EX', ARGV[2])
    redis.call('DEL', KEYS[1])
end
return attempts
"""


def _fail_key(email):
    return f"login:fail:{email}"


def _block_key(email):
    return f"login:block:{email}"


def blocked_for(email):
    """Preostalo trajanje blokade u sekundama; 0 ako nalog nije blokiran."""
    return max(get_redis().ttl(_block_key(email)), 0)


def register_failure(email):
    """Beleži neuspeh i vraća preostali broj pokušaja (0 = upravo blokiran)."""
    attempts = get_redis().eval(
        _REGISTER_FAILURE, 2, _fail_key(email), _block_key(email), MAX_ATTEMPTS, BLOCK_SECONDS
    )
    return max(MAX_ATTEMPTS - attempts, 0)


def clear_failures(email):
    get_redis().delete(_fail_key(email))


def blacklist_token(jti, expires_at):
    ttl = max(int(expires_at - time.time()) + 1, 1)
    get_redis().set(f"jwt:blacklist:{jti}", "1", ex=ttl)


def is_blacklisted(jti):
    return get_redis().exists(f"jwt:blacklist:{jti}") == 1
