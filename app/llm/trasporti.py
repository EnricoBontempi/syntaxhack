"""Chi risponde davvero: API Claude, copione finto, oppure coda di file.

La coda serve quando non c'è una chiave: ogni richiesta diventa un file che agenti esterni
(per esempio i subagent di Claude Code) leggono e a cui rispondono. Il resto del prodotto non
se ne accorge: stesse istruzioni, stessi schemi, stessi controlli.
"""

import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import anthropic
from anthropic import AsyncAnthropic
from pydantic import BaseModel

from app.ids import impronta
from app.llm.prezzi import Token, token_verosimili


class NonElaborata(Exception):
    """429 o 529: il fornitore non ha elaborato nulla, quindi non si paga."""

    def __init__(self, messaggio: str, attesa: float | None = None) -> None:
        super().__init__(messaggio)
        self.attesa = attesa


class EsitoIgnoto(Exception):
    """Errore 5xx, tempo scaduto o connessione caduta: forse si paga, non si sa quanto."""


class RichiestaSbagliata(Exception):
    """Errore 4xx: riprovare non serve. Non è elaborata, quindi non si paga."""


@dataclass(frozen=True)
class Domanda:
    chiave: str
    agente: str
    giro: str
    persona_id: str | None
    modello: str
    effort: str
    max_tokens: int
    istruzioni: str
    dati: str
    compito: str
    schema: type[BaseModel]

    @property
    def testo_completo(self) -> str:
        return self.istruzioni + self.dati + self.compito + json.dumps(schema_json(self.schema))


@dataclass(frozen=True)
class Grezza:
    testo: str
    fine: str = "end_turn"
    token: Token | None = field(default_factory=Token)
    stimato: bool = False


class Trasporto(Protocol):
    async def chiama(self, domanda: Domanda) -> Grezza: ...


def schema_json(schema: type[BaseModel]) -> dict[str, Any]:
    return anthropic.transform_schema(schema)


class TrasportoAnthropic:
    def __init__(self, chiave: str, base_url: str, http_client: Any = None) -> None:
        # max_retries=0: ogni tentativo passa dal registro della spesa.
        self._client = AsyncAnthropic(
            api_key=chiave, base_url=base_url, max_retries=0, timeout=180.0,
            http_client=http_client,
        )

    async def chiama(self, d: Domanda) -> Grezza:
        try:
            r = await self._client.messages.create(
                model=d.modello,
                max_tokens=d.max_tokens,
                system=[{"type": "text", "text": d.istruzioni}],
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": d.dati,
                                "cache_control": {"type": "ephemeral"},
                            },
                            {"type": "text", "text": d.compito},
                        ],
                    }
                ],
                output_config={
                    "effort": d.effort,  # type: ignore[typeddict-item]
                    "format": {"type": "json_schema", "schema": schema_json(d.schema)},
                },
            )
        except anthropic.APIConnectionError as errore:  # comprende il tempo scaduto
            raise EsitoIgnoto(type(errore).__name__) from errore
        except anthropic.APIStatusError as errore:
            if errore.status_code in (429, 529):
                attesa = errore.response.headers.get("retry-after")
                try:
                    secondi = float(attesa) if attesa else None
                except ValueError:
                    secondi = None
                raise NonElaborata(str(errore.status_code), secondi) from errore
            if errore.status_code >= 500:
                raise EsitoIgnoto(str(errore.status_code)) from errore
            raise RichiestaSbagliata(f"{errore.status_code}: {errore.message}") from errore
        uso = r.usage
        token = (
            Token(
                ingresso=uso.input_tokens,
                uscita=uso.output_tokens,
                cache_scritta=uso.cache_creation_input_tokens or 0,
                cache_letta=uso.cache_read_input_tokens or 0,
            )
            if uso
            else None
        )
        testo = "".join(b.text for b in r.content if b.type == "text")
        return Grezza(testo=testo, fine=r.stop_reason or "sconosciuto", token=token)


class TrasportoCoda:
    """Scrive `<coda>/richieste/<chiave>.json` e aspetta `<coda>/risposte/<chiave>.json`."""

    def __init__(self, cartella: Path, *, attesa: float = 6 * 3600, passo: float = 1.0) -> None:
        self.richieste, self.risposte = cartella / "richieste", cartella / "risposte"
        self.richieste.mkdir(parents=True, exist_ok=True)
        self.risposte.mkdir(parents=True, exist_ok=True)
        self._attesa, self._passo = attesa, passo

    async def chiama(self, d: Domanda) -> Grezza:
        risposta = self.risposte / f"{d.chiave}.json"
        richiesta = self.richieste / f"{d.chiave}.json"
        if not risposta.exists():
            bozza = richiesta.with_suffix(".tmp")
            bozza.write_text(
                json.dumps(
                    {
                        "chiave": d.chiave, "agente": d.agente, "giro": d.giro,
                        "modello": d.modello, "istruzioni": d.istruzioni, "dati": d.dati,
                        "compito": d.compito, "schema": schema_json(d.schema),
                    },
                    ensure_ascii=False,
                    indent=1,
                ),
                encoding="utf-8",
            )
            bozza.replace(richiesta)
        passati = 0.0
        while not risposta.exists():
            if passati >= self._attesa:
                raise NonElaborata("nessuna risposta nella coda", 0)
            await asyncio.sleep(self._passo)
            passati += self._passo
        testo = risposta.read_text(encoding="utf-8")
        richiesta.unlink(missing_ok=True)
        # Consumo stimato dai testi, senza il ragionamento: il costo è marcato come stima.
        token = Token(
            ingresso=token_verosimili(d.testo_completo), uscita=token_verosimili(testo)
        )
        return Grezza(testo=testo, token=token, stimato=True)


class TrasportoFinto:
    """Copione per i test e per la modalità senza chiave. `guasti` ha la precedenza."""

    def __init__(
        self, copione: Callable[[Domanda], Any | Awaitable[Any]], *, ritmo: float = 0.0
    ) -> None:
        self._copione, self._ritmo = copione, ritmo
        self.chiamate: list[Domanda] = []

    async def chiama(self, d: Domanda) -> Grezza:
        self.chiamate.append(d)
        if self._ritmo:
            # Tempi diversi ma sempre uguali per la stessa domanda.
            await asyncio.sleep(self._ritmo * (0.5 + int(impronta(d.chiave)[:4], 16) / 0xFFFF))
        esito = self._copione(d)
        if isinstance(esito, Awaitable):
            esito = await esito
        if isinstance(esito, BaseException):
            raise esito
        if isinstance(esito, Grezza):
            return esito
        testo = esito.model_dump_json() if isinstance(esito, BaseModel) else json.dumps(esito)
        token = Token(
            ingresso=token_verosimili(d.testo_completo), uscita=token_verosimili(testo)
        )
        return Grezza(testo=testo, token=token, stimato=True)
