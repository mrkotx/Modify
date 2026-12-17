import json
from functools import lru_cache
import urllib.parse
import urllib.request

SEARCH_ALIASES = {
    "GTA V": "Grand Theft Auto V",
}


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

