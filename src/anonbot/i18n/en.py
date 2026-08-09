"""English strings."""

from __future__ import annotations

EN: dict[str, str] = {
    "start.owner": (
        "\U0001f464 <b>Your anonymous link</b>\n\n"
        "<code>{link}</code>\n\n"
        "Put it in your bio or story — people can message you anonymously. "
        "Messages arrive here and you can reply without revealing anyone."
    ),
    "start.sender": (
        "\U0001f510 You are writing <b>anonymously</b>. Send text or media — "
        "the recipient will not learn who you are.\n\n"
        "Conversation #<code>{code}</code>"
    ),
    "start.self": "This is your own link. Share it with people you expect messages from.",
    "start.unknown_link": "This link is not valid. Ask the author for a fresh one.",
    "start.closed": "The author is not accepting anonymous messages right now.",
    "help": (
        "<b>How it works</b>\n\n"
        "1. /start — get your anonymous link.\n"
        "2. Share it; messages arrive here.\n"
        "3. Reply by <b>replying</b> to a message or with the Reply button.\n\n"
        "Commands:\n"
        "/link — my link\n"
        "/settings — settings\n"
        "/cancel — leave the conversation\n"
        "/delete_me — erase all my data"
    ),
    "link": "\U0001f517 Your link:\n<code>{link}</code>",
    "incoming.header": "\U0001f4e9 Anonymous message · #{code}",
    "incoming.reply_header": "\U0001f4ac Reply · #{code}",
    "delivered": "\u2705 Delivered anonymously.",
    "delivered.reply": "\u2705 Reply sent.",
    "reply.prompt": "Write your reply for conversation #<code>{code}</code>. /cancel to abort.",
    "reply.no_thread": "I cannot tell who this is for. Reply to a message instead.",
    "no_active_thread": (
        "To write anonymously, open someone's link like <code>t.me/{bot}?start=xxxxxx</code>."
    ),
    "cancel.done": "Conversation closed. Your link: /link",
    "cancel.nothing": "Nothing to cancel.",
    "blocked.by_owner": "The recipient blocked this conversation. Message not delivered.",
    "blocked.owner_side": "\U0001f6ab Conversation #{code} is blocked. No more messages.",
    "unblocked.owner_side": "\u2705 Conversation #{code} unblocked.",
    "banned": "Access to this bot is restricted.",
    "recipient_unavailable": "The recipient is unavailable (they may have stopped the bot).",
    "error.generic": "Something went wrong. Please try again later.",
    "error.too_long": "Too long: {limit} characters max.",
    "error.too_short": "Too short.",
    "error.forwarded": "Forwarded messages cannot be sent anonymously — they expose the author.",
    "error.content_type": "This attachment type is not supported. Allowed: {allowed}.",
    "error.media_disabled": "The recipient accepts text only.",
    "error.duplicate": "You already sent this message.",
    "error.rate_limited": "Too fast. Wait {seconds}s.",
    "error.thread_limit": "Too many new conversations today. Try again tomorrow.",
    "settings.title": "\u2699\ufe0f <b>Settings</b>",
    "settings.accepting_on": "Accepting messages: on",
    "settings.accepting_off": "Accepting messages: off",
    "settings.media_on": "Media: allowed",
    "settings.media_off": "Media: text only",
    "settings.language": "Language: {language}",
    "settings.saved": "Saved.",
    "button.reply": "\u2709\ufe0f Reply · #{code}",
    "button.block": "\U0001f6ab Block",
    "button.unblock": "\u267b\ufe0f Unblock",
    "button.report": "\u26a0\ufe0f Report",
    "button.toggle_accepting": "Accepting messages",
    "button.toggle_media": "Media",
    "button.language": "Language",
    "button.close": "Close",
    "report.done": "Report sent to the moderators. Thank you.",
    "report.duplicate": "You already reported this.",
    "delete_me.confirm": (
        "Erase <b>all</b> your data: link, conversations and messages? This cannot be undone."
    ),
    "button.delete_confirm": "\U0001f5d1 Yes, erase",
    "delete_me.done": "All data erased. /start will create a new profile.",
    "admin.stats": (
        "\U0001f4ca Users: {users}\nConversations: {threads}\n"
        "Messages: {messages}\nOpen reports: {reports}"
    ),
    "admin.report_notice": (
        "\u26a0\ufe0f New report in conversation #{code}. Total against this user: {count}."
    ),
    "admin.forbidden": "Admins only.",
    "admin.banned": "User banned.",
    "admin.unbanned": "User unbanned.",
    "admin.usage": "Usage: {usage}",
    "admin.thread_not_found": "Conversation not found.",
}
