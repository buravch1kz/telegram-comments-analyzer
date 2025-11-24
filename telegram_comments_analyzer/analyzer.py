"""
Telegram Comments Analyzer
Анализирует комментарии под постом на наличие определённых слов
"""

import re
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.messages import GetRepliesRequest
from collections import defaultdict

try:
    from config import API_ID, API_HASH
except ImportError:
    print("❌ Файл config.py не найден!")
    print("Создайте config.py по примеру config.example.py")
    exit(1)

# Слова для поиска (регистронезависимый поиск)
SEARCH_WORDS = {
    'уфа': ['уфа', 'уфе', 'уфу', 'уфой', 'уфы'],
    'екатеринбург': ['екб', 'екатеб', 'екатеринбург', 'екатеринбурге', 'екатеринбурга']
}


def parse_telegram_link(link: str) -> tuple:
    """
    Парсит ссылку на пост Telegram
    """
    public_match = re.match(r'https?://t\.me/([^/]+)/(\d+)', link)
    if public_match:
        channel = public_match.group(1)
        post_id = int(public_match.group(2))
        if channel == 'c':
            private_match = re.match(r'https?://t\.me/c/(\d+)/(\d+)', link)
            if private_match:
                channel_id = int(private_match.group(1))
                post_id = int(private_match.group(2))
                return (-100 * 10**10 - channel_id, post_id)
        return (channel, post_id)
    return None, None


def check_words(text: str, word_groups: dict) -> dict:
    """Проверяет наличие слов из групп в тексте"""
    text_lower = text.lower()
    found = {}
    for group_name, words in word_groups.items():
        for word in words:
            if word in text_lower:
                found[group_name] = True
                break
    return found


async def analyze_comments(link: str):
    """Основная функция анализа комментариев"""
    channel, post_id = parse_telegram_link(link)
    
    if not channel:
        print("❌ Неверный формат ссылки!")
        print("Примеры: https://t.me/channel_name/123")
        return
    
    print(f"\n📊 Анализ комментариев...")
    print(f"   Канал: {channel}")
    print(f"   Пост ID: {post_id}")
    print("-" * 50)
    
    async with TelegramClient('session', API_ID, API_HASH) as client:
        await client.start()
        
        try:
            entity = await client.get_entity(channel)
        except Exception as e:
            print(f"❌ Ошибка получения канала: {e}")
            return
        
        stats = {'total': 0, 'уфа': 0, 'екатеринбург': 0, 'обе_категории': 0}
        examples = defaultdict(list)
        offset_id = 0
        limit = 100
        
        print("\n⏳ Загрузка комментариев...")
        
        while True:
            try:
                replies = await client(GetRepliesRequest(
                    peer=entity, msg_id=post_id, offset_id=offset_id,
                    offset_date=None, add_offset=0, limit=limit,
                    max_id=0, min_id=0, hash=0
                ))
            except Exception as e:
                print(f"❌ Ошибка: {e}")
                break
            
            if not replies.messages:
                break
            
            for message in replies.messages:
                if not message.message:
                    continue
                
                stats['total'] += 1
                text = message.message
                found = check_words(text, SEARCH_WORDS)
                
                if 'уфа' in found:
                    stats['уфа'] += 1
                    if len(examples['уфа']) < 3:
                        examples['уфа'].append(text[:100])
                
                if 'екатеринбург' in found:
                    stats['екатеринбург'] += 1
                    if len(examples['екатеринбург']) < 3:
                        examples['екатеринбург'].append(text[:100])
                
                if 'уфа' in found and 'екатеринбург' in found:
                    stats['обе_категории'] += 1
            
            offset_id = replies.messages[-1].id
            print(f"   Обработано: {stats['total']} комментариев...")
            
            if len(replies.messages) < limit:
                break
        
        # Результаты
        print("\n" + "=" * 50)
        print("📈 РЕЗУЛЬТАТЫ АНАЛИЗА")
        print("=" * 50)
        print(f"\n📝 Всего комментариев: {stats['total']}")
        
        print(f"\n🏙️  УФА: {stats['уфа']}", end="")
        if stats['total'] > 0:
            print(f" ({stats['уфа'] / stats['total'] * 100:.1f}%)")
        else:
            print()
        
        print(f"🏙️  ЕКАТЕРИНБУРГ: {stats['екатеринбург']}", end="")
        if stats['total'] > 0:
            print(f" ({stats['екатеринбург'] / stats['total'] * 100:.1f}%)")
        else:
            print()
        
        print(f"\n🔗 Упоминают ОБА города: {stats['обе_категории']}")
        
        if examples['уфа']:
            print("\n📋 Примеры 'Уфа':")
            for i, ex in enumerate(examples['уфа'], 1):
                print(f"   {i}. {ex}...")
        
        if examples['екатеринбург']:
            print("\n📋 Примеры 'Екатеринбург':")
            for i, ex in enumerate(examples['екатеринбург'], 1):
                print(f"   {i}. {ex}...")


def main():
    print("=" * 50)
    print("🔍 TELEGRAM COMMENTS ANALYZER")
    print("=" * 50)
    
    link = input("\n📎 Вставьте ссылку на пост: ").strip()
    if not link:
        print("❌ Ссылка не указана!")
        return
    
    asyncio.run(analyze_comments(link))


if __name__ == "__main__":
    main()
