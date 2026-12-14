"""Check the Telegram setup without posting anything.

Prints whether the token works, which chat TELEGRAM_CHAT_ID points to,
and whether the bot is an admin there that can post. Never prints the token.
"""
import os
import sys

import requests

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT = os.getenv("TELEGRAM_CHAT_ID")


def call(method, **params):
    r = requests.get(f"https://api.telegram.org/bot{TOKEN}/{method}", params=params, timeout=20)
    try:
        data = r.json()
    except Exception:
        data = {}
    if not data.get("ok"):
        return None, f"HTTP {r.status_code} {data.get('description', '')}".strip()
    return data["result"], None


def main():
    if not TOKEN or not CHAT:
        print("FAIL: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID secret is missing")
        sys.exit(1)

    me, err = call("getMe")
    if err:
        print(f"FAIL token: {err}")
        sys.exit(1)
    print(f"OK token: bot @{me.get('username')}")

    chat, err = call("getChat", chat_id=CHAT)
    if err:
        print(f"FAIL chat: {err}")
        sys.exit(1)
    print(f"OK chat: {chat.get('type')} '{chat.get('title') or chat.get('username')}' (@{chat.get('username', '-')})")

    member, err = call("getChatMember", chat_id=CHAT, user_id=me["id"])
    if err:
        print(f"FAIL membership: {err}")
        sys.exit(1)
    status = member.get("status")
    can_post = member.get("can_post_messages", status in ("administrator", "creator") and chat.get("type") != "channel")
    print(f"Bot status: {status}, can post: {can_post}")
    if chat.get("type") == "channel" and not (status in ("administrator", "creator") and member.get("can_post_messages")):
        print("FAIL: bot must be a channel admin with 'Post messages' allowed")
        sys.exit(1)
    print("ALL GOOD: the bot can post to this chat")


if __name__ == "__main__":
    main()
