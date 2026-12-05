"""Zona atletului: coordonate de orașe, distanța haversine și potrivirea fuzzy a numelui de oraș.

„În zona ta” înseamnă la cel mult RADIUS_KM de orașul atletului, nu „același nume de oraș”.
Astfel, cineva din Voluntari găsește antrenori din București (11 km), dar cineva din Ploiești nu (56 km).
"""
import re
import math

from textutil import damerau, norm, typo_budget

RADIUS_KM = 35

# (lat, lon). Primele 6 au specialiști în datele demo; restul sunt orașe recunoscute de asistent.
CITY_COORDS = {
    "București": (44.4268, 26.1025), "Cluj-Napoca": (46.7712, 23.6236), "Iași": (47.1585, 27.6014),
    "Timișoara": (45.7489, 21.2087), "Brașov": (45.6427, 25.5887), "Constanța": (44.1598, 28.6348),
    "Voluntari": (44.4906, 26.1756), "Otopeni": (44.5500, 26.0700), "Bragadiru": (44.3711, 25.9750),
    "Popești-Leordeni": (44.3800, 26.1700), "Chiajna": (44.4600, 25.9700), "Florești": (46.7475, 23.4910),
    "Apahida": (46.8100, 23.7400), "Săcele": (45.6200, 25.6900), "Ghimbav": (45.6631, 25.5059),
    "Râșnov": (45.5928, 25.4600), "Năvodari": (44.3211, 28.6133), "Mamaia": (44.2500, 28.6200),
    "Eforie": (44.0600, 28.6300), "Dumbrăvița": (45.7972, 21.2431), "Giroc": (45.6944, 21.2353),
    "Miroslava": (47.1500, 27.5200), "Valea Lupului": (47.1800, 27.5000),
    "Ploiești": (44.9419, 26.0225), "Oradea": (47.0722, 21.9211), "Sibiu": (45.7983, 24.1256),
    "Craiova": (44.3302, 23.7949), "Galați": (45.4353, 28.0080), "Arad": (46.1866, 21.3123),
    "Pitești": (44.8565, 24.8692), "Bacău": (46.5670, 26.9146), "Baia Mare": (47.6567, 23.5850),
    "Suceava": (47.6514, 26.2556), "Târgu Mureș": (46.5386, 24.5578), "Buzău": (45.1500, 26.8333),
    "Brăila": (45.2692, 27.9575), "Satu Mare": (47.7928, 22.8857), "Botoșani": (47.7486, 26.6694),
    "Alba Iulia": (46.0667, 23.5833), "Deva": (45.8833, 22.9000), "Focșani": (45.6967, 27.1858),
}
_NORM = {norm(c).replace("-", " "): c for c in CITY_COORDS}
_ALIASES = {"bucuresti": "București", "buc": "București", "cluj": "Cluj-Napoca", "timisoara": "Timișoara",
            "tm": "Timișoara", "iasi": "Iași", "brasov": "Brașov", "constanta": "Constanța", "cta": "Constanța"}


def haversine(a: tuple, b: tuple) -> float:
    """Distanța pe suprafața Pământului, în km, între două puncte (lat, lon)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def find_city(text: str):
    """Caută un oraș cunoscut în text, tolerând greșeli de scriere („Timisora” → Timișoara)."""
    n = " " + re.sub(r"[^a-z0-9]+", " ", norm(text)) + " "      # fără punctuație: „în Cluj, seara”
    for key in sorted(_NORM, key=len, reverse=True):          # potrivire exactă, cel mai lung nume întâi
        if f" {key} " in n:
            return _NORM[key]
    words = n.split()
    for w in words:
        if w in _ALIASES:
            return _ALIASES[w]
    for size in (2, 1):                                       # potrivire fuzzy pe ferestre de 1–2 cuvinte
        for i in range(len(words) - size + 1):
            chunk = " ".join(words[i:i + size])
            for key, city in _NORM.items():
                if key.count(" ") + 1 == size and damerau(chunk, key, typo_budget(key)) <= typo_budget(key):
                    return city
    return None


def nearby(city: str, km: float = RADIUS_KM) -> dict:
    """Orașele aflate la cel mult `km` de `city`, cu distanța lor: {"București": 0.0, …}."""
    if city not in CITY_COORDS:
        return {}
    here = CITY_COORDS[city]
    out = {c: haversine(here, p) for c, p in CITY_COORDS.items()}
    return {c: d for c, d in out.items() if d <= km}
