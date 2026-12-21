"""obre_bloc(f, "Calcul") retorna el botó d'un joc de la portada. Avui tots els jocs hi són en una pantalla (el Toni, 21 des
2026); si algun dia es tornen a agrupar per portes (data-fa='porta' amb data-blocs), obre abans la porta. f: Frame o FrameLocator."""


def obre_bloc(f, bloc):
    b = f.locator(f"button[data-fa='bloc'][data-arg='{bloc}']")
    if b.count() == 0:
        f.locator(f"button[data-fa='porta'][data-blocs~='{bloc}']").click()
        b.first.wait_for(timeout=10000)
    return b.first
