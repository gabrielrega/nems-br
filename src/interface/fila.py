"""Fila de cenários a rodar. O núcleo roda um de cada vez; a fila dispara o próximo.

Vive no processo da interface: continua com a página fechada, mas o que ainda não começou se
perde se a interface for encerrada (a rodada em andamento, não: é outro processo).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from nucleo import execucao


@dataclass
class Item:
    config: str
    entradas: dict
    titulo: str
    id: str | None = None  # pasta da rodada, depois de disparada (ou a que já existia)
    erro: str | None = None
    retirado: bool = False
    pronto: bool = False  # já existia: não precisou rodar


@dataclass
class Fila:
    raiz: Path
    intervalo: float = 0.4
    espera: list[Item] = field(default_factory=list)
    _trava: threading.Lock = field(default_factory=threading.Lock)
    _linha: threading.Thread | None = None

    def adicionar(self, itens: list[Item]) -> None:
        with self._trava:
            self.espera.extend(itens)
            if self.espera and (self._linha is None or not self._linha.is_alive()):
                self._linha = threading.Thread(target=self._trabalhar, daemon=True)
                self._linha.start()

    def esvaziar(self) -> None:
        with self._trava:
            for i in self.espera:
                i.retirado = True
            self.espera.clear()

    def _trabalhar(self) -> None:
        while True:
            livre = execucao.em_curso(self.raiz) is None
            with self._trava:
                if not self.espera:
                    self._linha = None
                    return
                if livre:
                    item = self.espera[0]
                    try:
                        pasta = execucao.disparar(
                            item.config, self.raiz, item.entradas, titulo=item.titulo or None
                        )
                        item.id = pasta.name
                        self.espera.pop(0)
                    except execucao.RodadaEmCurso:
                        pass  # alguém começou outra no terminal: espera
                    except OSError as e:
                        item.erro = str(e)
                        self.espera.pop(0)
            time.sleep(self.intervalo)
