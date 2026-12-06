from models.item_models import Item, KatalogItem
from models.matching_models import RoomPlayer


def beli_item(pemain: RoomPlayer, nama: str) -> tuple[bool, str]:
    item = KatalogItem.SEMUA.get(nama)
    if item is None:
        return False, "Item tidak ditemukan."
    if nama in pemain.inventaris:
        return False, f"{nama} sudah dimiliki."
    if pemain.koin < item.HARGA:
        return False, f"Koin tidak cukup untuk membeli {nama}."
    pemain.koin -= item.HARGA
    pemain.inventaris[nama] = 0
    return True, f"{nama} berhasil dibeli."


def upgrade_item(pemain: RoomPlayer, nama: str) -> tuple[bool, str]:
    if nama not in KatalogItem.SEMUA or nama not in pemain.inventaris:
        return False, "Item belum dimiliki."
    level = pemain.inventaris[nama]
    if level >= len(Item.BIAYA_UPGRADE):
        return False, f"{nama} sudah mencapai level maksimum."
    harga = Item.BIAYA_UPGRADE[level]
    if pemain.koin < harga:
        return False, f"Koin tidak cukup untuk upgrade {nama}."
    pemain.koin -= harga
    pemain.inventaris[nama] = level + 1
    return True, f"{nama} naik ke level {level + 1}."
