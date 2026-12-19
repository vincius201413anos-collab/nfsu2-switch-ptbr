# NFSU2 Switch (`nfsu2x`) — Portador de Tradução PT-BR

Ferramenta em Python (sem dependências externas) para portar a **tradução de texto PT-BR revisada (MixMods / TraduMix)** da versão de PC para o port nativo de Xbox Clássico do *Need for Speed: Underground 2* no **Nintendo Switch (`nfsu2x` / `nfsu2-sw`)**.

> **Aviso legal:** Este repositório **não contém** arquivos do jogo, ISOs, ROMs, chaves (`prod.keys`) nem binários protegidos por direitos autorais. Você precisa ter sua própria cópia do jogo no Switch (`nfsu2x`) e baixar a tradução oficial diretamente da fonte dos autores (link nos créditos abaixo).

---

## O que o script faz

1. Lê o `ENGLISH.BIN` original de Xbox dentro de `ZZDATA2.BIN` e `ZZDATA5.BIN` na sua pasta `NFSUNDER`.
2. Valida o checksum CRC usado pela EA Black Box em `ZDIR.BIN`.
3. Mescla **`3.847 / 3.849` strings** do arquivo `LANGUAGES/English.bin` PT-BR (MixMods / TraduMix), preservando:
   - as 2 strings exclusivas do Xbox (`Blacktop Bandits` e string vazia);
   - o prefixo original e os **6 blocos finais `0x00030201`** do Xbox;
   - todos os códigos de controle (`0x81..0x8C`) e placeholders `printf` (`%d`, `%s`, etc.);
   - correção automática do typo conhecido `$s` → `%s` na mensagem `0x2FE05D6D`.
4. Garante que o arquivo gerado fique menor que o `LARGEST.BIN` do Xbox (`314.360` bytes).
5. Faz **backup automático** (`.enbak`) dos 3 arquivos originais (`ZDIR.BIN`, `ZZDATA2.BIN`, `ZZDATA5.BIN`) antes de alterar qualquer coisa.
6. Atualiza **apenas** `ZDIR.BIN`, `ZZDATA2.BIN` e `ZZDATA5.BIN` (os outros 8 `ZZDATA*.BIN` ficam intocados) e verifica a leitura de volta.

---

## Como usar

### 1. Requisitos
- **Python 3.8+** instalado no PC.
- Sua pasta `NFSUNDER` do port `nfsu2x` (versão **USA**, onde ficam `ZDIR.BIN` e `ZZDATA0.BIN`..`ZZDATA9.BIN`).
  - Pode copiar do cartão SD (`sdmc:/switch/nfsu2x/game/NFSUNDER/`) ou acessar direto pelo DBI em modo MTP/USB (recomendado copiar para o PC primeiro).
- A tradução oficial de texto PT-BR para PC (`LANGUAGES/English.bin`):
  - **Post oficial na MixMods:** https://www.mixmods.com.br/2015/09/nfsu2-traducao-pt-br-nova/

### 2. Aplicar a tradução

**Opção A — Gerar em uma pasta separada (mais seguro):**
```bash
python aplicar_traducao_nfsu2_switch.py \
  --game "CAMINHO/switch/nfsu2x/game/NFSUNDER" \
  --pc-english "CAMINHO/LANGUAGES/English.bin" \
  --out "./saida_ptbr"
```
Depois, faça backup de `ZDIR.BIN`, `ZZDATA2.BIN` e `ZZDATA5.BIN` do seu Switch e copie os 3 arquivos gerados em `./saida_ptbr` para `/switch/nfsu2x/game/NFSUNDER/`.

**Opção B — Aplicar direto na pasta (cria `.enbak` automático):**
```bash
python aplicar_traducao_nfsu2_switch.py \
  --game "CAMINHO/switch/nfsu2x/game/NFSUNDER" \
  --pc-english "CAMINHO/LANGUAGES/English.bin"
```

### 3. Se algum acento aparecer como quadrado/em branco
As letras `À Á Ç É Í Ó Ú à á â ç é ê í ó ô ú` já aparecem nos idiomas europeus do Xbox. Caso `Â Ã Ê Ô Õ ã õ` não apareçam corretamente na fonte do seu build, rode novamente com `--strip-rare-accents` (partindo do backup `.enbak` ou da pasta original):
```bash
python aplicar_traducao_nfsu2_switch.py --game "CAMINHO/NFSUNDER" --revert
python aplicar_traducao_nfsu2_switch.py --game "CAMINHO/NFSUNDER" --pc-english "CAMINHO/English.bin" --strip-rare-accents
```

### 4. Reverter para o inglês original
```bash
python aplicar_traducao_nfsu2_switch.py --game "CAMINHO/NFSUNDER" --revert
```

---

## Compatibilidade
- Testado com o port `nfsu2x` (base **USA** — `ZDIR.BIN` de `32.688` bytes, `ZZDATA0..ZZDATA9.BIN`).
- **Não** use sobre a versão russa (`switch_RUSS.7z`, que possui `ZZDATA10/11/12.BIN`) sem antes confirmar o idioma/base.
- Saves em `/switch/nfsu2x/save/` e configurações em `nfsu2x_env.txt` não são alterados.

---

## Créditos
- **Tradução PT-BR (texto):** MixMods & TraduMix — *Fyro*, *Beater*, *Kerlyston F. (Kaede Ratzenberger)*, *Junior_Djjr*, *SideWinder* e *Elyzandro*.
  - Página oficial: https://www.mixmods.com.br/2015/09/nfsu2-traducao-pt-br-nova/
- **Documentação do formato `ZDIR.BIN` / CRC EA:** [Ekey/NFS.BIN.Tool](https://github.com/Ekey/NFS.BIN.Tool).
- **Port nativo para Switch (`nfsu2x`):** [antoxa2584x/nfsu2-sw](https://github.com/antoxa2584x/nfsu2-sw).
- **Script portador para Switch:** disponibilizado sob licença MIT.
