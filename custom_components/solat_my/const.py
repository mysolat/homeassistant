"""Constants for Waktu Solat Malaysia integration."""
from zoneinfo import ZoneInfo

# JAKIM publishes every time in Malaysian time, whatever zone Home Assistant uses.
MALAYSIA_TZ = ZoneInfo("Asia/Kuala_Lumpur")

DOMAIN = "solat_my"

API_BASE_URL = "https://solat.my/api"
API_MONTHLY_ENDPOINT = "/monthly/{zone}/{month}?year={year}"
API_YEARLY_ENDPOINT = "/yearly/{zone}/{year}"
API_DETECT_ENDPOINT = "/detect"

CONF_NAME = "name"
CONF_ZONE = "zone"
# Set while the saved code is still in the meaning it had before 2027.
CONF_ZONE_UNCONFIRMED = "zone_unconfirmed"

DEFAULT_NAME = "Waktu Solat"
DEFAULT_ZONE = "SGR01"

SKRIN_SOLAT_BACKGROUND_OPTIONS = [
    "forest",
    "midnight",
    "slate",
    "burgundy",
    "indigo",
]
DEFAULT_SKRIN_SOLAT_BACKGROUND = "midnight"
SKRIN_SOLAT_BACKGROUND_VISIBILITY_OPTIONS = ["on", "off"]
DEFAULT_SKRIN_SOLAT_BACKGROUND_VISIBILITY = "on"
DEFAULT_SKRIN_SOLAT_BACKGROUND_OPACITY = 76
SKRIN_SOLAT_TIME_FORMAT_OPTIONS = ["24h", "12h"]
DEFAULT_SKRIN_SOLAT_TIME_FORMAT = "24h"

# Prayer time keys from API
PRAYER_IMSAK = "imsak"
PRAYER_FAJR = "fajr"
PRAYER_SYURUK = "syuruk"
PRAYER_DHUHA = "dhuha"
PRAYER_DHUHR = "dhuhr"
PRAYER_ASR = "asr"
PRAYER_MAGHRIB = "maghrib"
PRAYER_ISHA = "isha"

PRAYER_TIMES = [
    PRAYER_IMSAK,
    PRAYER_FAJR,
    PRAYER_SYURUK,
    PRAYER_DHUHA,
    PRAYER_DHUHR,
    PRAYER_ASR,
    PRAYER_MAGHRIB,
    PRAYER_ISHA,
]

PRAYER_NAMES_MS = {
    PRAYER_IMSAK: "Imsak",
    PRAYER_FAJR: "Subuh",
    PRAYER_SYURUK: "Syuruk",
    PRAYER_DHUHA: "Dhuha",
    PRAYER_DHUHR: "Zohor",
    PRAYER_ASR: "Asar",
    PRAYER_MAGHRIB: "Maghrib",
    PRAYER_ISHA: "Isyak",
}

PRAYER_ICONS = {
    PRAYER_IMSAK: "mdi:weather-night",
    PRAYER_FAJR: "mdi:weather-night-partly-cloudy",
    PRAYER_SYURUK: "mdi:weather-sunset-up",
    PRAYER_DHUHA: "mdi:weather-sunny-alert",
    PRAYER_DHUHR: "mdi:weather-sunny",
    PRAYER_ASR: "mdi:weather-partly-cloudy",
    PRAYER_MAGHRIB: "mdi:weather-sunset-down",
    PRAYER_ISHA: "mdi:weather-night",
}

