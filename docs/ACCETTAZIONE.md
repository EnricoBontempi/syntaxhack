# Prove di accettazione

Pagina scritta da `scripts/accettazione.py`. Solo numeri, nessun nome.

## Misure automatiche

| | Criterio | Esito | Misura |
|---|---|---|---|
| **A1** | Candidati che il team contatterebbe | da fare | Lo giudica il team: schede |
| **A2** | Nomi attesi raccolti e in lista | da fare | Mancano i nomi scritti dal team in `data/attesi/` |
| **A3** | Affermazioni con link, estratto e date | sì | 540 prove, 0 problemi |
| **A4** | Estratti ritrovati nella fonte (parte automatica) | sì | Che l'estratto sostenga l'affermazione lo giudica una persona: schede |
| **A7** | Tempo dalla conferma al dossier, massimo 45 minuti | sì | 29, 30, 18, 18 minuti |
| **A8** | Tetto per ricerca, 12 $ | sì | massimo 0.78 $ |
| **A9** | Tetto giornaliero, 36 $ | sì | spesa vera massima in un giorno: 0.04 $ |
| **A11** | Superamenti dei tetti | sì | 0 |
| **A14** | Regole R1-R28 con almeno un test | sì | 82 dichiarazioni nei test |
| **A15** | Ricerche più vecchie di 90 giorni | sì | 0 |

## Ricerche

| Ruolo | Nel dossier | Esaminate | Prove | Problemi | Tempo | Costo | Costi ignoti |
|---|---|---|---|---|---|---|---|
| Senior CFD Engineer, turbulence and turbomachinery | 10 | 10 | 104 | 0 | 29 min | 0.58 $ (stima) | 0 |
| Plasma Physicist, tokamak edge and power exhaust | 10 | 10 | 176 | 0 | 30 min | 0.78 $ (stima) | 0 |
| Combustion CFD Scientist, hydrogen burners | 10 | 10 | 139 | 0 | 18 min | 0.60 $ (stima) | 20 |
| Ingegnere di simulazione, metodi Lattice Boltzmann su GPU | 10 | 10 | 121 | 0 | 18 min | 0.54 $ (stima) | 2 |

Unioni nelle ricerche: 203 certe, 1190 probabili.

## Regole

| Regola | Test |
|---|---|
| R1 | `test_percorso_intero`, `test_prima_della_conferma_nessuna_persona` |
| R2 | `test_percorso_intero`, `test_serve_un_indispensabile_verificabile` |
| R3 | `test_il_settore_viene_dalla_job_description`, `test_un_termine_vale_solo_nel_campo_del_ruolo` |
| R4 | `test_eta_e_salute_dentro_una_frase`, `test_richieste_vere_restano_vietate`, `test_un_requisito_vietato_aggiunto_a_mano` |
| R5 | `test_percorso_intero` |
| R6 | `test_chi_firma_con_piu_enti_mostra_la_riga_giusta`, `test_ogni_affermazione_del_dossier_ha_la_sua_prova`, `test_ogni_affermazione_ha_prove_complete_e_vere` e altri 2 |
| R7 | `test_ogni_affermazione_ha_prove_complete_e_vere` |
| R8 | `test_ogni_guasto_diventa_uno_stato`, `test_richiesta_su_una_fonte_che_non_ha_risposto`, `test_scambi_mai_piu_di_due_e_disaccordo_prudente` e altri 2 |
| R9 | `test_senza_budget_non_cercato`, `test_un_archivio_solo_spento_riduce_la_copertura`, `test_una_fonte_spenta` |
| R10 | `test_coppie`, `test_il_tema_comune_a_tutti_non_e_un_indizio`, `test_l_ente_della_tesi_viene_dal_suo_archivio` |
| R11 | `test_due_candidati_per_la_stessa_tesi_restano_separati_e_segnalati`, `test_il_dubbio_su_una_tesi_si_vede_anche_dai_paper`, `test_un_profilo_che_mescola_persone_si_segnala` |
| R12 | `test_ogni_escluso_ha_un_motivo` |
| R13 | `test_dalla_job_description_al_dossier`, `test_identita_ritirata_esclude_anche_se_chiusa`, `test_un_dubbio_di_identita_aperto_esclude` |
| R14 | `test_ogni_affermazione_del_dossier_ha_la_sua_prova`, `test_scettico_senza_risposta_valida_la_persona_non_entra`, `test_secondo_gruppo_solo_con_meno_di_cinque_validi` |
| R15 | `test_le_due_fonti_partono_insieme` |
| R16 | `test_competenza_e_percorso_non_si_vedono` |
| R17 | `test_lo_scettico_si_esprime_su_tutto`, `test_scettico_senza_risposta_valida_la_persona_non_entra` |
| R18 | `test_scambi_mai_piu_di_due_e_disaccordo_prudente` |
| R19 | `test_scambi_mai_piu_di_due_e_disaccordo_prudente` |
| R20 | `test_ogni_turno_e_registrato` |
| R21 | `test_budget_esaurito_per_ogni_agente`, `test_cinquanta_prenotazioni_insieme_non_superano_il_tetto`, `test_ogni_tetto_blocca_da_solo` e altri 4 |
| R22 | `test_budget_esaurito_per_ogni_agente`, `test_dopo_la_fermata_parte_solo_la_redazione`, `test_dopo_tre_errori_non_svolto` e altri 6 |
| R23 | `test_connessione_caduta_e_500_costo_sconosciuto`, `test_costo_di_una_lettura_interrotta`, `test_dopo_un_crash_le_voci_aperte_diventano_ignote` e altri 1 |
| R24 | `test_dalla_job_description_al_dossier`, `test_ucciso_e_ripreso` |
| R25 | `test_i_pezzi_di_lazarus_sono_quelli_dichiarati` |
| R26 | `test_controlla_repo_trova`, `test_la_chiave_non_finisce_nei_file`, `test_la_repo_e_pulita` e altri 1 |
| R27 | `test_gli_eventi_non_contengono_nomi`, `test_nessun_nome_nei_prompt_e_nei_checkpoint` |
| R28 | `test_chi_e_escluso`, `test_chi_e_escluso_non_torna_come_coautore`, `test_chi_e_rimosso_sparisce_ovunque` e altri 6 |
