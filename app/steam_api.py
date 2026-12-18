import json
from functools import lru_cache
import urllib.parse
import urllib.request

SEARCH_ALIASES = {
    "GTA V": "Grand Theft Auto V",
}

STEAM_COVERS = {
    'The Elder Scrolls V: Skyrim': 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/489830/library_600x900.jpg',
    'The Witcher 3': 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/292030/library_600x900.jpg',
    'Fallout 4': 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/377160/library_600x900.jpg',
    "Baldur's Gate 3": 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/1086940/library_600x900.jpg',
    'Stardew Valley': 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/413150/library_600x900.jpg',
    'GTA V': 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/3240220/library_600x900.jpg',
    'Cyberpunk 2077': 'https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/1091500/library_600x900.jpg',
    'Minecraft': '/static/img/minecraft_cover.svg',
}


def get_game_cover(game_name: str) -> str:
    # вертикальные обложки игр как в Steam
    return STEAM_COVERS.get(game_name, '/static/img/fallback_cover.svg')


@lru_cache(maxsize=32)
def get_steam_game_info(game_name : str) -> dict | None:
    if game_name == "Minecraft":
        return None
    try:
        # пытаемся войти и собрать данные
        search_term = SEARCH_ALIASES.get(game_name, game_name)
        query = urllib.parse.quote(search_term)
        url = f'https://store.steampowered.com/api/storesearch/?term={query}&l=russian&cc=KZ'
        req = urllib.request.urlopen(url, timeout=4)
        data = json.loads(req.read().decode('utf-8'))

        # данные об игре
        items = data.get("items", [])
        if not items: return None
        game = items[0]
        app_id = game.get('id')
        price_info = game.get('price')

        if price_info:
            # форматируем цену
            final_price = price_info["final"] // 100
            currency = price_info["currency"]
            price_str = f"{final_price} {currency}"
        else:
            price_str = "Бесплатно / Нет данных"
        return {
            "name": game.get("name"),
            "app_id": app_id,
            # шапка
            "image": f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{app_id}/header.jpg",
            "price": price_str,
            "metascore": game.get("metascore") or "—",
            "steam_url": f"https://store.steampowered.com/app/{app_id}",
        }
    except Exception:
        return None