# JAKIM's 69 zones since 1 January 2027
ZONES = {
    "JHR01": "Johor - Pulau Aur, Pemanggil",
    "JHR02": "Johor - Kota Tinggi, Mersing, Johor Bahru",
    "JHR03": "Johor - Kluang, Pontian",
    "JHR04": "Johor - Batu Pahat, Muar, Segamat, Gemas",
    "KDH01": "Kedah - Kota Setar, Kubang Pasu, Pokok Sena",
    "KDH02": "Kedah - Pendang, Kuala Muda, Yan",
    "KDH03": "Kedah - Padang Terap, Sik",
    "KDH04": "Kedah - Baling",
    "KDH05": "Kedah - Kulim, Bandar Baharu",
    "KDH06": "Kedah - Langkawi",
    "KDH07": "Kedah - Gunung Jerai",
    "KTN01": "Kelantan - Kota Bharu, Bachok, Pasir Puteh, Tumpat, Pasir Mas, Tanah Merah, Machang, Kuala Krai, Mukim Chiku",
    "KTN02": "Kelantan - Jeli, Gua Musang, Mukim Galas, Bertam",
    "MLK01": "Melaka - Bandar Melaka, Alor Gajah, Jasin, Masjid Tanah, Merlimau, Nyalas",
    "NGS01": "Negeri Sembilan - Jempol, Tampin",
    "NGS02": "Negeri Sembilan - Kuala Pilah, Jelebu, Rembau",
    "NGS03": "Negeri Sembilan - Port Dickson, Seremban",
    "PHG01": "Pahang - Pulau Tioman",
    "PHG02": "Pahang - Kuantan, Pekan, Muadzam Shah",
    "PHG03": "Pahang - Maran, Chenor, Temerloh, Bera, Jerantut, Jengka",
    "PHG04": "Pahang - Bentong, Raub, Kuala Lipis",
    "PHG05": "Pahang - Genting Sempah, Janda Baik, Bukit Tinggi",
    "PHG06": "Pahang - Bukit Fraser, Genting Highlands, Cameron Highlands",
    "PHG07": "Pahang - Rompin",
    "PLS01": "Perlis - Kangar, Padang Besar, Arau",
    "PNG01": "Pulau Pinang - Seluruh Negeri",
    "PRK01": "Perak - Tapah, Slim River, Tanjung Malim",
    "PRK02": "Perak - Ipoh, Batu Gajah, Kampar, Sungai Siput, Kuala Kangsar",
    "PRK03": "Perak - Pengkalan Hulu, Grik, Lenggong",
    "PRK04": "Perak - Temengor, Belum",
    "PRK05": "Perak - Teluk Intan, Bagan Datuk, Kampung Gajah, Seri Iskandar, Beruas, Parit, Lumut, Sitiawan, Pulau Pangkor",
    "PRK06": "Perak - Selama, Taiping, Bagan Serai, Parit Buntar",
    "PRK07": "Perak - Bukit Larut",
    "SBH01": "Sabah - Sandakan Timur, Bukit Garam, Semawang, Temanggong, Sukau",
    "SBH02": "Sabah - Pinangah, Terusan, Beluran, Kuamut, Telupid, Sandakan Barat",
    "SBH03": "Sabah - Tambisan, Lahad Datu, Kunak, Silabukan, Tungku, Sahabat, Semporna, Tawau Timur",
    "SBH04": "Sabah - Bandar Tawau, Balong, Merotai, Kalabakan, Tawau Barat",
    "SBH05": "Sabah - Kudat, Kota Marudu, Pitas, Pulau Banggi",
    "SBH06": "Sabah - Gunung Kinabalu",
    "SBH07": "Sabah - Papar, Ranau, Kota Belud, Tuaran, Penampang, Kota Kinabalu, Putatan, Pantai Barat",
    "SBH08": "Sabah - Pensiangan, Keningau, Tambunan, Nabawan",
    "SBH09": "Sabah - Sipitang, Membakut, Beaufort, Kuala Penyu, Weston, Tenom, Long Pasia",
    "SGR01": "Selangor - Hulu Selangor",
    "SGR02": "Selangor - Gombak, Rawang",
    "SGR03": "Selangor - Petaling, Shah Alam",
    "SGR04": "Selangor - Hulu Langat",
    "SGR05": "Selangor - Sepang",
    "SGR06": "Selangor - Sabak Bernam",
    "SGR07": "Selangor - Kuala Selangor",
    "SGR08": "Selangor - Klang",
    "SGR09": "Selangor - Kuala Langat",
    "SWK01": "Sarawak - Bario, Bakelalan",
    "SWK02": "Sarawak - Merapok",
    "SWK03": "Sarawak - Limbang, Sundar, Trusan, Lawas",
    "SWK04": "Sarawak - Belaga",
    "SWK05": "Sarawak - Niah, Sibuti, Miri, Bekenu, Marudi",
    "SWK06": "Sarawak - Sebauh, Bintulu, Tatau",
    "SWK07": "Sarawak - Song, Kapit",
    "SWK08": "Sarawak - Balingian, Igan, Kanowit, Sibu, Dalat, Oya",
    "SWK09": "Sarawak - Belawai, Matu, Daro, Sarikei, Julau, Bintangor, Rajang",
    "SWK10": "Sarawak - Kabong, Lingga, Sri Aman, Engkelili, Betong, Spaoh, Pusa, Saratok, Roban, Debak",
    "SWK11": "Sarawak - Samarahan, Simunjan, Serian, Sebuyau, Meludam",
    "SWK12": "Sarawak - Kuching, Bau, Lundu, Sematan",
    "TRG01": "Terengganu - Kuala Terengganu, Marang, Kuala Nerus",
    "TRG02": "Terengganu - Besut, Setiu",
    "TRG03": "Terengganu - Hulu Terengganu",
    "TRG04": "Terengganu - Kemaman, Dungun",
    "WLY01": "W.P. Kuala Lumpur & Putrajaya",
    "WLY02": "W.P. Labuan",
}

# JAKIM renumbered Selangor and Sarawak on 1 January 2027 and gave the old codes
# to other districts. Each old code lists the zones its towns are in now. It
# includes the towns that this integration's own labels put under the code, even
# where JAKIM did not. Only versions before 1.0.17 saved a code in the old
# meaning, so nothing but the one-time entry migration can use this.
RENUMBERED_ZONES = {
    "SGR01": {"SGR01", "SGR02", "SGR03", "SGR04", "SGR05"},
    "SGR02": {"SGR01", "SGR06", "SGR07"},
    "SGR03": {"SGR03", "SGR08", "SGR09"},
    "SWK01": {"SWK03"},
    "SWK02": {"SWK05"},
    "SWK03": {"SWK04", "SWK05", "SWK06", "SWK07", "SWK08", "SWK09"},
    "SWK04": {"SWK07", "SWK08"},
    "SWK05": {"SWK09"},
    "SWK06": {"SWK10"},
    "SWK07": {"SWK11"},
    "SWK08": {"SWK12"},
    "SWK09": {"SWK02", "SWK04", "SWK07", "SWK09"},
}
