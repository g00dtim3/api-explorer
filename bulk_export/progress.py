"""
bulk_export/progress.py
──────────────────────────────────────────────────────────────
Suivi de la fabrication des fichiers finaux dans le journal de l'export (onglet Monitor, rafraîchi toutes les
5 secondes) : chaque étape avec sa durée réelle, l'envoi de chaque fichier avec sa taille, et l'avancement des
longues lectures toutes les 100 000 mentions. Les durées mesurées servent aussi à estimer les prochains exports.

Sans fonction d'écriture (``emit=None``), rien n'est écrit : les fonctions de fabrication restent utilisables seules.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Callable, Iterator

PROGRESS_EVERY = 100_000


def _duration(seconds: float) -> str:
    seconds = int(round(seconds))
    minutes, s = divmod(seconds, 60)
    hours, m = divmod(minutes, 60)
    if hours:
        return f"{hours} h {m:02d} min"
    if minutes:
        return f"{minutes} min {s:02d} s"
    return f"{s} s"


def _size(n: int) -> str:
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f} Go".replace(".", ",")
    if n >= 1_000_000:
        return f"{n / 1_000_000:.0f} Mo"
    return f"{max(n, 0) / 1_000:.0f} Ko"


def _count(n: int) -> str:
    return f"{n:,}".replace(",", " ")


class Progress:
    def __init__(self, emit: Callable[[str], None] | None = None, *, every: int = PROGRESS_EVERY,
                 clock: Callable[[], float] = time.monotonic):
        self._emit = emit
        self.every = every
        self._clock = clock

    def info(self, message: str) -> None:
        if self._emit is not None:
            self._emit(message)

    @contextmanager
    def step(self, label: str):
        """« label… » au début, « label : terminé (durée) » à la fin."""
        start = self._clock()
        self.info(f"{label}…")
        yield
        self.info(f"{label} : terminé ({_duration(self._clock() - start)}).")

    def upload(self, storage, local_path, remote_path: str, content_type: str, label: str) -> int:
        """Envoi d'un fichier dans Storage, avec sa taille et sa durée."""
        start = self._clock()
        size = storage.upload_file(local_path, remote_path, content_type)
        self.info(f"{label} envoyé ({_size(size)}, {_duration(self._clock() - start)}).")
        return size

    def counting(self, factory: Callable[[], Iterator[tuple]], label: str,
                 total: int) -> Callable[[], Iterator[tuple]]:
        """Même lecture des mentions, avec « label : n / total » toutes les ``every`` mentions. Une fabrication qui
        lit les mentions deux fois (colonnes, puis écriture) affiche « lecture 1 » puis « lecture 2 »."""
        passes = {"n": 0}

        def wrapped() -> Iterator[tuple]:
            passes["n"] += 1
            done = 0
            for item in factory():
                done += 1
                if self._emit is not None and done % self.every == 0:
                    self.info(f"{label} (lecture {passes['n']}) : {_count(done)} / {_count(total)} mentions.")
                yield item

        return wrapped
