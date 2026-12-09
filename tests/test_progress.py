"""Suivi de la fabrication des fichiers (journal de l'export)."""

from bulk_export.progress import Progress


def make(every=2):
    messages, ticks = [], iter(range(0, 10_000, 65))  # chaque appel à l'horloge avance de 65 s
    return Progress(messages.append, every=every, clock=lambda: next(ticks)), messages


def test_etape_avec_duree():
    prog, messages = make()
    with prog.step("Excel : écriture"):
        pass
    assert messages == ["Excel : écriture…", "Excel : écriture : terminé (1 min 05 s)."]


def test_avancement_par_lecture():
    prog, messages = make(every=2)
    factory = prog.counting(lambda: iter(range(5)), "Fichier plat", 5)
    assert list(factory()) == list(range(5))  # les mentions passent sans modification
    list(factory())
    assert messages == ["Fichier plat (lecture 1) : 2 / 5 mentions.", "Fichier plat (lecture 1) : 4 / 5 mentions.",
                        "Fichier plat (lecture 2) : 2 / 5 mentions.", "Fichier plat (lecture 2) : 4 / 5 mentions."]


def test_envoi_avec_taille_et_duree():
    class FakeStorage:
        def upload_file(self, local_path, remote_path, content_type):
            return 596_990_000

    prog, messages = make()
    assert prog.upload(FakeStorage(), "f", "r", "text/csv", "CSV complet") == 596_990_000
    assert messages == ["CSV complet envoyé (597 Mo, 1 min 05 s)."]


def test_silencieux_sans_journal():
    prog = Progress()
    with prog.step("x"):
        pass
    assert list(prog.counting(lambda: iter([1, 2, 3]), "x", 3)()) == [1, 2, 3]
