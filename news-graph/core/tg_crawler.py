import os
import json
from telethon import TelegramClient, errors
from telethon.tl.types import MessageMediaWebPage
from datetime import timezone
import asyncio

API_ID = int(os.environ.get("TG_API_ID", ""))
API_HASH = os.environ.get("TG_API_HASH", "")
SESSION = os.environ.get("TG_SESSION", "")
CHANNELS_FILE = "channels.txt"
OUT_FILE = "data/messages.json"
LIMIT_PER_CHANNEL = 500

if not os.path.exists("data"):
    os.makedirs("data", exist_ok=True)


async def fetch():
    client = TelegramClient(SESSION, API_ID, API_HASH)

    async def auth_handler():
        print("\nTwo-factor authentication")
        password = input("your password: ")
        return password

    try:
        await client.start(
            phone=lambda: input("phone: "),
            code_callback=lambda: input("code: "),
            password=auth_handler
        )

        if await client.is_user_authorized():
            print("Successfully authorized!")
        else:
            print("Authorization failed!")
            return

        messages = []

        if not os.path.exists(CHANNELS_FILE):
            print(f"Error: {CHANNELS_FILE} not found!")
            return

        with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
            channels = [l.strip() for l in f if l.strip()]

        if not channels:
            print(f"No channels found in {CHANNELS_FILE}")
            return

        print(f"Found {len(channels)} channels to process")

        for ch in channels:
            print(f"=> Processing: {ch}")
            try:
                entity = await client.get_entity(ch)
            except ValueError:
                try:
                    entity = await client.get_entity(f"@{ch}")
                except Exception as e:
                    print(f"  Failed to get entity {ch}: {e}")
                    continue
            except Exception as e:
                print(f"  Failed to get entity {ch}: {e}")
                continue

            count = 0
            try:
                async for msg in client.iter_messages(entity, limit=LIMIT_PER_CHANNEL):
                    if not msg.message and not (msg.media or getattr(msg, "web_preview", None)):
                        continue

                    text = msg.message or ""
                    urls = []

                    # Web preview
                    if msg.web_preview and getattr(msg.web_preview, 'url', None):
                        urls.append(msg.web_preview.url)
                    # Media webpage
                    if isinstance(msg.media, MessageMediaWebPage) and msg.media.webpage and getattr(msg.media.webpage,
                                                                                                    'url', None):
                        urls.append(msg.media.webpage.url)

                    # Entities with URLs
                    for ent in getattr(msg, 'entities', []) or []:
                        if hasattr(ent, 'url'):
                            urls.append(ent.url)

                    meta = {
                        "id": str(msg.id),
                        "channel": str(entity.username or entity.title or ch),
                        "channel_id": str(entity.id),
                        "date": msg.date.astimezone(timezone.utc).isoformat(),
                        "text": text,
                        "urls": list(set(urls))
                    }
                    messages.append(meta)
                    count += 1

                print(f"  Successfully processed {count} messages from {ch}")

            except Exception as e:
                print(f"  Error processing messages from {ch}: {e}")
                continue

        # Сохраняем результаты
        with open(OUT_FILE, "w", encoding="utf-8") as f:
            json.dump(messages, f, ensure_ascii=False, indent=2)
        print(f"\nSuccessfully saved {len(messages)} messages to {OUT_FILE}")

    except errors.SessionPasswordNeededError:
        print("\nTwo-factor authentication is required!")
        password = input("Please enter your password: ")
        try:
            await client.sign_in(password=password)
            print("Successfully authorized with password!")
            # После успешной авторизации продолжаем выполнение
            await fetch_messages(client)
        except Exception as e:
            print(f"Password authentication failed: {e}")

    except Exception as e:
        print(f"Critical error: {e}")
    finally:
        await client.disconnect()


async def fetch_messages(client):
    """Функция для получения
     сообщений после  авторизации"""
    messages = []
    with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
        channels = [l.strip() for l in f if l.strip()]

    for ch in channels:
        print(f"=> Processing: {ch}")
        try:
            entity = await client.get_entity(ch)
        except Exception as e:
            print(f"  Failed to get entity {ch}: {e}")
            continue

        count = 0
        async for msg in client.iter_messages(entity, limit=LIMIT_PER_CHANNEL):
            if not msg.message and not (msg.media or getattr(msg, "web_preview", None)):
                continue

            text = msg.message or ""
            urls = []

            if msg.web_preview and getattr(msg.web_preview, 'url', None):
                urls.append(msg.web_preview.url)
            if isinstance(msg.media, MessageMediaWebPage) and msg.media.webpage and getattr(msg.media.webpage, 'url',
                                                                                            None):
                urls.append(msg.media.webpage.url)

            for ent in getattr(msg, 'entities', []) or []:
                if hasattr(ent, 'url'):
                    urls.append(ent.url)

            meta = {
                "id": str(msg.id),
                "channel": str(entity.username or entity.title or ch),
                "channel_id": str(entity.id),
                "date": msg.date.astimezone(timezone.utc).isoformat(),
                "text": text,
                "urls": list(set(urls))
            }
            messages.append(meta)
            count += 1

        print(f"  Got {count} messages from {ch}")

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f" saved {len(messages)} messages to {OUT_FILE}")


if __name__ == "__main__":
    asyncio.run(fetch())
