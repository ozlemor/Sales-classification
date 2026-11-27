"""Contrôle du nombre d'appels autorisés sur une fenêtre glissante."""

from collections import deque
from time import monotonic


class RateLimiter:
    """Limite les appels sur une fenêtre de temps glissante.

    Une seule clé étant autorisée dans ce TP, une seule file suffit.
    En production avec plusieurs processus, un compteur partagé et atomique
    (par exemple Redis) serait nécessaire.

    Attributes:
        calls: Instants (horloge monotone) des appels acceptés.
    """

    def __init__(self) -> None:
        self.calls: deque[float] = deque()

    def allow(self, limit: int, window: int) -> bool:
        """Indique si un nouvel appel est autorisé et l'enregistre le cas échéant.

        Args:
            limit: Nombre maximal d'appels dans la fenêtre.
            window: Durée de la fenêtre, en secondes.

        Returns:
            ``True`` si l'appel est accepté, ``False`` si le quota est atteint.
        """
        now = monotonic()
        while self.calls and now - self.calls[0] >= window:
            self.calls.popleft()
        if len(self.calls) >= limit:
            return False
        self.calls.append(now)
        return True
